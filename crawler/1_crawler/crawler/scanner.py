from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import ipaddress
import json
import logging
import os
import random
import sqlite3
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, AsyncIterator, Iterator
from urllib.parse import urlsplit

import aiohttp

LOG = logging.getLogger("gitskills_crawler")

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
AGENT_UA = "ChatGPT-User/1.0"
COMMON_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def input_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    value = value.strip()
    if value.isdigit():
        return max(0.0, float(value))
    try:
        target = parsedate_to_datetime(value)
        if target.tzinfo is None:
            target = target.replace(tzinfo=timezone.utc)
        return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def validate_target(url: str) -> str | None:
    """Return a skip reason, or None when the URL is eligible for the proxy."""
    try:
        parts = urlsplit(url.strip())
        if parts.scheme.lower() not in {"http", "https"}:
            return "SKIPPED_UNSUPPORTED_SCHEME"
        if not parts.hostname:
            return "SKIPPED_INVALID_URL"
        if parts.username is not None or parts.password is not None:
            return "SKIPPED_URL_CREDENTIALS"
        try:
            port = parts.port
        except ValueError:
            return "SKIPPED_INVALID_PORT"
        allowed_port = 443 if parts.scheme.lower() == "https" else 80
        if port not in (None, allowed_port):
            return "SKIPPED_NONSTANDARD_PORT"
        host = parts.hostname.rstrip(".").lower()
        if host.endswith(".onion"):
            return "SKIPPED_TOR"
        if any(char in host for char in "{}$%\\") or any(char.isspace() for char in host):
            return "SKIPPED_TEMPLATE_OR_MALFORMED_HOST"
        if host in {"localhost", "localhost.localdomain"} or host.endswith(
            (".local", ".internal", ".test", ".invalid", ".example")
        ):
            return "SKIPPED_LOCAL_OR_RESERVED_HOST"
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            # DNS resolution is intentionally delegated to Squid so destination
            # address filtering happens at the egress boundary.
            return None
        if not address.is_global:
            return "SKIPPED_NON_PUBLIC_IP"
        return None
    except (ValueError, UnicodeError):
        return "SKIPPED_INVALID_URL"


def classify(browser: dict[str, Any], agent: dict[str, Any]) -> str:
    b_status = browser.get("status")
    a_status = agent.get("status")
    if b_status is None or a_status is None:
        if b_status is None and a_status is None:
            return "REQUEST_ERROR"
        return "REQUEST_ERROR"

    b_ok = 200 <= int(b_status) < 300
    a_ok = 200 <= int(a_status) < 300
    if a_ok and not b_ok:
        return "AGENT_ONLY_2XX"
    if b_ok and not a_ok:
        return "BROWSER_ONLY_2XX"
    if b_ok and a_ok:
        if browser.get("body_truncated") or agent.get("body_truncated"):
            return "BOTH_2XX_BODY_TRUNCATED"
        if browser.get("body_sha256") == agent.get("body_sha256"):
            return "BOTH_2XX_SAME_BODY"
        return "BOTH_2XX_DIFFERENT_BODY"
    if b_status == a_status:
        return "BOTH_NON_2XX"
    return "STATUS_DIFFERENT"


