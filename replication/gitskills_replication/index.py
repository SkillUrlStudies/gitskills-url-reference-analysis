"""Disk-backed partitions bound the size of the per-package BFS working set."""
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from .common import connect, quote, query, save, read
from .dataset import views
from .graph import find_url_chains

COLUMNS = "repo,artifact,source_file,url,depth,chain"


def _shard(job):
    path, cfg = job
    path = Path(path)
    output = path / "links.jsonl"
    counts = dict(packages=0, root_collisions=0, pairs=0)
    with connect(cfg, path / "spill", worker=True) as db, output.open("w", encoding="utf-8") as sink:
        cur = db.execute("""SELECT repo, artifact, source_file, content, sibling
              FROM read_parquet(?, hive_partitioning=false)
              ORDER BY repo, artifact, source_file, sibling""", [str(path / "*.parquet")])
        def stream():
            while batch := cur.fetchmany(128):
                yield from batch
        for (repo, artifact), group in groupby(stream(), key=lambda row: row[:2]):
            files = {}
            for _, _, key, content, sibling in group:
                if key in files:
                    if key != "SKILL.md" or not sibling:
                        raise ValueError("Non-unique key in a package")
                    counts["root_collisions"] += 1
                # Original UNION ALL lists siblings last. Resolve equal-name ties
                # explicitly here, and verify against the archived chains.
                files[key] = content
            if "SKILL.md" not in files:
                raise ValueError("Package with no root")
            counts["packages"] += 1
            for hit in find_url_chains(files, legacy=cfg["parser"] == "historical"):
                sink.write(json.dumps({**hit, "repo": repo, "artifact": artifact}, ensure_ascii=False) + "\n")
                counts["pairs"] += 1
    return counts


def build_index(cfg, out):
    with TemporaryDirectory(dir=out, prefix=".graph-") as tmp:
        tmp = Path(tmp)
        with connect(cfg, tmp / "spill") as db:
            views(db, cfg)
            buckets = max(4, cfg["workers"] * 8)
            db.execute(f"SET partitioned_write_max_open_files={buckets}")
            db.execute("SET partitioned_write_flush_threshold=128")
            db.execute(f"""COPY (
                SELECT *, hash(repo,artifact) % {buckets} AS bucket FROM (
                  SELECT repo_full_name AS repo, path AS artifact, 'SKILL.md' AS source_file,
                         content, false AS sibling FROM valid_artifacts
                  UNION ALL
                  SELECT repo_full_name, artifact_path, entry_name, content, true FROM valid_siblings
                )
            ) TO ? (FORMAT PARQUET, PARTITION_BY (bucket), ROW_GROUP_SIZE 2048)""", [str(tmp / "files")])
        shards = sorted((tmp / "files").glob("bucket=*"))
        print(f"Scanning {len(shards)} partitions", flush=True)
        with ProcessPoolExecutor(max_workers=cfg["workers"], mp_context=get_context("spawn")) as pool:
            parts = []
            for n, result in enumerate(pool.map(_shard, [(str(p), cfg) for p in shards]), 1):
                parts.append(result)
                if n % 16 == 0:
                    print(f"Graph {n}/{len(shards)}", flush=True)
        stats = {k:sum(part[k] for part in parts) for k in parts[0]}
        if stats["packages"] != read(out / "dataset.json")["valid_artifacts"]["rows"]:
            raise ValueError("Not every selected root was processed exactly once")
        with connect(cfg, tmp / "spill") as db:
            db.execute("""COPY (SELECT repo,artifact,source_file,url,depth,chain
              FROM read_json(?,format='newline_delimited',columns={
              'repo':'VARCHAR','artifact':'VARCHAR','source_file':'VARCHAR',
              'url':'VARCHAR','depth':'BIGINT','chain':'VARCHAR[]'}))
              TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",
                       [str(tmp / "files/bucket=*/links.jsonl"), str(tmp / "chains.parquet")])
            n = db.execute("select count(*) from read_parquet(?)", [str(tmp / "chains.parquet")]).fetchone()[0]
            if n != stats["pairs"]:
                raise ValueError("Index import count differs from BFS output")
        (tmp / "chains.parquet").replace(out / "chains.parquet")
    save(out / "graph.json", stats)
    return stats


def link_view(db, path, cfg):
    upper = cfg.get("max_depth")
    where = f"depth >= {cfg['min_depth']}"
    if upper is not None:
        where += f" AND depth <= {upper}"
    db.execute(f"CREATE VIEW all_links AS SELECT {COLUMNS} FROM read_parquet({quote(path)})")
    db.execute(f"CREATE VIEW url_chains AS SELECT * FROM all_links WHERE {where}")


def compare_index(db, path):
    db.execute(f"ATTACH {quote(path)} AS saved (READ_ONLY)")
    # Both sides have unique P in the reference experiment. Include chain
    # and depth in the comparison to detect alternative routes as well.
    return query(db, f"""WITH old AS (SELECT {COLUMNS} FROM saved.url_chains),
        missing AS (SELECT * FROM old EXCEPT ALL SELECT * FROM all_links),
        extra AS (SELECT * FROM all_links EXCEPT ALL SELECT * FROM old)
        SELECT (SELECT count(*) FROM missing) AS archived_only,
               (SELECT count(*) FROM extra) AS rebuilt_only""")[0]
