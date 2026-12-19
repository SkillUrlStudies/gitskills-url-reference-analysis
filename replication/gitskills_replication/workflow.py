"""Execution of independent stages on explicit, versioned inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .common import connect, identity, quote, read, save, REFERENCE
from .ledger import receipt, verify
from . import index, metrics, contexts, aggregate, dataset


def archive_files(cfg):
    main = Path(cfg["archive"])
    summary = read(main / "summary.json")
    if summary["rings"] != cfg["levels"] or summary["method"] != "url-context-13" or summary["scope"] != "url_chains":
        raise ValueError("Incompatible archived population or classifier")
    if cfg["repositories"] or cfg.get("sample_repos") or cfg["min_depth"] or cfg.get("max_depth") is not None:
        raise ValueError("Use full mode to change the archived population")
    return main


def archive_index(db,cfg):
    db.execute(f"ATTACH {quote(cfg['historical_index'])} AS original (READ_ONLY)")
    db.execute(f"CREATE VIEW all_links AS SELECT {index.COLUMNS} FROM original.url_chains")
    db.execute("CREATE VIEW url_chains AS SELECT * FROM all_links")


def step(stage,cfg,out):
    archived = cfg["mode"] == "archive"
    labels = Path(cfg["labels"])
    historical = Path(cfg["historical_index"])
    def with_index(action):
        with TemporaryDirectory(dir=out) as scratch, connect(cfg,scratch) as db:
            if archived:
                archive_index(db,cfg)
            else:
                index.link_view(db,out/"chains.parquet",cfg)
            return action(db)

    def label_stage(db):
        stats = metrics.coverage(db,labels)
        stats["selected_pairs"] = db.execute("""SELECT count(*) FROM url_chains SEMI JOIN
            (SELECT repo,url FROM labels WHERE level IN (SELECT unnest(?))) l USING(repo,url)""",
            [cfg["levels"]]).fetchone()[0]
        if not archived and historical.is_file() and cfg["mode"] == "full" and not cfg["repositories"] and not cfg.get("sample_repos"):
            stats["index_comparison"] = index.compare_index(db,historical)
        save(out/"labels.json",stats)
        metrics.ensure_joinable(stats)
        return {k:stats[k] for k in ("indexed_pairs","missing_pairs","reference_equal","selected_pairs","index_comparison") if k in stats}

    def checked_labels():
        if identity(labels) != read(out/"labels.json")["source"]:
            raise ValueError("The label file changed since the join audit")

    def stats_stage(db):
        checked_labels()
        metrics.attach_labels(db,labels)
        stats = metrics.index_counts(db,read(out/"dataset.json"),cfg["levels"])
        save(out/"index.json",stats)
        return stats["depth_totals"]

    def context_stage():
        checked_labels()
        if archived:
            source = archive_files(cfg)
            fingerprints = {p:identity(source/p) for p in ("contexts.jsonl","summary.json","unmatched.jsonl","review.jsonl")}
            save(out/"archived_contexts.json",fingerprints)
            return {"run":source.name}
        return contexts.analyze(cfg,out)

    def aggregate_stage():
        source = archive_files(cfg) if archived else out
        if archived:
            for name, fingerprint in read(out/"archived_contexts.json").items():
                if identity(source/name) != fingerprint:
                    raise ValueError("Archived contexts changed")
        result = aggregate.summarize(source,cfg["levels"],out)
        summary = read(out/"context.json")["summary"]
        if summary["indexed_file_urls"] != read(out/"labels.json")["selected_pairs"]:
            raise ValueError("Selected pairs do not match context evidence and unmatched records")
        if not archived:
            selection = read(out/"selection.json")
            for key, value in selection.items():
                if value != summary["analyzed_versions" if key=="versions" else key]:
                    raise ValueError(f"Classification and aggregation disagree on {key}")
        return result

    if stage == "index" and archived:
        def archived_index():
            archive_files(cfg)
            save(out/"archive_index.json",identity(historical))
        receipt(out,stage,cfg,archived_index,["archive_index.json"],["prepare"])
    elif stage == "labels":
        receipt(out,stage,cfg,lambda:with_index(label_stage),["labels.json"],["index"])
    elif stage == "stats":
        receipt(out,stage,cfg,lambda:with_index(stats_stage),["index.json"],["labels"])
    elif stage == "contexts":
        artifacts = ["archived_contexts.json"] if archived else ["contexts.jsonl","unmatched.jsonl","selection.json"]
        receipt(out,stage,cfg,context_stage,artifacts,["labels"])
    elif stage == "aggregate":
        receipt(out,stage,cfg,aggregate_stage,["context.json"],["contexts"])
    else:
        return finish(stage,cfg,out,with_index)
    return 0

COMPACT = ("inputs.json","dataset.json","labels.json","index.json","context.json")
REPORT = ("tables.json","facts.json","raport.md")


def publish_receipt(out,cfg):
    from .ledger import population
    names = list(COMPACT)
    names.extend(f for f in ("archive_index.json","archived_contexts.json") if (out/f).is_file())
    save(out/"intermediates.json",{"format":1,"population":population(cfg),
        "files":{name:identity(out/name) for name in names}})


def finish(stage,cfg,out,with_index):
    from . import report, validate, extras, audit
    source = archive_files(cfg) if cfg["mode"]=="archive" else out
    if stage=="report":
        def generate():
            publish_receipt(out,cfg)
            return report.render(out,out,cfg)
        outputs = [*REPORT,"intermediates.json"] + (["raport.tex","raport.pdf"] if cfg["pdf"] else [])
        receipt(out,stage,cfg,generate,outputs,["stats","aggregate"])
    elif stage=="validate":
        result = validate.validate(out,out,cfg)
        return int(bool(result["issues"]))
    elif stage=="extras":
        receipt(out,stage,cfg,lambda:with_index(lambda db:extras.additional(db,cfg,source,out)),
                ["extras.json"],["stats","aggregate"])
    elif stage=="sample":
        receipt(out,stage,cfg,lambda:extras.sample(source,out,cfg),
                ["annotation.jsonl","sample_design.json"],["aggregate"])
    elif stage=="audit":
        if cfg["mode"]!="archive":
            raise ValueError("The historical source audit requires archive mode")
        receipt(out,stage,cfg,lambda:with_index(lambda db:audit.source_audit(db,cfg,out)),
                ["audit.json"],["stats","aggregate"])
    return 0


def render_only(cfg,out):
    from . import report,validate
    from .ledger import population
    source = Path(cfg["intermediates"])
    manifest = read(source/"intermediates.json")
    if manifest["format"]!=1 or not set(COMPACT)<=set(manifest["files"]):
        raise ValueError("Invalid intermediate manifest")
    if source.resolve()==(REFERENCE/"intermediates").resolve():
        if identity(source/"intermediates.json")!=read(REFERENCE/"verified_manifest.json"):
            raise ValueError("Portable intermediate manifest has changed")
    if manifest["population"] != population(cfg):
        raise ValueError("Report filters differ from the selected intermediate population")
    for name, fingerprint in manifest["files"].items():
        if Path(name).name!=name or identity(source/name)!=fingerprint:
            raise ValueError(f"Intermediate checksum mismatch: {name}")
    if cfg.get("stage") and set(cfg["stage"])-{"report","validate"}:
        raise ValueError("Only report and validate stages run in report mode")
    if "report" in cfg.get("stage",["report"]):
        receipt(out,"report",cfg,lambda:report.render(source,out,cfg),
                [*REPORT]+(["raport.tex","raport.pdf"] if cfg["pdf"] else []))
    if "validate" in cfg.get("stage",["validate"]):
        return int(bool(validate.validate(source,out,cfg)["issues"]))
    return 0