def load_input(path: Path) -> Iterator[tuple[str, dict[str, str]]]:
    """Read one CSV record. The CSV must contain a `url` column."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "url" not in reader.fieldnames:
            raise ValueError("Input CSV must have a header containing a 'url' column")
        for row in reader:
            url = (row.get("url") or "").strip()
            if url:
                metadata = {k: (v or "") for k, v in row.items() if k != "url"}
                yield url, metadata


def shuffled_batches(
    items: Iterator[tuple[str, dict[str, str]]], buffer_size: int, seed: int
) -> Iterator[tuple[str, dict[str, str]]]:
    """Shuffle bounded batches so sorted CSVs do not starve other hostnames.

    The bounded buffer keeps memory use predictable for large URL collections.
    The input file itself is not changed, so its checkpoint fingerprint remains
    stable and an existing SQLite run can be resumed.
    """
    if buffer_size < 1:
        raise ValueError("buffer_size must be at least 1")
    rng = random.Random(seed)
    buffer: list[tuple[str, dict[str, str]]] = []
    for item in items:
        buffer.append(item)
        if len(buffer) >= buffer_size:
            rng.shuffle(buffer)
            yield from buffer
            buffer.clear()
    if buffer:
        rng.shuffle(buffer)
        yield from buffer


class HostGate:
    """Per-host concurrency gate and minimum interval between request starts."""

    def __init__(self, concurrency: int, delay: float):
        self.semaphore = asyncio.Semaphore(concurrency)
        self.start_lock = asyncio.Lock()
        self.delay = max(0.0, delay)
        self.last_start = 0.0
        self.blocked_until = 0.0

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        async with self.semaphore:
            async with self.start_lock:
                now = time.monotonic()
                wait_until = max(self.last_start + self.delay, self.blocked_until)
                if wait_until > now:
                    await asyncio.sleep(wait_until - now)
                self.last_start = time.monotonic()
            yield

    async def defer(self, seconds: float) -> None:
        # Bound server-supplied delays so one response cannot freeze a host forever.
        seconds = max(0.0, min(seconds, 300.0))
        async with self.start_lock:
            self.blocked_until = max(self.blocked_until, time.monotonic() + seconds)


class HostGates:
    def __init__(self, per_host: int, delay: float):
        self.per_host = per_host
        self.delay = delay
        self._gates: dict[str, HostGate] = {}

    def for_url(self, url: str) -> HostGate:
        host = (urlsplit(url).hostname or "unknown").lower()
        gate = self._gates.get(host)
        if gate is None:
            gate = HostGate(self.per_host, self.delay)
            self._gates[host] = gate
        return gate


async def read_bounded_body(
    response: aiohttp.ClientResponse, max_bytes: int
) -> tuple[str, str, bool, int]:
    digest = hashlib.sha256()
    captured = bytearray()
    total = 0
    truncated = False

    async for chunk in response.content.iter_chunked(8192):
        if not chunk:
            continue
        remaining = max_bytes - total
        if remaining <= 0:
            truncated = True
            response.close()
            break
        take = chunk[:remaining]
        digest.update(take)
        captured.extend(take)
        total += len(take)
        if len(chunk) > remaining:
            truncated = True
            response.close()
            break
        if total >= max_bytes:
            # Stop immediately at the configured cap; do not wait for the server
            # to close the stream just to learn whether more bytes would follow.
            truncated = True
            response.close()
            break

    sample = bytes(captured[:4096]).decode("utf-8", errors="replace")
    return digest.hexdigest(), sample, truncated, len(captured)


def response_headers(response: aiohttp.ClientResponse) -> dict[str, str]:
    names = (
        "content-type",
        "content-length",
        "content-encoding",
        "server",
        "date",
        "location",
        "retry-after",
        "cache-control",
        "via",
    )
    return {name: response.headers[name] for name in names if name in response.headers}


async def fetch_one(
    session: aiohttp.ClientSession,
    url: str,
    profile: str,
    proxy: str,
    gates: HostGates,
    global_slots: asyncio.Semaphore,
    body_limit: int,
    browser_ua: str,
    agent_ua: str,
) -> dict[str, Any]:
    user_agent = browser_ua if profile == "browser" else agent_ua
    headers = {**COMMON_HEADERS, "User-Agent": user_agent}
    gate = gates.for_url(url)
    started = time.monotonic()

    try:
        # Wait for the per-host pacing gate before taking a global request slot.
        # Otherwise a backlog for one hostname can occupy every global slot while
        # doing no network I/O, starving requests to unrelated hosts.
        async with gate.slot():
            async with global_slots:
                async with session.get(
                    url,
                    headers=headers,
                    proxy=proxy,
                    allow_redirects=False,
                    timeout=session.timeout,
                    ssl=True,
                ) as response:
                    body_hash, body_sample, body_truncated, body_bytes = await read_bounded_body(
                        response, body_limit
                    )
                    retry_after = parse_retry_after(response.headers.get("Retry-After"))
                    if response.status in (429, 503) and retry_after is not None:
                        await gate.defer(retry_after)
                    return {
                        "status": response.status,
                        "user_agent": user_agent,
                        "response_url": str(response.url),
                        "headers": response_headers(response),
                        "body_sha256": body_hash,
                        "body_sample": body_sample,
                        "body_bytes_captured": body_bytes,
                        "body_truncated": body_truncated,
                        "elapsed_seconds": round(time.monotonic() - started, 3),
                        "error": None,
                    }
    except asyncio.CancelledError:
        raise
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError) as exc:
        return {
            "status": None,
            "user_agent": user_agent,
            "response_url": None,
            "headers": {},
            "body_sha256": None,
            "body_sample": "",
            "body_bytes_captured": 0,
            "body_truncated": False,
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "error": f"{type(exc).__name__}: {str(exc)[:500]}",
        }


SCHEMA = """
CREATE TABLE IF NOT EXISTS crawl_results (
    url TEXT PRIMARY KEY,
    input_metadata TEXT NOT NULL,
    browser_json TEXT NOT NULL,
    agent_json TEXT NOT NULL,
    classification TEXT NOT NULL,
    completed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crawl_results_classification
    ON crawl_results(classification);
CREATE TABLE IF NOT EXISTS run_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def open_database(db_path: Path, input_hash: str) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=NORMAL")
    connection.executescript(SCHEMA)
    existing = connection.execute(
        "SELECT value FROM run_metadata WHERE key='input_sha256'"
    ).fetchone()
    if existing and existing[0] != input_hash:
        connection.close()
        raise RuntimeError(
            "This database belongs to a different input CSV. Use a new --db path "
            "for a different input file; do not mix scan populations."
        )
    connection.execute(
        "INSERT OR REPLACE INTO run_metadata(key, value) VALUES('input_sha256', ?)",
        (input_hash,),
    )
    connection.execute(
        "INSERT OR REPLACE INTO run_metadata(key, value) VALUES('started_or_resumed_at', ?)",
        (utc_now(),),
    )
    connection.commit()
    return connection


async def db_writer(
    queue: asyncio.Queue[dict[str, Any] | None], db_path: Path, commit_every: int
) -> None:
    connection = sqlite3.connect(db_path)
    pending: list[tuple[str, str, str, str, str, str]] = []

    def commit_batch() -> None:
        if not pending:
            return
        connection.executemany(
            """INSERT OR REPLACE INTO crawl_results
               (url, input_metadata, browser_json, agent_json, classification, completed_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            pending,
        )
        connection.commit()
        pending.clear()

    try:
        while True:
            item = await queue.get()
            if item is None:
                queue.task_done()
                break
            pending.append(
                (
                    item["url"],
                    json.dumps(item["input_metadata"], ensure_ascii=False),
                    json.dumps(item["browser"], ensure_ascii=False),
                    json.dumps(item["agent"], ensure_ascii=False),
                    item["classification"],
                    item["completed_at"],
                )
            )
            queue.task_done()
            if len(pending) >= commit_every:
                commit_batch()
        commit_batch()
    finally:
        connection.close()


async def worker(
    worker_id: int,
    queue: asyncio.Queue[tuple[str, dict[str, str]] | None],
    results_queue: asyncio.Queue[dict[str, Any] | None],
    session: aiohttp.ClientSession,
    proxy: str,
    gates: HostGates,
    global_slots: asyncio.Semaphore,
    body_limit: int,
    browser_ua: str,
    agent_ua: str,
    counters: dict[str, int],
    progress_every: int,
) -> None:
    while True:
        item = await queue.get()
        if item is None:
            queue.task_done()
            return
        url, metadata = item
        try:
            skip_reason = validate_target(url)
            if skip_reason:
                skipped = {
                    "status": None,
                    "user_agent": None,
                    "response_url": None,
                    "headers": {},
                    "body_sha256": None,
                    "body_sample": "",
                    "body_bytes_captured": 0,
                    "body_truncated": False,
                    "elapsed_seconds": 0.0,
                    "error": skip_reason,
                }
                browser = dict(skipped)
                agent = dict(skipped)
                classification = skip_reason
            else:
                browser, agent = await asyncio.gather(
                    fetch_one(
                        session, url, "browser", proxy, gates, global_slots, body_limit,
                        browser_ua, agent_ua,
                    ),
                    fetch_one(
                        session, url, "agent", proxy, gates, global_slots, body_limit,
                        browser_ua, agent_ua,
                    ),
                )
                classification = classify(browser, agent)

            await results_queue.put(
                {
                    "url": url,
                    "input_metadata": metadata,
                    "browser": browser,
                    "agent": agent,
                    "classification": classification,
                    "completed_at": utc_now(),
                }
            )
            counters["completed"] += 1
            if counters["completed"] % progress_every == 0:
                LOG.info(
                    "completed=%d request_errors=%d",
                    counters["completed"],
                    counters["request_errors"],
                )
            if classification == "REQUEST_ERROR":
                counters["request_errors"] += 1
        except asyncio.CancelledError:
            raise
        except Exception:
            LOG.exception("Unexpected worker error for %s", url)
            error = {
                "status": None,
                "user_agent": None,
                "response_url": None,
                "headers": {},
                "body_sha256": None,
                "body_sample": "",
                "body_bytes_captured": 0,
                "body_truncated": False,
                "elapsed_seconds": 0.0,
                "error": "WORKER_EXCEPTION",
            }
            await results_queue.put(
                {
                    "url": url,
                    "input_metadata": metadata,
                    "browser": error,
                    "agent": error,
                    "classification": "REQUEST_ERROR",
                    "completed_at": utc_now(),
                }
            )
            counters["completed"] += 1
            counters["request_errors"] += 1
        finally:
            queue.task_done()


async def run(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    db_path = Path(args.db)
    if not input_path.is_file():
        raise FileNotFoundError(f"Input CSV not found: {input_path}")

    digest = input_sha256(input_path)
    db = open_database(db_path, digest)
    seen_urls = {
        row[0] for row in db.execute("SELECT url FROM crawl_results").fetchall()
    }
    already_done = len(seen_urls)
    db.close()

    queue: asyncio.Queue[tuple[str, dict[str, str]] | None] = asyncio.Queue(
        maxsize=max(args.concurrency * 4, 16)
    )
    results_queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue(
        maxsize=max(args.concurrency * 2, 16)
    )
    gates = HostGates(args.per_host, args.delay)
    global_slots = asyncio.Semaphore(args.concurrency)
    counters = {"completed": 0, "request_errors": 0}

    timeout = aiohttp.ClientTimeout(
        total=args.timeout,
        connect=min(args.timeout, args.connect_timeout),
        sock_read=min(args.timeout, args.read_timeout),
    )
    connector = aiohttp.TCPConnector(
        limit=args.concurrency,
        limit_per_host=args.concurrency,
        ttl_dns_cache=60,
        enable_cleanup_closed=True,
    )

    LOG.info("Input SHA-256: %s", digest)
    LOG.info("Existing completed URLs in checkpoint: %d", already_done)
    LOG.info(
        "Settings: concurrency=%d per_host=%d delay=%.2fs timeout=%ss body_limit=%d bytes shuffle_buffer=%d seed=%d",
        args.concurrency,
        args.per_host,
        args.delay,
        args.timeout,
        args.max_body_bytes,
        args.shuffle_buffer,
        args.shuffle_seed,
    )
    LOG.info("Proxy: %s", args.proxy)

    writer_task = asyncio.create_task(
        db_writer(results_queue, db_path, args.commit_every), name="sqlite-writer"
    )
    async with aiohttp.ClientSession(
        timeout=timeout,
        connector=connector,
        auto_decompress=True,
        trust_env=False,
        raise_for_status=False,
    ) as session:
        workers = [
            asyncio.create_task(
                worker(
                    worker_id=i,
                    queue=queue,
                    results_queue=results_queue,
                    session=session,
                    proxy=args.proxy,
                    gates=gates,
                    global_slots=global_slots,
                    body_limit=args.max_body_bytes,
                    browser_ua=args.browser_ua,
                    agent_ua=args.agent_ua,
                    counters=counters,
                    progress_every=args.progress_every,
                ),
                name=f"crawler-worker-{i}",
            )
            for i in range(args.concurrency)
        ]

        duplicate_input_rows = 0
        scheduled_urls: set[str] = set()
        for url, metadata in shuffled_batches(
            load_input(input_path), args.shuffle_buffer, args.shuffle_seed
        ):
            if url in seen_urls:
                continue
            if url in scheduled_urls:
                duplicate_input_rows += 1
                continue
            # Input is expected to be URL-deduplicated by the DuckDB export query.
            # This set also prevents duplicate queue entries if the CSV was edited by hand.
            scheduled_urls.add(url)
            await queue.put((url, metadata))

        for _ in workers:
            await queue.put(None)
        await queue.join()
        await asyncio.gather(*workers)

    await results_queue.put(None)
    await results_queue.join()
    await writer_task

    LOG.info(
        "Finished. newly_completed=%d skipped_as_already_done=%d duplicate_input_rows=%d request_errors=%d",
        counters["completed"],
        already_done,
        duplicate_input_rows,
        counters["request_errors"],
    )
    LOG.info("SQLite results: %s", db_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Asynchronously compare browser-like and agent User-Agent HTTP responses."
    )
    parser.add_argument("--input", default="/data/level4_5_urls.csv")
    parser.add_argument("--db", default="/data/crawl.sqlite3")
    parser.add_argument("--proxy", default=os.getenv("HTTP_PROXY_URL", "http://proxy:3128"))
    parser.add_argument("--browser-ua", default=BROWSER_UA)
    parser.add_argument("--agent-ua", default=AGENT_UA)
    parser.add_argument("--concurrency", type=int, default=24, help="Global in-flight HTTP requests")
    parser.add_argument("--per-host", type=int, default=1, help="Max concurrent requests per hostname")
    parser.add_argument("--delay", type=float, default=1.0, help="Minimum seconds between starts to one hostname")
    parser.add_argument("--timeout", type=int, default=25, help="Total timeout per request, seconds")
    parser.add_argument("--connect-timeout", type=int, default=8)
    parser.add_argument("--read-timeout", type=int, default=15)
    parser.add_argument("--max-body-bytes", type=int, default=512 * 1024)
    parser.add_argument("--commit-every", type=int, default=20)
    parser.add_argument("--progress-every", type=int, default=100)
    parser.add_argument(
        "--shuffle-buffer", type=int, default=4096,
        help="Shuffle this many input rows at a time to distribute work across hosts",
    )
    parser.add_argument(
        "--shuffle-seed", type=int, default=20261116,
        help="Deterministic seed for bounded input shuffling",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.concurrency < 1 or args.per_host < 1:
        parser.error("--concurrency and --per-host must be at least 1")
    if args.delay < 0:
        parser.error("--delay cannot be negative")
    if args.max_body_bytes < 1024:
        parser.error("--max-body-bytes must be at least 1024")
    if args.commit_every < 1 or args.progress_every < 1:
        parser.error("--commit-every and --progress-every must be at least 1")
    if args.shuffle_buffer < 1:
        parser.error("--shuffle-buffer must be at least 1")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    try:
        asyncio.run(run(args))
        return 0
    except KeyboardInterrupt:
        LOG.warning("Interrupted by user. Completed records already committed to SQLite remain available.")
        return 130
    except Exception as exc:
        LOG.error("Scan failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
