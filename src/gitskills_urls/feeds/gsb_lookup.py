# Provenance: v2/malicious_url_analysys_v2/gsb_lookup.py (Author B); only the paths block (HERE/... -> config) and the run instructions in the docstring were changed; state of the original as of 2026-12-06 (copy, original untouched).
"""Google Safe Browsing Lookup API v4 (threatMatches:find) for the URLs from url_rings, in batches of 500.

Running (after `pip install -e .` in the package directory):
    python -m gitskills_urls.feeds.gsb_lookup                # full run, resumable
    python -m gitskills_urls.feeds.gsb_lookup --import-only  # only import JSONL -> rings.duckdb

Scope: unique URLs from url_rings.parquet at levels 1..5, excluding templates (is_template). Level 0 is skipped.
Files in data/derived/feeds/: gsb_lookup_hits.jsonl (hits and errors only), gsb_lookup_progress.json (progress), gsb_lookup.log.
At the end: the url_verdicts table (source = 'gsb_v4_lookup') and a row in verdict_runs in rings.duckdb.
Key: the GSB_API_KEY variable or the file ~/.config/google-safe-search/.env. The key is never logged.
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

import duckdb
import requests

from gitskills_urls import config

PARQUET = config.URL_RINGS_PARQUET          # input: url_rings from stage 2
RINGS_DB = config.RINGS_DB_PATH             # output: tables url_verdicts, verdict_runs
HITS = config.FEEDS_DIR / "gsb_lookup_hits.jsonl"
PROGRESS = config.FEEDS_DIR / "gsb_lookup_progress.json"
LOG = config.FEEDS_DIR / "gsb_lookup.log"
ENV_FILE = Path.home() / ".config/google-safe-search/.env"

ENDPOINT = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
LISTS_ENDPOINT = "https://safebrowsing.googleapis.com/v4/threatLists"
BATCH = 500
DELAY = 1.0
SOURCE = "gsb_v4_lookup"
SELECTION = "url_rings.parquet: level BETWEEN 1 AND 5 AND NOT is_template"
THREAT_TYPES = ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"]
CATEGORY = {
    "SOCIAL_ENGINEERING": "phishing / social engineering",
    "MALWARE": "malware",
    "UNWANTED_SOFTWARE": "unwanted software",
    "POTENTIALLY_HARMFUL_APPLICATION": "potentially harmful application",
}
VERDICT_COLUMNS = ["url", "source", "verdict", "category", "detail", "match_level", "checked_at"]
VERDICT_SCHEMA = ("url VARCHAR, source VARCHAR, verdict VARCHAR, category VARCHAR, detail VARCHAR, "
                  "match_level VARCHAR, checked_at TIMESTAMP")


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def log(msg):
    line = f"{now()} {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)   # data/derived/feeds is created on first write, not on import
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_key():
    key = os.environ.get("GSB_API_KEY", "").strip()
    if not key and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("export "):
                line = line[7:]
            if line.startswith("GSB_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        sys.exit("Missing key: set GSB_API_KEY or put it in ~/.config/google-safe-search/.env")
    return key


def candidates():
    """Returns (list of URLs to send, map sent -> [originals])."""
    con = duckdb.connect()
    rows = con.execute(f"""
        SELECT DISTINCT url FROM read_parquet('{PARQUET}')
        WHERE level BETWEEN 1 AND 5 AND NOT is_template AND url IS NOT NULL AND trim(url) <> ''
        ORDER BY url
    """).fetchall()
    con.close()
    sent_to_orig = {}
    for (u,) in rows:
        original = u.strip()
        sent = original if "://" in original else "http://" + original.lstrip("/")
        sent_to_orig.setdefault(sent, []).append(original)
    return list(sent_to_orig.keys()), sent_to_orig


def query(session, key, batch):
    """Returns (list of matches, None) or (None, error code)."""
    body = {
        "client": {"clientId": "gitskills-research", "clientVersion": "2.0"},
        "threatInfo": {
            "threatTypes": THREAT_TYPES,
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": u} for u in batch],
        },
    }
    for attempt in range(6):
        try:
            r = session.post(ENDPOINT, params={"key": key}, json=body, timeout=60)
        except requests.RequestException as exc:
            log(f"network error: {type(exc).__name__}; attempt {attempt + 1}")
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 200:
            return r.json().get("matches", []), None
        if r.status_code == 400:
            return None, "bad_request"
        text = r.text[:300].replace("\n", " ")
        if r.status_code == 403 and ("API key" in text or "API_KEY" in text or "PERMISSION_DENIED" in text):
            sys.exit(f"Key rejected (HTTP 403): {text}")
        if r.status_code in (403, 429):
            wait = 60 * (attempt + 1)
            log(f"HTTP {r.status_code} (rate limit?): {text}; waiting {wait}s")
            time.sleep(wait)
            continue
        if r.status_code >= 500:
            log(f"HTTP {r.status_code}; attempt {attempt + 1}")
            time.sleep(10 * (attempt + 1))
            continue
        return None, f"http_{r.status_code}:{text}"
    return None, "gave_up"


def process(session, key, batch, sent_to_orig, hits_fh, stats):
    matches, err = query(session, key, batch)
    if err == "bad_request":
        if len(batch) == 1:
            stats["invalid"] += 1
            hits_fh.write(json.dumps({"error": "bad_request", "url_sent": batch[0],
                                      "urls_original": sent_to_orig.get(batch[0], [])}, ensure_ascii=False) + "\n")
            return
        mid = len(batch) // 2
        process(session, key, batch[:mid], sent_to_orig, hits_fh, stats)
        time.sleep(DELAY)
        process(session, key, batch[mid:], sent_to_orig, hits_fh, stats)
        return
    if err:
        stats["errors"] += 1
        log(f"batch error ({len(batch)} URLs): {err}")
        hits_fh.write(json.dumps({"batch_error": err, "n": len(batch), "first_url": batch[0]}, ensure_ascii=False) + "\n")
        return
    for m in matches:
        sent = (m.get("threat") or {}).get("url")
        stats["hits"] += 1
        hits_fh.write(json.dumps({
            "url_sent": sent,
            "urls_original": sent_to_orig.get(sent, [sent]),
            "threat_type": m.get("threatType"),
            "platform_type": m.get("platformType"),
            "cache_duration": m.get("cacheDuration"),
            "checked_at": now(),
        }, ensure_ascii=False) + "\n")


def run():
    key = load_key()
    session = requests.Session()
    r = session.get(LISTS_ENDPOINT, params={"key": key}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"Key test failed: HTTP {r.status_code} {r.text[:300]}")
    log(f"key OK; available threat lists: {len(r.json().get('threatLists', []))}")

    urls, sent_to_orig = candidates()
    n_batches = (len(urls) + BATCH - 1) // BATCH
    progress = json.loads(PROGRESS.read_text(encoding="utf-8")) if PROGRESS.exists() else {}
    start = int(progress.get("next_batch", 0))
    stats = progress.get("stats") or {"hits": 0, "errors": 0, "invalid": 0, "batches": 0}
    if progress and progress.get("n_urls") != len(urls):
        log("WARNING: the number of URLs changed since the previous run; starting from scratch")
        start, stats = 0, {"hits": 0, "errors": 0, "invalid": 0, "batches": 0}
        HITS.unlink(missing_ok=True)
    log(f"URLs to check: {len(urls):,} (unique after normalisation); batches: {n_batches}; starting from batch {start}")

    t0 = time.time()
    with HITS.open("a", encoding="utf-8") as hits_fh:
        for i in range(start, n_batches):
            batch = urls[i * BATCH:(i + 1) * BATCH]
            process(session, key, batch, sent_to_orig, hits_fh, stats)
            stats["batches"] += 1
            hits_fh.flush()
            PROGRESS.write_text(json.dumps({"next_batch": i + 1, "n_urls": len(urls), "n_batches": n_batches,
                                            "stats": stats, "updated_at": now()}), encoding="utf-8")
            if (i + 1) % 50 == 0 or i + 1 == n_batches:
                per_batch = (time.time() - t0) / max(i + 1 - start, 1)
                eta = per_batch * (n_batches - i - 1) / 60
                log(f"batch {i + 1}/{n_batches}; hits: {stats['hits']}; errors: {stats['errors']}; "
                    f"invalid URLs: {stats['invalid']}; ETA {eta:.0f} min")
            time.sleep(DELAY)
    log(f"END of run: {stats}")
    import_to_db(len(urls), stats)


def import_to_db(n_checked=None, stats=None):
    rows = [json.loads(l) for l in HITS.read_text(encoding="utf-8").splitlines() if l.strip()] if HITS.exists() else []
    hits = [r for r in rows if r.get("threat_type")]
    if n_checked is None and PROGRESS.exists():
        p = json.loads(PROGRESS.read_text(encoding="utf-8"))
        n_checked, stats = p.get("n_urls"), p.get("stats")
    try:
        con = duckdb.connect(str(RINGS_DB))
    except duckdb.Error as exc:
        log(f"Cannot open rings.duckdb for writing ({type(exc).__name__}); close other connections and run "
            f"gsb_lookup.py --import-only. The hits are in {HITS.name}.")
        return
    # Canonical schema: URL as the first column, then source, verdict, category, detail, match level.
    existing = [r[1] for r in con.execute("PRAGMA table_info('url_verdicts')").fetchall()] if con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = 'url_verdicts'").fetchone()[0] else None
    if existing is not None and existing != VERDICT_COLUMNS:
        others = con.execute("SELECT count(*) FROM url_verdicts WHERE source <> ?", [SOURCE]).fetchone()[0]
        if others:
            log(f"WARNING: url_verdicts has the old column layout {existing} and {others} rows from other sources; not rebuilding")
        else:
            con.execute("DROP TABLE url_verdicts")
            existing = None
    if existing is None:
        con.execute(f"CREATE TABLE url_verdicts ({VERDICT_SCHEMA})")
    con.execute("""CREATE TABLE IF NOT EXISTS verdict_runs (
        source VARCHAR, run_at TIMESTAMP, n_checked BIGINT, n_hits BIGINT, selection VARCHAR, notes VARCHAR)""")
    con.execute("DELETE FROM url_verdicts WHERE source = ?", [SOURCE])
    records = []
    for h in hits:
        for original in h.get("urls_original") or [h.get("url_sent")]:
            records.append((original, SOURCE, "malicious", CATEGORY.get(h.get("threat_type"), h.get("threat_type")),
                            f"Safe Browsing: {h.get('threat_type')} / {h.get('platform_type')}", "url", h.get("checked_at")))
    if records:
        con.executemany("INSERT INTO url_verdicts (url, source, verdict, category, detail, match_level, checked_at) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)", records)
    con.execute("INSERT INTO verdict_runs VALUES (?, now(), ?, ?, ?, ?)",
                [SOURCE, n_checked, len(records), SELECTION, json.dumps(stats or {})])
    n_urls = con.execute("SELECT count(DISTINCT url) FROM url_verdicts WHERE source = ?", [SOURCE]).fetchone()[0]
    con.close()
    log(f"import OK: {len(records)} rows ({n_urls} distinct URLs) in url_verdicts, source={SOURCE}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--import-only", action="store_true", help="only load gsb_lookup_hits.jsonl into rings.duckdb")
    args = parser.parse_args()
    if args.import_only:
        import_to_db()
    else:
        run()
