"""Compact evidence files for the stages whose outputs are not tracked in git.

``replication/results/`` already stores the validated aggregates of stages 1 and 4
(Tables 1-4 of the write-up). This module does the same for stage 2 (trust rings)
and stage 6 (browser-vs-agent crawler): it reads the large run outputs and writes
small JSON summaries with the numbers quoted in the write-up, together with the
SHA-256 of every input so that a rerun can be compared.

    python -m gitskills_urls.evidence                      # defaults below
    python -m gitskills_urls.evidence --rings PATH --crawl-db PATH \
        --comparisons PATH --clustered PATH --out reference/

Inputs (defaults in parentheses):
  --rings        url_rings.parquet of the second stage-2 pass (config.URL_RINGS_PARQUET)
  --crawl-db     SQLite written by crawler/1_crawler (crawler/1_crawler/data/crawl.sqlite3)
  --comparisons  all_comparisons.csv written by crawler/2_rapidfuzz
                 (crawler/2_rapidfuzz/comparison_results/all_comparisons.csv)
  --clustered    clustered_results.jsonl written by crawler/4_clustering
                 (crawler/4_clustering/clustered_results.jsonl)
Outputs: <out>/rings_levels.json and <out>/crawler_outcomes.json. A missing input
skips its file. No network access, nothing is fetched.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from gitskills_urls import config

# Outcome rows of the write-up's HTTP table, in its order, and the crawler
# classification(s) that feed each row (crawler/1_crawler/crawler/scanner.py, classify()).
OUTCOME_ROWS = [
    ("both_2xx_identical_bodies", ["BOTH_2XX_SAME_BODY"]),
    ("both_2xx_different_bodies", ["BOTH_2XX_DIFFERENT_BODY"]),
    ("both_2xx_truncated", ["BOTH_2XX_BODY_TRUNCATED"]),
    ("browser_profile_only_2xx", ["BROWSER_ONLY_2XX"]),
    ("agent_profile_only_2xx", ["AGENT_ONLY_2XX"]),
    ("neither_2xx_same_status", ["BOTH_NON_2XX"]),
    ("neither_2xx_different_status", ["STATUS_DIFFERENT"]),
    ("request_error", ["REQUEST_ERROR"]),
    ("skipped_before_request", ["SKIPPED_*"]),
]
SIMILARITY_THRESHOLD = 0.3
# Stored label strings of the original stage-2/3 run and their English equivalents. A rerun of the
# notebook writes the English strings directly; the mapping only normalises the preserved outputs.
LABELS = {
    "zablokowane przez 2 resolvery DNS": "blocked by 2 DNS resolvers",
    "zablokowane przez 1 resolver DNS (adnotacja)": "blocked by 1 DNS resolver (annotation)",
    "ThreatView (adnotacja)": "ThreatView (annotation)",
    "phishing / socjotechnika": "phishing / social engineering",
    "niechciane oprogramowanie": "unwanted software",
    "złośliwe oprogramowanie": "malware",
    "endpoint metadanych chmury": "cloud metadata endpoint",
}


def english(label):
    return LABELS.get(label, label)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(path: Path, root: Path) -> dict:
    try:
        shown = str(path.resolve().relative_to(root))
    except ValueError:
        shown = path.name
    return {"file": shown, "bytes": path.stat().st_size, "sha256": sha256(path)}


def pct(n: int, d: int) -> float:
    return round(100.0 * n / d, 2) if d else 0.0


# ---------------------------------------------------------------- stage 2: rings
def rings_summary(parquet: Path, root: Path) -> dict:
    import duckdb

    con = duckdb.connect()
    src = str(parquet).replace("'", "''")
    rel = f"read_parquet('{src}')"
    total = con.execute(f"SELECT count(*), count(DISTINCT url), count(DISTINCT host), count(DISTINCT repo) FROM {rel}").fetchone()
    by_level = {}
    for level, pairs, urls, hosts, repos in con.execute(
        f"SELECT level, count(*), count(DISTINCT url), count(DISTINCT host), count(DISTINCT repo) FROM {rel} GROUP BY 1 ORDER BY 1"
    ).fetchall():
        by_level[str(level)] = {"pairs": pairs, "urls": urls, "hosts": hosts, "repositories": repos}
    multi = con.execute(f"SELECT count(*) FROM (SELECT url FROM {rel} GROUP BY url HAVING count(DISTINCT level) > 1)").fetchone()[0]
    l5 = f"(SELECT * FROM {rel} WHERE level = 5)"
    cols = {c[0] for c in con.execute(f"DESCRIBE SELECT * FROM {rel}").fetchall()}
    level5 = {}
    for name, col in (("by_threat_category", "threat_category"), ("by_origin", "l5_origin"), ("by_flag_source", "flag_source")):
        if col in cols:
            level5[name] = {
                english(str(k)): {"urls": u, "hosts": h, "repositories": r}
                for k, u, h, r in con.execute(
                    f"SELECT coalesce({col}, 'null'), count(DISTINCT url), count(DISTINCT host), count(DISTINCT repo) FROM {l5} GROUP BY 1 ORDER BY 2 DESC, 1"
                ).fetchall()
            }
    return {
        "unit": "distinct (repo, url) pairs; urls, hosts and repositories are distinct within each level",
        "source": identity(parquet, root),
        "pairs": total[0],
        "urls": total[1],
        "hosts": total[2],
        "repositories": total[3],
        "urls_with_multiple_levels": multi,
        "by_level": by_level,
        "level5": level5,
    }


# ------------------------------------------------------------- stage 6: crawler
def crawl_outcomes(db: Path, root: Path) -> dict:
    con = sqlite3.connect(f"file:{db.resolve().as_posix()}?mode=ro", uri=True)
    try:
        n = con.execute("SELECT count(*) FROM crawl_results").fetchone()[0]
        classes = dict(con.execute("SELECT classification, count(*) FROM crawl_results GROUP BY 1 ORDER BY 2 DESC").fetchall())
        first, last = con.execute("SELECT min(completed_at), max(completed_at) FROM crawl_results").fetchone()
        meta = dict(con.execute("SELECT key, value FROM run_metadata").fetchall())
    finally:
        con.close()
    rows = {}
    for name, sources in OUTCOME_ROWS:
        if sources == ["SKIPPED_*"]:
            count = sum(v for k, v in classes.items() if k.startswith("SKIPPED_"))
        else:
            count = sum(classes.get(k, 0) for k in sources)
        rows[name] = {"urls": count, "share_pct": pct(count, n), "classifications": sources}
    assert sum(r["urls"] for r in rows.values()) == n, "every record must land in exactly one row"
    both = sum(rows[k]["urls"] for k in ("both_2xx_identical_bodies", "both_2xx_different_bodies", "both_2xx_truncated"))
    complete = rows["both_2xx_identical_bodies"]["urls"] + rows["both_2xx_different_bodies"]["urls"]
    return {
        "source": identity(db, root),
        "candidate_urls": n,
        "completed_at_first": first,
        "completed_at_last": last,
        "input_sha256": meta.get("input_sha256"),
        "classifications": classes,
        "outcome_table": rows,
        "both_2xx_pairs": both,
        "complete_pairs": complete,
        "complete_pairs_pct_of_candidates": pct(complete, n),
        "identical_pct_of_complete": pct(rows["both_2xx_identical_bodies"]["urls"], complete),
        "one_profile_only_2xx": rows["browser_profile_only_2xx"]["urls"] + rows["agent_profile_only_2xx"]["urls"],
    }


def comparison_summary(csv_path: Path, root: Path, threshold: float) -> dict:
    n = below = below_or_equal = equal_hash = 0
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            n += 1
            s = float(row["similarity"])
            below += s < threshold
            below_or_equal += s <= threshold
            equal_hash += row.get("hashes_equal") == "True"
    return {
        "source": identity(csv_path, root),
        "compared_pairs": n,
        "threshold": threshold,
        "similarity_below_threshold": below,
        "similarity_at_or_below_threshold": below_or_equal,
        "hashes_equal": equal_hash,
        "score": "0.7 * fuzz.ratio + 0.3 * fuzz.token_sort_ratio on the visible text of the 4096-byte samples",
    }


def clustering_summary(jsonl: Path, root: Path) -> dict:
    rows = [json.loads(line) for line in jsonl.open(encoding="utf-8") if line.strip()]
    sizes = Counter(r.get("cluster") for r in rows)
    return {
        "source": identity(jsonl, root),
        "clustered_pairs": len(rows),
        "clusters": len(sizes),
        "cluster_sizes": sorted(sizes.values(), reverse=True),
        "cluster_sizes_by_id": {str(k): v for k, v in sorted(sizes.items())},
        "primary_categories": dict(Counter(r.get("primary_category") for r in rows).most_common()),
    }


def main(argv: list[str] | None = None) -> int:
    root = config.PACKAGE_ROOT
    crawler = root / "crawler"
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rings", type=Path, default=config.URL_RINGS_PARQUET)
    parser.add_argument("--crawl-db", type=Path, default=crawler / "1_crawler" / "data" / "crawl.sqlite3")
    parser.add_argument("--comparisons", type=Path, default=crawler / "2_rapidfuzz" / "comparison_results" / "all_comparisons.csv")
    parser.add_argument("--clustered", type=Path, default=crawler / "4_clustering" / "clustered_results.jsonl")
    parser.add_argument("--threshold", type=float, default=SIMILARITY_THRESHOLD)
    parser.add_argument("--out", type=Path, default=root / "reference")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    written = []
    if args.rings.is_file():
        out = args.out / "rings_levels.json"
        out.write_text(json.dumps(rings_summary(args.rings, root), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(out)
    else:
        print(f"skip rings: {args.rings} not found", file=sys.stderr)

    crawl = {}
    if args.crawl_db.is_file():
        crawl["crawl"] = crawl_outcomes(args.crawl_db, root)
    else:
        print(f"skip crawl db: {args.crawl_db} not found", file=sys.stderr)
    if args.comparisons.is_file():
        crawl["comparison"] = comparison_summary(args.comparisons, root, args.threshold)
    else:
        print(f"skip comparisons: {args.comparisons} not found", file=sys.stderr)
    if args.clustered.is_file():
        crawl["clustering"] = clustering_summary(args.clustered, root)
    else:
        print(f"skip clustered: {args.clustered} not found", file=sys.stderr)
    if crawl:
        out = args.out / "crawler_outcomes.json"
        out.write_text(json.dumps(crawl, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(out)

    for path in written:
        print("wrote", path.relative_to(root) if path.is_relative_to(root) else path)
    return 0 if written else 1


if __name__ == "__main__":
    raise SystemExit(main())
