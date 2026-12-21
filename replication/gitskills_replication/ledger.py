"""Stage receipts belong to one population. Verify the dependencies before resuming."""
import sys
import time
from pathlib import Path
import duckdb
from .common import code_id, now, read, save, identity, ROOT


def population(cfg):
    names = ("parser", "levels", "repositories", "sample_repos", "seed", "min_depth", "max_depth", "categories")
    return {key: cfg.get(key) for key in names}


def receipt(out, stage, cfg, run, outputs, deps=()):
    for dep in deps:
        verify(out, dep, cfg)
    path = out / "run.json"
    manifest = read(path) if path.exists() else {"stages": {}}
    info = {"started_utc": now(), "python": sys.version.split()[0], "duckdb": duckdb.__version__,
            "population": population(cfg), "settings": {k: cfg[k] for k in ("threads", "workers", "memory", "sample_per_stratum")},
            "code_sha256": code_id(), "mode": cfg["mode"], "status": "running",
            "dependencies": {k: manifest["stages"][k]["started_utc"] for k in deps}}
    if stage=="report":
        from .report import template_path
        info["template"] = identity(template_path(cfg))
        if cfg["mode"]=="report":
            info["intermediates"] = identity(cfg["intermediates"]/"intermediates.json")
    if cfg["mode"]=="demo":
        info["fixture"] = identity(ROOT/"tests/fixtures/demo.json")
    manifest["stages"][stage] = info
    save(path, manifest)
    start = time.monotonic()
    try:
        extra = run()
        info["artifacts"] = {name: identity(out / name) for name in outputs}
        info["status"] = "completed"
        if extra:
            info["checks"] = extra
    except BaseException as exc:
        info.update(status="failed", error=type(exc).__name__ + ": " + str(exc)[:500])
        raise
    finally:
        info.update(finished_utc=now(), elapsed_s=round(time.monotonic() - start, 3))
        save(path, manifest)
    print(f"{stage} completed in {info['elapsed_s']} s", flush=True)


def verify(out, stage, cfg, checked=None):
    if checked is None:
        checked = set()
    if stage in checked:
        return
    stages = read(out / "run.json")["stages"]
    info = stages.get(stage, {})
    if (info.get("status") != "completed" or info.get("population") != population(cfg)
            or info.get("mode") != cfg["mode"]):
        raise ValueError(f"Missing, unfinished or incompatible stage {stage}")
    if info["code_sha256"] != code_id() or info["duckdb"] != duckdb.__version__ or info["python"] != sys.version.split()[0]:
        raise ValueError(f"Code or environment changed since {stage}. Use a fresh output directory.")
    if stage=="labels" and identity(cfg["labels"]) != read(out/"labels.json")["source"]:
        raise ValueError("Label artifact changed")
    if stage=="index" and cfg["mode"]=="archive" and identity(cfg["historical_index"]) != read(out/"archive_index.json"):
        raise ValueError("Archived database changed")
    if stage=="contexts" and cfg["mode"]=="archive":
        for name, fingerprint in read(out/"archived_contexts.json").items():
            if identity(cfg["archive"]/name) != fingerprint:
                raise ValueError(f"Archived evidence changed: {name}")
    for dep, timestamp in info.get("dependencies", {}).items():
        if stages[dep]["started_utc"] != timestamp:
            raise ValueError(f"Stale {stage} after a new {dep} run")
        verify(out, dep, cfg, checked)
    for name, fingerprint in info["artifacts"].items():
        if identity(out / name) != fingerprint:
            raise ValueError(f"Checksum mismatch: {name}")
    checked.add(stage)
