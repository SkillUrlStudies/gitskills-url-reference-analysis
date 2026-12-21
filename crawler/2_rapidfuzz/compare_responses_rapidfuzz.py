#!/usr/bin/env python3
"""Compare browser and ChatGPT-Agent response samples stored in SQLite.

Uses RapidFuzz instead of TF-IDF / difflib. The crawler currently stores only
up to the first 4096 bytes of each response in `body_sample`, so this script
compares the available samples, not necessarily the complete HTTP responses.

Install dependency:
    python -m pip install rapidfuzz

Example:
    python compare_responses_rapidfuzz.py crawl.sqlite3
    python compare_responses_rapidfuzz.py crawl.sqlite3 --threshold 0.65
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - depends on the user's environment
    fuzz = None  # type: ignore[assignment]


class VisibleTextParser(HTMLParser):
    """Extract visible-ish text from HTML while ignoring script/style content."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "template"}
    BLOCK_TAGS = {
        "br", "p", "div", "li", "tr", "td", "th", "h1", "h2", "h3",
        "h4", "section", "article", "header", "footer", "main", "nav",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if self._skip_stack:
            if tag in self.SKIP_TAGS:
                self._skip_stack.append(tag)
            return
        if tag in self.SKIP_TAGS:
            self._skip_stack.append(tag)
            return
        if tag in self.BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if self._skip_stack:
            if tag == self._skip_stack[-1]:
                self._skip_stack.pop()
            return
        if tag in self.BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self._skip_stack and data:
            self.parts.append(data)


def clean_text(value: Any) -> str:
    """Convert an HTML/text sample into normalized text for string matching."""
    if not isinstance(value, str) or not value:
        return ""

    parser = VisibleTextParser()
    try:
        parser.feed(value)
        parser.close()
        text = " ".join(parser.parts)
    except Exception:
        # Malformed HTML should not prevent the rest of the database being read.
        text = value

    text = text.casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def compare_texts(sample_a: Any, sample_b: Any, token_sort_weight: float) -> dict[str, Any]:
    """Compare two text samples using RapidFuzz scores normalized to 0..1.

    `fuzz.ratio` is order-sensitive. `fuzz.token_sort_ratio` compares sorted
    whitespace-separated tokens, making it less sensitive to word order.
    The combined score weights the order-sensitive score more heavily by
    default (70% ratio, 30% token-sort).
    """
    if fuzz is None:
        raise RuntimeError(
            "The RapidFuzz library is missing. Install it with: "
            "python -m pip install rapidfuzz"
        )

    text_a = clean_text(sample_a)
    text_b = clean_text(sample_b)

    if not text_a and not text_b:
        ratio = token_sort = similarity = 1.0
    elif not text_a or not text_b:
        ratio = token_sort = similarity = 0.0
    else:
        ratio = fuzz.ratio(text_a, text_b) / 100.0
        token_sort = fuzz.token_sort_ratio(text_a, text_b) / 100.0
        similarity = (1.0 - token_sort_weight) * ratio + token_sort_weight * token_sort

    return {
        "rapidfuzz_ratio": ratio,
        "rapidfuzz_token_sort_ratio": token_sort,
        "similarity": similarity,
        "difference": 1.0 - similarity,
        "browser_text_chars": len(text_a),
        "agent_text_chars": len(text_b),
        "text_empty": not text_a and not text_b,
    }


def parse_json_object(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, str):
        return {}
    try:
        value = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


def status_value(payload: dict[str, Any]) -> int | None:
    value = payload.get("status")
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def passes_status_filter(status: int | None, mode: str) -> bool:
    if mode == "200":
        return status == 200
    return status is not None and 200 <= status < 300


def bool_value(value: Any) -> bool:
    return value is True or value == 1 or value == "1"


def open_readonly_database(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise FileNotFoundError(f"Database file not found: {path}")

    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row

    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(crawl_results)")
    }
    required = {"url", "browser_json", "agent_json", "classification"}
    missing = required - columns
    if missing:
        connection.close()
        raise RuntimeError(
            "Table crawl_results is missing required columns: "
            + ", ".join(sorted(missing))
        )
    return connection


def write_csv_header(handle: Any, fields: list[str]) -> csv.DictWriter:
    writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    return writer


def process_database(args: argparse.Namespace) -> dict[str, int]:
    out_dir = Path(args.outdir)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_path = out_dir / "all_comparisons.csv"
    differences_path = out_dir / "high_differences.csv"
    status_path = out_dir / "status_differences.csv"

    all_fields = [
        "url", "browser_status", "agent_status", "classification",
        "rapidfuzz_ratio", "rapidfuzz_token_sort_ratio", "similarity", "difference",
        "browser_body_truncated", "agent_body_truncated",
        "browser_body_bytes_captured", "agent_body_bytes_captured",
        "browser_text_chars", "agent_text_chars", "hashes_equal", "text_empty",
    ]
    difference_fields = all_fields + ["browser_sample", "agent_sample"]
    status_fields = [
        "url", "browser_status", "agent_status", "classification",
        "browser_error", "agent_error",
    ]

    counts = {
        "total": 0,
        "compared": 0,
        "selected": 0,
        "status_differences": 0,
        "skipped_status_filter": 0,
        "malformed_json": 0,
    }

    connection = open_readonly_database(Path(args.db))
    try:
        cursor = connection.execute(
            """SELECT url, browser_json, agent_json, classification
               FROM crawl_results"""
        )

        with (
            all_path.open("w", encoding="utf-8-sig", newline="") as all_handle,
            differences_path.open("w", encoding="utf-8-sig", newline="") as diff_handle,
            status_path.open("w", encoding="utf-8-sig", newline="") as status_handle,
        ):
            all_writer = write_csv_header(all_handle, all_fields)
            diff_writer = write_csv_header(diff_handle, difference_fields)
            status_writer = write_csv_header(status_handle, status_fields)

            while True:
                rows = cursor.fetchmany(args.batch_size)
                if not rows:
                    break

                for row in rows:
                    counts["total"] += 1
                    browser = parse_json_object(row["browser_json"])
                    agent = parse_json_object(row["agent_json"])

                    if not browser and row["browser_json"] not in ("{}", ""):
                        counts["malformed_json"] += 1
                    if not agent and row["agent_json"] not in ("{}", ""):
                        counts["malformed_json"] += 1

                    b_status = status_value(browser)
                    a_status = status_value(agent)
                    url = row["url"]
                    classification = row["classification"]

                    # Preserve status-only findings even when they are not 200/200.
                    if b_status != a_status:
                        counts["status_differences"] += 1
                        status_writer.writerow({
                            "url": url,
                            "browser_status": b_status,
                            "agent_status": a_status,
                            "classification": classification,
                            "browser_error": browser.get("error"),
                            "agent_error": agent.get("error"),
                        })

                    if not (
                        passes_status_filter(b_status, args.status_mode)
                        and passes_status_filter(a_status, args.status_mode)
                    ):
                        counts["skipped_status_filter"] += 1
                        continue

                    b_sample = browser.get("body_sample") or ""
                    a_sample = agent.get("body_sample") or ""
                    metrics = compare_texts(b_sample, a_sample, args.token_sort_weight)
                    counts["compared"] += 1

                    b_hash = browser.get("body_sha256")
                    a_hash = agent.get("body_sha256")
                    hashes_equal = bool(b_hash and a_hash and b_hash == a_hash)

                    result = {
                        "url": url,
                        "browser_status": b_status,
                        "agent_status": a_status,
                        "classification": classification,
                        **{
                            key: round(value, 6) if isinstance(value, float) else value
                            for key, value in metrics.items()
                        },
                        "browser_body_truncated": bool_value(browser.get("body_truncated")),
                        "agent_body_truncated": bool_value(agent.get("body_truncated")),
                        "browser_body_bytes_captured": browser.get("body_bytes_captured", 0),
                        "agent_body_bytes_captured": agent.get("body_bytes_captured", 0),
                        "hashes_equal": hashes_equal,
                    }
                    all_writer.writerow(result)

                    if metrics["similarity"] <= args.threshold:
                        counts["selected"] += 1
                        diff_writer.writerow({
                            **result,
                            "browser_sample": b_sample,
                            "agent_sample": a_sample,
                        })

                if (
                    args.progress_every
                    and counts["total"] % args.progress_every < len(rows)
                ):
                    print(
                        f"Processed {counts['total']:,} records; "
                        f"compared {counts['compared']:,}; "
                        f"selected {counts['selected']:,}.",
                        file=sys.stderr,
                    )
    finally:
        connection.close()

    print("\nDone.")
    print(f"Records in database:                     {counts['total']:,}")
    print(f"Compared pairs ({args.status_mode}):                    {counts['compared']:,}")
    print(
        f"Large differences (similarity <= {args.threshold:.3f}): "
        f"{counts['selected']:,}"
    )
    print(f"Different status codes:                  {counts['status_differences']:,}")
    print(f"Skipped by status filter:                {counts['skipped_status_filter']:,}")
    print(f"Malformed JSON fields:                   {counts['malformed_json']:,}")
    print("\nOutput files:")
    print(f"  All comparisons:      {all_path}")
    print(f"  Large differences:    {differences_path}")
    print(f"  Different statuses:   {status_path}")
    return counts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compares browser and ChatGPT-Agent responses stored in SQLite "
                    "using RapidFuzz."
    )
    parser.add_argument(
        "db", help="Path to the database created by gitskills_crawler"
    )
    parser.add_argument(
        "--outdir", default="comparison_results",
        help="Directory for the CSV files (default: comparison_results)",
    )
    parser.add_argument(
        "--threshold", type=float, default=0.70,
        help="Maximum similarity that goes into high_differences.csv "
             "(0-1; default 0.70)",
    )
    parser.add_argument(
        "--status-mode", choices=("200", "2xx"), default="200",
        help="Compare only 200-200 pairs (default) or any 2xx-2xx pairs",
    )
    parser.add_argument(
        "--token-sort-weight", type=float, default=0.30,
        help="Weight of token_sort_ratio in the final score (0-1; default 0.30). "
             "The remaining weight goes to fuzz.ratio.",
    )
    parser.add_argument(
        "--batch-size", type=int, default=500,
        help="Number of records fetched from SQLite at a time (default 500)",
    )
    parser.add_argument(
        "--progress-every", type=int, default=10000,
        help="Print progress every N records; 0 disables progress messages",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if fuzz is None:
        print(
            "Error: the RapidFuzz library is missing. Install it with:\n"
            "  python -m pip install rapidfuzz",
            file=sys.stderr,
        )
        return 2

    if not 0.0 <= args.threshold <= 1.0:
        parser.error("--threshold must be in the range 0..1")
    if not 0.0 <= args.token_sort_weight <= 1.0:
        parser.error("--token-sort-weight must be in the range 0..1")
    if args.batch_size < 1:
        parser.error("--batch-size must be greater than zero")
    if args.progress_every < 0:
        parser.error("--progress-every must not be negative")

    try:
        process_database(args)
        return 0
    except (OSError, sqlite3.Error, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
