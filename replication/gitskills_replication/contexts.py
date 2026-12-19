"""Original file-level classification with parallel batches and stable file IDs."""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from . import sources, dataset
from .common import connect, save, read
from .index import link_view
from .sources import SourceFile
from .statistics import Counts
from .usage import classify_occurrences
from .url_extractor import get_domain


def _analyze_file(file: SourceFile, rings: tuple[int, ...] | None, contexts, unmatched, counts) -> None:
    selected = {url: info for url, info in file.urls.items() if rings is None or info.ring in rings}
    seen_urls = set()
    domains_by_url = {}
    file_roles = set()
    identity = {"repo": file.repo, "artifact": file.artifact, "source_file": file.source_file}
    if not file.contents:
        counts.missing_content_files += 1

    for version in file.versions():
        if selected.keys().isdisjoint(version.index_keys):
            continue
        # The classifier also sees neighbouring URLs outside the filter, e.g. in a list.
        # Only the export and aggregation are restricted to addresses from the selected ring.
        uses = []
        classifications = classify_occurrences(version.content, file.source_file, version.targets)
        for use, index_key in zip(classifications, version.index_keys, strict=True):
            info = selected.get(index_key)
            if info is None:
                continue
            if info.url != use["url"]:
                use["indexed_url"] = info.url
            url = use["url"]
            if url not in domains_by_url:
                domains_by_url[url] = get_domain(url)
            use.update(domain=domains_by_url[url], ring=info.ring, depth=info.depth, host_class=info.host_class,
                       flag_source=info.flag_source, threat_category=info.threat_category)
            uses.append(use)
            counts.add_occurrence(file.repo, use)
            seen_urls.add(info.url)
        if not uses:
            continue
        counts.versions += 1
        if not version.exact:
            counts.partial_versions += 1
        source = {
            "file_id": counts.versions, **identity, "exported_file": None,
            "content_sha256": hashlib.sha256(version.content.encode("utf-8")).hexdigest(),
            "index_exact": version.exact,
        }
        file_roles.update(use["category"] for use in uses)
        record = {**source, "occurrences": uses}
        contexts.write(json.dumps(record, ensure_ascii=False) + "\n")
    for url in sorted(selected.keys() - seen_urls):
        reason = "url_not_matched" if file.contents else "missing_content"
        info = selected[url]
        record = {**identity, "indexed_url": url, "ring": info.ring, "depth": info.depth, "reason": reason}
        unmatched.write(json.dumps(record, ensure_ascii=False) + "\n")
    counts.finish_file(file.repo, len(selected), len(seen_urls), set(domains_by_url.values()), file_roles)


def _batch(job):
    work, batch, cfg = job
    counts = Counts()
    with (connect(cfg, batch / "spill", worker=True) as db,
          (batch / "seen.jsonl").open("w", encoding="utf-8") as seen,
          (batch / "missing.jsonl").open("w", encoding="utf-8") as missing):
        for file in sources.batch_files(db, work, batch):
            _analyze_file(file, cfg["levels"], seen, missing, counts)
    return {k: getattr(counts,k) for k in ("eligible_files", "analyzed_files", "versions",
            "partial_versions", "indexed_file_urls", "missing_file_urls", "missing_content_files")}


def analyze(cfg, out):
    with TemporaryDirectory(dir=out, prefix=".context-") as tmp:
        tmp = Path(tmp)
        with connect(cfg, tmp / "spill") as db:
            dataset.views(db, cfg)
            link_view(db, out / "chains.parquet", cfg)
            sources._ring_labels(db, cfg["labels"])
            sources._select_files(db, tuple(cfg["levels"]))
            selected = db.execute("SELECT count(*) FROM selected_files").fetchone()[0]
            print(f"Selected {selected} files",flush=True)
            if selected:
                sources._stage_batches(db, tmp)
        batches = sorted((tmp / "index").glob("batch=*"),key=lambda p:int(p.name.split("=")[1]))
        totals = dict.fromkeys(("eligible_files","analyzed_files","versions","partial_versions",
                                "indexed_file_urls","missing_file_urls","missing_content_files"), 0)
        with ProcessPoolExecutor(max_workers=cfg["workers"],mp_context=get_context("spawn")) as pool:
            for n, result in enumerate(pool.map(_batch, [(tmp,b,cfg) for b in batches]), 1):
                for key in totals:
                    totals[key] += result[key]
                if n % 4 == 0:
                    print(f"Contexts {n}/{len(batches)}",flush=True)
        if totals["eligible_files"] != selected:
            raise ValueError("Selected file population changed during classification")
        offset = 0
        with ((tmp / "contexts.jsonl").open("wb") as seen,
              (tmp / "unmatched.jsonl").open("wb") as missing):
            for batch in batches:
                with (batch / "seen.jsonl").open("rb") as lines:
                    for line in lines:
                        offset += 1
                        # Only renumber the run-local leading field, keep original bytes.
                        seen.write(b'{"file_id": ' + str(offset).encode() + b',' + line.split(b',',1)[1])
                with (batch / "missing.jsonl").open("rb") as lines:
                    for line in lines:
                        missing.write(line)
        if offset != totals["versions"]:
            raise ValueError("Incomplete context export")
        for name in ("contexts.jsonl","unmatched.jsonl"):
            (tmp / name).replace(out / name)
        save(out / "selection.json", totals)
    return totals
