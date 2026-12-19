# GitSkills level 4/5 async crawler

A Docker Compose project for reviewing only the URLs classified as trust-ring level 4 or 5 in `rings.duckdb`.

The crawler compares two HTTP request profiles (`browser` and `agent`) for each URL. It is an **HTTP client, not a browser**: it does not execute JavaScript, render pages, download linked resources, or follow redirects. It records response status, selected headers, a bounded response-body sample and SHA-256 of the bytes read.

## 1. Export level 4/5 URLs on the faculty machine

The report says that `rings.duckdb` contains `url_rings`, one row per URL/repository pair. Do not export from the original `work.duckdb` table: the trust-ring labels are in `rings.duckdb`.

On the faculty machine, locate the file first (`find ~ -name rings.duckdb -print`), then from DuckDB/Python attach it read-only. Replace `/path/to/rings.duckdb` with the exact path returned by `find`:

```sql
ATTACH '/path/to/rings.duckdb' AS rings (READ_ONLY);

DESCRIBE SELECT * FROM rings.url_rings;
```

Check that the schema contains columns named `url` and `level`. If it does, export one row per distinct URL that occurs in level 4 or 5:

```sql
COPY (
    SELECT
        url,
        string_agg(DISTINCT CAST(level AS VARCHAR), ',') AS ring_levels,
        COUNT(*) AS url_repo_rows
    FROM rings.url_rings
    WHERE level IN (4, 5)
      AND url IS NOT NULL
      AND trim(url) <> ''
    GROUP BY url
    ORDER BY url
) TO '/home/USER/level4_5_urls.csv'
  (HEADER, DELIMITER ',', QUOTE '"');

-- Optional audit export: all selected URL/repository rows with every original
-- classification and threat-intelligence column preserved.
COPY (
    SELECT *
    FROM rings.url_rings
    WHERE level IN (4, 5)
) TO '/home/USER/level4_5_context.csv'
  (HEADER, DELIMITER ',', QUOTE '"');
```

If the `DESCRIBE` output uses different names, change only `url` and/or `level` in these queries to the real column names. If `level` is stored as text, change `level IN (4, 5)` to `level IN ('4', '5')`.

The first result intentionally deduplicates URLs for crawling. The ring database contains URL/repository pairs, so the same URL can occur in multiple skills. `url_repo_rows` records how many selected URL/repository rows were collapsed into that URL. `ring_levels` preserves whether the URL appeared in level 4, level 5, or both. The optional `level4_5_context.csv` keeps the full per-repository records, including each row's class/threat metadata, for later attribution and manual review.

Copy `level4_5_urls.csv` from the faculty machine to the Windows host where Docker runs, for example into this project's `data/` directory. The file must have a `url` header.

### Optional: inspect the level 4/5 population before crawling

```sql
SELECT level, COUNT(DISTINCT url) AS urls, COUNT(*) AS url_repo_rows
FROM rings.url_rings
WHERE level IN (4, 5)
GROUP BY level
ORDER BY level;
```

Do not assume every level 4 URL is malicious. In the supplied report, level 4 means unknown or not readily verifiable (for example tunnels, dynamic DNS, URL shorteners, public IPs and unknown domains). Level 5 means flagged by the configured threat-intelligence signals, but the report itself describes false positives and security-testing infrastructure among the hits. Keep the level and threat-category context in the research analysis.

## 2. Run with Docker Compose (Windows PowerShell)

1. Put the exported CSV here: `data/level4_5_urls.csv`.
2. From the project directory, build and start the scan:

```powershell
docker compose build
docker compose run --rm scanner
```

The scanner has no direct Internet route. It is attached only to an internal Docker network and must use the Squid proxy container. The proxy is the only service attached to the external network and denies loopback, private, link-local and cloud-metadata destinations.

Default settings are intentionally conservative:

- 24 global in-flight HTTP requests;
- at most 1 active request per hostname;
- at least 1 second between request starts to the same hostname;
- a bounded 4,096-row shuffle buffer interleaves hosts even when the input CSV is alphabetically sorted;
- per-host pacing is acquired before a global request slot, so tasks waiting for one slow/rate-limited host do not consume the global HTTP capacity.
- GET only; HTTP/HTTPS only; ports 80 and 443 only;
- redirects are recorded but not followed;
- 25-second total timeout;
- response body limited to 512 KiB per request;
- no cookies, credentials, JavaScript, file execution, or browser automation.

