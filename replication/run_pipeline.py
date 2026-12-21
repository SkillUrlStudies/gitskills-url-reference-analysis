"""Run from the package root or import gitskills_replication modules directly."""
import argparse
from pathlib import Path
import tomllib

from gitskills_replication.common import ROOT, read, connect
from gitskills_replication.ledger import receipt, verify, population
from gitskills_replication import dataset, index
from gitskills_replication.usage import CATEGORIES
from tempfile import TemporaryDirectory

STAGES = ("prepare", "index", "labels", "stats", "contexts", "aggregate", "report", "validate")


def options(argv=None):
    p = argparse.ArgumentParser(description="Offline GitSkills replication. Use a fresh output directory per population.")
    p.add_argument("mode", choices=["full", "report", "demo", "archive"])
    p.add_argument("--config", type=Path, default=ROOT / "config/reproduction.toml")
    p.add_argument("--stage", nargs="+", choices=[*STAGES,"extras","sample","audit"])
    p.add_argument("--reuse", action="store_true", help="Allow verified prior stages in the same output")
    p.add_argument("--pdf", action="store_true", help="Build TeX/PDF from the generated Markdown")
    for option in ("dataset","out","labels","archive","control","historical-index","intermediates"):
        p.add_argument("--" + option, type=Path)
    p.add_argument("--levels", nargs="+", type=int, choices=range(6))
    p.add_argument("--categories", nargs="+", choices=CATEGORIES)
    p.add_argument("--repositories", nargs="+")
    for key in ("seed","sample-repos","sample-per-stratum","min-depth","max-depth","threads","workers"):
        p.add_argument("--"+key, type=int)
    p.add_argument("--memory")
    p.add_argument("--parser", choices=("historical","current"))
    args = vars(p.parse_args(argv))
    cfg = tomllib.loads(args["config"].read_text())
    for name in ("dataset","out","labels","archive","control","historical_index","intermediates"):
        if name in cfg:
            cfg[name] = ROOT / cfg[name]
    cfg.update({k:v for k,v in args.items() if v is not None})
    for key in ("threads","workers","sample_per_stratum","sample_repos"):
        if cfg.get(key, 1) < 1:
            p.error(f"{key} must be positive")
    if cfg["min_depth"] < 0 or cfg.get("max_depth",cfg["min_depth"]) < cfg["min_depth"]:
        p.error("Invalid depth range")
    if not cfg["levels"] or not set(cfg["levels"]) <= set(range(6)) or not set(cfg["categories"]) <= CATEGORIES.keys():
        p.error("Invalid levels or categories")
    cfg["levels"] = sorted(set(cfg["levels"]))
    if cfg["parser"] not in ("historical","current"):
        p.error("Invalid parser version")
    cfg.setdefault("intermediates", ROOT / "reference/intermediates")
    cfg.setdefault("out", ROOT / "results/runs" / cfg["mode"])
    if cfg["mode"] == "archive" and cfg["parser"] != "historical":
        p.error("Archive mode uses the original index. Use full to change the parser.")
    if cfg.get("categories"):
        cfg["categories"] = list(dict.fromkeys(cfg["categories"]))
    return cfg


def main(argv=None):
    cfg = options(argv)
    out = Path(cfg["out"]).resolve()
    if out == ROOT or out.is_relative_to(ROOT / "reference") or out in ROOT.parents:
        raise ValueError("Choose a dedicated output directory")
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        if not (out/"run.json").is_file():
            raise ValueError("This output directory is not an existing pipeline run")
        previous = read(out/"run.json")["stages"]
        if not previous or any(s["mode"] != cfg["mode"] or s["population"] != population(cfg)
                               for s in previous.values()):
            raise ValueError("Choose a fresh output directory for another mode or population")
        if not cfg["reuse"] and cfg.get("stage") != ["validate"]:
            raise ValueError("Supply --reuse or choose a fresh output directory")
    if cfg["mode"] == "demo":
        from gitskills_replication.demo import fixture
        fixture(cfg,out)
    if cfg["mode"] == "report":
        from gitskills_replication.workflow import render_only
        return render_only(cfg,out)
    steps = cfg.get("stage",list(STAGES))
    for stage in steps:
        if cfg["reuse"] and (out/"run.json").is_file() and stage in read(out/"run.json")["stages"] and stage not in ("validate","sample","extras","audit","report"):
            if read(out/"run.json")["stages"][stage]["status"] == "completed":
                verify(out,stage,cfg)
                if stage=="prepare":
                    if dataset.inventory(cfg) != read(out/"inputs.json"):
                        raise ValueError("GitSkills snapshot changed since preparation")
                    cfg["_source_checked"] = True
                print(f"Verified cached {stage}",flush=True)
                continue
        if stage in ("index","contexts","audit") and (stage=="audit" or cfg["mode"]!="archive"):
            if not cfg.get("_source_checked") and dataset.inventory(cfg) != read(out/"inputs.json"):
                raise ValueError("GitSkills snapshot changed since preparation")
            cfg["_source_checked"] = True
        if stage == "prepare":
            def prepare():
                with TemporaryDirectory(dir=out) as scratch,connect(cfg,scratch) as db:
                    dataset.prepare(db,cfg,out)
                    return {"snapshot_equal":read(out/"inputs.json")["matches_snapshot"]}
            receipt(out, stage, cfg, prepare, ["inputs.json","dataset.json"])
            cfg["_source_checked"] = True
        elif stage == "index" and cfg["mode"] != "archive":
            receipt(out, stage, cfg, lambda: index.build_index(cfg,out), ["chains.parquet","graph.json"], ["prepare"])
        else:
            from gitskills_replication.workflow import step
            if step(stage,cfg,out):
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
