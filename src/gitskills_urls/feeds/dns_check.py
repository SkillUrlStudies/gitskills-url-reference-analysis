# Provenance: v2/malicious_url_analysys_v2/dns_check.py (Author B); only the paths block (HERE/... -> config) and the run instructions in the docstring were changed; state of the original as of 2026-12-06 (copy, original untouched).
"""Host check against filtering resolvers: Cloudflare 1.1.1.2 and Quad9 9.9.9.9, with controls 1.1.1.1 and 9.9.9.10.

Running (after `pip install -e .` in the package directory):
    python -m gitskills_urls.feeds.dns_check                 # full run, resumable
    python -m gitskills_urls.feeds.dns_check --import-only   # import JSONL -> rings.duckdb

Scope: hostnames from url_rings.parquet at levels 2..5 (excluding IP addresses and templates).
For each host we query four resolvers for the A record and compare:
  - Cloudflare: 1.1.1.2 answers 0.0.0.0 (or EDE "Blocked/Filtered") where 1.1.1.1 returns a real address  -> cf_blocked
  - Quad9:      9.9.9.9 answers NXDOMAIN (or EDE)                       where 9.9.9.10 returns an address  -> q9_blocked
  - both control resolvers NXDOMAIN                                                                         -> dead (domain does not exist)
Output: dns_check_results.jsonl (one row per host), dns_check.log. The import creates the host_dns table and appends to url_verdicts
rows (source dns_cloudflare / dns_quad9, match_level host) for every URL on a blocked host.
"""
import argparse
import asyncio
import datetime as dt
import json
import sys
import time
from collections import Counter
from pathlib import Path

import duckdb
import dns.asyncresolver
import dns.edns
import dns.exception
import dns.resolver

from gitskills_urls import config

PARQUET = config.URL_RINGS_PARQUET          # input: url_rings from stage 2
RINGS_DB = config.RINGS_DB_PATH             # output: tables host_dns, url_verdicts
RESULTS = config.FEEDS_DIR / "dns_check_results.jsonl"
FLAT = config.FEEDS_DIR / "host_dns_flat.jsonl"
LOG = config.FEEDS_DIR / "dns_check.log"

RESOLVERS = {
    "cf_control": "1.1.1.1",
    "cf_filter": "1.1.1.2",
    "q9_control": "9.9.9.10",
    "q9_filter": "9.9.9.9",
}
CONCURRENCY = 24          # concurrent queries per resolver
LIFETIME = 4.0            # seconds per query (including retry)
CHUNK = 2000              # hosts per round
SELECTION = "url_rings.parquet: level BETWEEN 2 AND 5 AND host_class <> 'ip_public' AND NOT is_template"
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


def candidates():
    con = duckdb.connect()
    rows = con.execute(f"""
        SELECT DISTINCT host FROM read_parquet('{PARQUET}')
        WHERE level BETWEEN 2 AND 5 AND host_class <> 'ip_public' AND NOT is_template
          AND host IS NOT NULL AND host <> '' AND host NOT LIKE '%:%'
        ORDER BY host
    """).fetchall()
    con.close()
    return [h for (h,) in rows]


def ede_of(msg):
    out = []
    if msg is None:
        return out
    for opt in getattr(msg, "options", []) or []:
        if getattr(opt, "otype", None) == dns.edns.OptionType.EDE:
            out.append(f"{int(opt.code)}:{getattr(opt, 'text', '') or ''}")
    return out


async def query(resolver, host):
    for attempt in range(2):
        try:
            ans = await resolver.resolve(host, "A", lifetime=LIFETIME, raise_on_no_answer=False)
            answers = sorted({r.address for r in ans.rrset})[:8] if ans.rrset is not None else []
            return {"status": "NOERROR", "answers": answers, "ede": ede_of(ans.response)}
        except dns.resolver.NXDOMAIN as exc:
            msg = None
            try:
                responses = exc.responses() if callable(getattr(exc, "responses", None)) else None
                if responses:
                    msg = next(iter(responses.values()))
            except Exception:
                msg = None
            return {"status": "NXDOMAIN", "answers": [], "ede": ede_of(msg)}
        except dns.resolver.NoNameservers:
            return {"status": "SERVFAIL", "answers": [], "ede": []}
        except dns.resolver.LifetimeTimeout:
            if attempt == 0:
                continue
            return {"status": "TIMEOUT", "answers": [], "ede": []}
        except dns.exception.DNSException as exc:
            return {"status": type(exc).__name__, "answers": [], "ede": []}
    return {"status": "TIMEOUT", "answers": [], "ede": []}


