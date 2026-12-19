from __future__ import annotations

import argparse
import gzip
import json
import sqlite3
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Export crawler SQLite results to gzip JSONL")
    parser.add_argument("--db", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    db_path = Path(args.db)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            """SELECT url, input_metadata, browser_json, agent_json,
                      classification, completed_at
               FROM crawl_results ORDER BY url"""
        )
        with gzip.open(out_path, "wt", encoding="utf-8") as output:
            for url, metadata, browser, agent, classification, completed_at in rows:
                record = {
                    "url": url,
                    "input_metadata": json.loads(metadata),
                    "browser": json.loads(browser),
                    "agent": json.loads(agent),
                    "classification": classification,
                    "completed_at": completed_at,
                }
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
    finally:
        connection.close()
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