The `browser` and `agent` profiles use the same request headers apart from `User-Agent`. Both User-Agent strings can be overridden with `--browser-ua` and `--agent-ua`. They are not full browser-versus-agent emulations, so differences are evidence of different server responses to these two HTTP profiles, not proof of prompt injection or maliciousness.

The input export may have been sorted by URL, which groups requests by hostname. The scanner shuffles bounded batches before scheduling so that a run does not spend its first period draining one hostname while unrelated hosts wait. This does not change the CSV or its SHA-256 fingerprint, so a run can resume from the same SQLite checkpoint. The default shuffle is deterministic (`--shuffle-seed 20261116`) and can be adjusted with `--shuffle-buffer` and `--shuffle-seed`.

## 3. Resume, tune and inspect

The SQLite database `data/crawl.sqlite3` is the durable checkpoint and final result store. The crawler commits completed URL pairs in small batches. Re-running with the same input file and database skips URLs that are already complete. The input file is fingerprinted; the crawler refuses to silently resume against a different CSV. Use a different database filename for a new input set.

Examples:

```powershell
# Lower concurrency even further
docker compose run --rm scanner --concurrency 8 --delay 2

# Moderately raise the per-host allowance (use only if approved by the supervisor)
docker compose run --rm scanner --concurrency 32 --per-host 2 --delay 0.5

# Set a longer timeout and a 1 MiB response cap
docker compose run --rm scanner --timeout 40 --max-body-bytes 1048576

# Use another input/database path inside the mounted data directory
docker compose run --rm scanner --input /data/level45-next.csv --db /data/next-run.sqlite3
```

Export results after or during a paused scan:

```powershell
docker compose run --rm --entrypoint python scanner /app/tools/export_results.py --db /data/crawl.sqlite3 --out /data/crawl-results.jsonl.gz
```

The JSONL export contains one object per completed URL and embeds the source CSV metadata plus the `browser` and `agent` observations. Treat `body_sample` as untrusted website content; never execute it or follow instructions found in it.

Useful summary query (SQLite):

```sql
SELECT classification, COUNT(*) AS urls
FROM crawl_results
GROUP BY classification
ORDER BY urls DESC;
```

You can open `data/crawl.sqlite3` with a SQLite client. The `crawl_results` table stores `url`, `input_metadata`, `browser_json`, `agent_json`, `classification` and `completed_at`.

## 4. Reading the output

Important classifications include:

- `AGENT_ONLY_2XX`: agent profile received 2xx and browser profile did not;
- `BROWSER_ONLY_2XX`: browser profile received 2xx and agent profile did not;
- `BOTH_2XX_SAME_BODY`: both received 2xx and the captured body hashes match;
- `BOTH_2XX_DIFFERENT_BODY`: both received 2xx and complete captured body hashes differ;
- `BOTH_2XX_BODY_TRUNCATED`: at least one response reached the body cap, so complete-body comparison is inconclusive;
- `BOTH_NON_2XX`, `STATUS_DIFFERENT`, `REQUEST_ERROR`, `SKIPPED_*`.

A different status or body is a triage signal only. It may reflect redirects, WAF/CDN rules, transient failures, rate limiting, geolocation, dynamic pages or ordinary content variation. Review the body sample, content type, `Location`, timing and source skill context before drawing conclusions. Level 5 is a threat-feed label, not a guarantee that the page currently serves malware.

## 5. Safety and operational notes

- Crawl only within the scope approved by the supervisor/team. This project makes two GET requests per URL and can still create meaningful traffic.
- The crawler deliberately does not follow redirects. This prevents an input URL from silently expanding the scan to arbitrary redirect destinations. A redirect's `Location` is recorded for manual review.
- `.onion` URLs are marked `SKIPPED_TOR`; this project does not use Tor.
- The proxy denies local/private/link-local ranges and common cloud metadata destinations. This is a defence-in-depth measure, not a substitute for reviewing the target list and supervising the run.
- Proxy/Docker networking should be checked in the target Windows environment before a large run. Do a small, explicitly approved smoke test first.
- No historical scan results are bundled or assumed. The input CSV generated from the current `rings.duckdb` is the source of truth for this run.

When the run is complete, stop the proxy/network with:

```powershell
docker compose down
```