def classify(r):
    cfc, cff, q9c, q9f = r["cf_control"], r["cf_filter"], r["q9_control"], r["q9_filter"]

    def alive(x):
        return x["status"] == "NOERROR" and bool(x["answers"]) and not set(x["answers"]) <= {"0.0.0.0"}

    def ede_block(x):
        return any(e.split(":")[0] in ("15", "16", "17") for e in x["ede"])

    cf_blocked = alive(cfc) and ((cff["status"] == "NOERROR" and set(cff["answers"]) <= {"0.0.0.0"}) or ede_block(cff))
    q9_blocked = alive(q9c) and (q9f["status"] == "NXDOMAIN" or ede_block(q9f))
    dead = cfc["status"] == "NXDOMAIN" and q9c["status"] == "NXDOMAIN"
    error = cfc["status"] in ("TIMEOUT", "SERVFAIL") and q9c["status"] in ("TIMEOUT", "SERVFAIL")
    if cf_blocked and q9_blocked:
        verdict = "blocked_both"
    elif cf_blocked:
        verdict = "blocked_cloudflare"
    elif q9_blocked:
        verdict = "blocked_quad9"
    elif dead:
        verdict = "dead"
    elif error:
        verdict = "error"
    elif alive(cfc) or alive(q9c):
        verdict = "alive"
    else:
        verdict = "no_a_record"
    return {"cf_blocked": bool(cf_blocked), "q9_blocked": bool(q9_blocked), "dead": bool(dead), "verdict": verdict}


async def run_async(todo):
    resolvers = {}
    for name, ip in RESOLVERS.items():
        res = dns.asyncresolver.Resolver(configure=False)
        res.nameservers = [ip]
        res.timeout = 2.0
        res.lifetime = LIFETIME
        res.cache = None
        res.use_edns(0, 0, 1232)
        resolvers[name] = res
    sems = {name: asyncio.Semaphore(CONCURRENCY) for name in RESOLVERS}
    counters = Counter()
    t0 = time.time()

    async def one(host):
        r = {"host": host}

        async def q(name):
            async with sems[name]:
                r[name] = await query(resolvers[name], host)

        await asyncio.gather(*(q(n) for n in RESOLVERS))
        r.update(classify(r))
        r["checked_at"] = now()
        return r

    with RESULTS.open("a", encoding="utf-8") as out:
        for start in range(0, len(todo), CHUNK):
            chunk = todo[start:start + CHUNK]
            results = await asyncio.gather(*(one(h) for h in chunk))
            for r in results:
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
                counters[r["verdict"]] += 1
            out.flush()
            done = start + len(chunk)
            rate = done / max(time.time() - t0, 1)
            log(f"{done:,}/{len(todo):,} hosts; {rate:.0f} hosts/s; ETA {(len(todo) - done) / max(rate, 0.1) / 60:.0f} min; "
                f"verdicts: {dict(counters)}")
    return counters


def run():
    hosts = candidates()
    done = set()
    if RESULTS.exists():
        for line in RESULTS.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["host"])
    todo = [h for h in hosts if h not in done]
    log(f"hosts in scope: {len(hosts):,}; already checked: {len(done):,}; to check: {len(todo):,}")
    if todo:
        counters = asyncio.run(run_async(todo))
        log(f"END of run: {dict(counters)}")
    import_to_db()


def ensure_verdict_tables(con):
    con.execute(f"CREATE TABLE IF NOT EXISTS url_verdicts ({VERDICT_SCHEMA})")
    cols = {r[1] for r in con.execute("PRAGMA table_info('url_verdicts')").fetchall()}
    if "category" not in cols:
        con.execute("ALTER TABLE url_verdicts ADD COLUMN category VARCHAR")
    con.execute("""CREATE TABLE IF NOT EXISTS verdict_runs (
        source VARCHAR, run_at TIMESTAMP, n_checked BIGINT, n_hits BIGINT, selection VARCHAR, notes VARCHAR)""")


