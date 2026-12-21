"""Shared file identities and DuckDB settings. No network access is required."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import duckdb

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(path):
    path = Path(path)
    return {"bytes": path.stat().st_size, "sha256": sha(path)}


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".partial")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def query(db, sql, params=()):
    cur = db.execute(sql, params)
    keys = [x[0] for x in cur.description]
    return [dict(zip(keys, row)) for row in cur.fetchall()]


def connect(cfg, scratch, *, worker=False):
    settings = {"memory_limit": cfg["memory"], "threads": 1 if worker else cfg["threads"],
                "temp_directory": str(scratch), "preserve_insertion_order": False,
                "partitioned_write_max_open_files": 16, "partitioned_write_flush_threshold": 2048,
                "enable_external_access": True, "autoinstall_known_extensions": False,
                "autoload_known_extensions": False}
    db = duckdb.connect(config=settings)
    db.execute("SET enable_progress_bar=false")
    return db


def code_id():
    paths = sorted((ROOT / "gitskills_replication").glob("*.py")) + [ROOT / "run_pipeline.py"]
    return {p.name: sha(p) for p in paths if p.is_file()}
