"""Source views use the exact GitSkills filters in loaders/data_loader.py."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from .common import identity, query, quote, save, read, REFERENCE

REQUIRED = {
    "artifacts": {"repo_full_name", "path", "file_sha", "dedup_primary", "content_fetched",
                  "content_sha_ok", "content"},
    "artifact_siblings": {"repo_full_name", "artifact_path", "entry_name", "entry_type",
                          "entry_size", "content_fetched", "content"},
}


def snapshot_files(root):
    root = Path(root)
    base = root / "data" if (root / "data").is_dir() else root
    paths = {}
    for table in REQUIRED:
        files = sorted((base / table).rglob("*.parquet"))
        if not files:
            raise FileNotFoundError(f"Missing Parquet shards under {base / table}")
        paths[table] = files
    return base, paths


def inventory(cfg):
    base, paths = snapshot_files(cfg["dataset"])
    files = [p for group in paths.values() for p in group]
    with ThreadPoolExecutor(max_workers=min(4, cfg["threads"])) as pool:
        records = {"data/" + p.relative_to(base).as_posix(): r for p, r in zip(files, pool.map(identity, files))}
    historical = read(REFERENCE / "snapshot.json")
    expected = {p: r for p, r in historical.items() if p.split("/")[1] in REQUIRED}
    digest = hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
    return {"dataset": "GitSkills", "input_sha256": digest, "matches_snapshot": records == expected,
            "shards": records}


def views(db, cfg):
    _, paths = snapshot_files(cfg["dataset"])
    for table, files in paths.items():
        for file in files:
            schema = dict((c[0], c[1]) for c in db.execute("describe select * from read_parquet(?)", [str(file)]).fetchall())
            missing = REQUIRED[table] - schema.keys()
            if missing:
                raise ValueError(f"{file.name} lacks {sorted(missing)}")
            for key in REQUIRED[table]:
                if key in {"content_fetched", "content_sha_ok", "dedup_primary", "entry_size"}:
                    if schema[key] not in {"BIGINT", "INTEGER", "SMALLINT", "TINYINT", "UBIGINT"}:
                        raise ValueError(f"Expected integer {key} in {file.name}")
                elif schema[key] != "VARCHAR":
                    raise ValueError(f"Expected string {key} in {file.name}")
        names = ", ".join(quote(f) for f in files)
        db.execute(f"CREATE VIEW input_{table} AS SELECT * FROM read_parquet([{names}], union_by_name=true)")
    subset = cfg["repositories"]
    condition = "TRUE" if not subset else "repo_full_name IN (" + ", ".join(map(quote, subset)) + ")"
    if cfg.get("sample_repos"):
        # Sampling *before* filtering defines the raw population for both tables.
        db.execute(f"""CREATE TEMP TABLE chosen AS
            SELECT DISTINCT repo_full_name FROM input_artifacts WHERE {condition}
            ORDER BY sha256(? || repo_full_name), repo_full_name LIMIT ?""",
                   [str(cfg["seed"]) + "|", cfg["sample_repos"]])
        condition = "repo_full_name IN (SELECT repo_full_name FROM chosen)"
    for table in REQUIRED:
        db.execute(f"CREATE VIEW raw_{table} AS SELECT * FROM input_{table} WHERE {condition}")
    db.execute("""CREATE VIEW valid_artifacts AS SELECT * FROM raw_artifacts
        WHERE dedup_primary=1 AND content_fetched=1 AND content_sha_ok IN (1,2)
          AND content IS NOT NULL AND length(trim(content))>5""")
    db.execute("""CREATE VIEW valid_siblings AS SELECT s.* FROM raw_artifact_siblings s
        JOIN valid_artifacts a ON s.repo_full_name=a.repo_full_name AND s.artifact_path=a.path
        WHERE s.entry_type='file' AND s.entry_size>0 AND s.content_fetched=1
          AND s.content IS NOT NULL AND length(trim(s.content))>5""")


def prepare(db, cfg, out):
    info = inventory(cfg)
    save(out / "inputs.json", info)
    views(db, cfg)
    sources = {}
    for table in ("raw_artifacts", "raw_artifact_siblings", "valid_artifacts", "valid_siblings"):
        extra = {"raw_artifacts": ", count(*) FILTER(WHERE dedup_primary=1) AS dedup_primary_rows",
                 "valid_siblings": ", count(DISTINCT (repo_full_name,artifact_path,entry_name)) AS distinct_files"}.get(table, "")
        sources[table] = query(db, f"""SELECT count(*) AS rows, count(DISTINCT repo_full_name) AS repositories
                              {extra} FROM {table}""")[0]
    types = db.execute("SELECT entry_type,count(*) FROM raw_artifact_siblings GROUP BY entry_type").fetchall()
    sources["raw_artifact_siblings"]["entry_types"] = dict(types)
    if not sources["valid_artifacts"]["rows"]:
        raise ValueError("No retained artifacts in this population")
    save(out / "dataset.json", sources)
    return sources