def import_to_db():
    rows = {}
    for line in RESULTS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["host"]] = r
    FLAT.parent.mkdir(exist_ok=True)
    with FLAT.open("w", encoding="utf-8") as fh:
        for r in rows.values():
            fh.write(json.dumps({
                "host": r["host"], "verdict": r["verdict"], "cf_blocked": r["cf_blocked"], "q9_blocked": r["q9_blocked"],
                "dead": r["dead"],
                "cf_control": r["cf_control"]["status"], "cf_filter": r["cf_filter"]["status"],
                "q9_control": r["q9_control"]["status"], "q9_filter": r["q9_filter"]["status"],
                "cf_control_answers": ",".join(r["cf_control"]["answers"]),
                "cf_filter_answers": ",".join(r["cf_filter"]["answers"]),
                "q9_filter_ede": ";".join(r["q9_filter"]["ede"]), "cf_filter_ede": ";".join(r["cf_filter"]["ede"]),
                "checked_at": r["checked_at"],
            }, ensure_ascii=False) + "\n")
    try:
        con = duckdb.connect(str(RINGS_DB))
    except duckdb.Error as exc:
        log(f"Cannot open rings.duckdb for writing ({type(exc).__name__}); close other connections and run "
            f"dns_check.py --import-only")
        return
    ensure_verdict_tables(con)
    con.execute(f"""
        CREATE OR REPLACE TABLE host_dns AS
        SELECT * FROM read_json('{FLAT}', format='newline_delimited', columns={{
            'host': 'VARCHAR', 'verdict': 'VARCHAR', 'cf_blocked': 'BOOLEAN', 'q9_blocked': 'BOOLEAN', 'dead': 'BOOLEAN',
            'cf_control': 'VARCHAR', 'cf_filter': 'VARCHAR', 'q9_control': 'VARCHAR', 'q9_filter': 'VARCHAR',
            'cf_control_answers': 'VARCHAR', 'cf_filter_answers': 'VARCHAR', 'q9_filter_ede': 'VARCHAR',
            'cf_filter_ede': 'VARCHAR', 'checked_at': 'TIMESTAMP'}})
    """)
    con.execute("DELETE FROM url_verdicts WHERE source IN ('dns_cloudflare', 'dns_quad9')")
    con.execute(f"""
        INSERT INTO url_verdicts (url, source, verdict, category, detail, match_level, checked_at)
        SELECT r.url, 'dns_cloudflare', 'blocked', 'blocked by resolver Cloudflare 1.1.1.2',
               'answer 1.1.1.2: ' || coalesce(nullif(h.cf_filter_answers, ''), h.cf_filter) || coalesce(' EDE ' || nullif(h.cf_filter_ede, ''), ''),
               'host', h.checked_at
        FROM host_dns h JOIN (SELECT DISTINCT url, host FROM read_parquet('{PARQUET}')) r USING (host)
        WHERE h.cf_blocked
    """)
    con.execute(f"""
        INSERT INTO url_verdicts (url, source, verdict, category, detail, match_level, checked_at)
        SELECT r.url, 'dns_quad9', 'blocked', 'blocked by resolver Quad9 9.9.9.9',
               'answer 9.9.9.9: ' || h.q9_filter || coalesce(' EDE ' || nullif(h.q9_filter_ede, ''), ''),
               'host', h.checked_at
        FROM host_dns h JOIN (SELECT DISTINCT url, host FROM read_parquet('{PARQUET}')) r USING (host)
        WHERE h.q9_blocked
    """)
    summary = con.execute("SELECT verdict, count(*) FROM host_dns GROUP BY 1 ORDER BY 2 DESC").fetchall()
    n_hits = con.execute("SELECT count(*) FROM host_dns WHERE cf_blocked OR q9_blocked").fetchone()[0]
    con.execute("INSERT INTO verdict_runs VALUES (?, now(), ?, ?, ?, ?)",
                ["dns_cloudflare+dns_quad9", len(rows), n_hits, SELECTION, json.dumps(dict(summary))])
    n_rows = con.execute("SELECT source, count(*) FROM url_verdicts GROUP BY 1").fetchall()
    con.close()
    log(f"import OK: host_dns {len(rows):,} hosts; verdicts {dict(summary)}; url_verdicts per source: {n_rows}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--import-only", action="store_true")
    args = parser.parse_args()
    if args.import_only:
        import_to_db()
    else:
        run()
