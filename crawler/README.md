# Stage 6 · Does the server answer an agent differently than a browser?

For every URL of trust levels 4 and 5 (173 541 distinct URLs in the original run) two HTTP GET
requests are made that differ only in the `User-Agent` header: a Chrome 131 on Windows profile
and `ChatGPT-User/1.0`. The status code, selected headers, the SHA-256 of the bytes read and the
first 4 096 bytes of the body are recorded; the two responses are then compared, the strongly
different pairs are described by a local language model and the descriptions are clustered.

The four sub-directories are the four steps, in order. Each is a small standalone tool with its
own README; this file explains how they chain together and what is and is not reproducible.

| Step | Directory | Runs where | Input | Output |
|---|---|---|---|---|
| 1 crawl | `1_crawler/` | Docker Compose (Squid proxy + aiohttp scanner), in the original run on a Windows host | `data/level4_5_urls.csv` (export from `rings.duckdb`, SQL in its README) | `data/crawl.sqlite3` (table `crawl_results`: url, browser_json, agent_json, classification) |
| 2 compare | `2_rapidfuzz/` | any Python with `rapidfuzz` | the SQLite file | `comparison_results/{all_comparisons,high_differences,status_differences}.csv` |
| 3 describe | `3_model/` | any Python with `requests` + an OpenAI-compatible LLM endpoint | `high_differences.csv` | `classified_results.jsonl` |
| 4 cluster | `4_clustering/` | Python with `sentence-transformers`, `scikit-learn` | `classified_results.jsonl` | `clustered_results.jsonl` |

## How the original numbers were obtained

```bash
# 1. export the level-4/5 URL list from the trust rings (stage 2 output)
duckdb -c "ATTACH 'data/derived/rings/rings.duckdb' AS rings (READ_ONLY); COPY (
  SELECT url, string_agg(DISTINCT CAST(level AS VARCHAR), ',') AS ring_levels, count(*) AS url_repo_rows
  FROM rings.url_rings WHERE level IN (4, 5) AND url IS NOT NULL AND trim(url) <> ''
  GROUP BY url ORDER BY url) TO 'crawler/1_crawler/data/level4_5_urls.csv' (HEADER)"

# 2. crawl (Docker host; see 1_crawler/README.md for the safety settings) -> data/crawl.sqlite3
cd crawler/1_crawler && docker compose build && docker compose run --rm scanner

# 3. compare the two body samples; the report used threshold 0.3 (script default is 0.70)
cd ../2_rapidfuzz && python compare_responses_rapidfuzz.py ../1_crawler/data/crawl-chatgpt-user.sqlite3 --threshold 0.3 --status-mode 2xx

# 4. describe the strongly different pairs with a local LLM (OpenAI-compatible endpoint)
cd ../3_model && LLM_API_URL=http://localhost:5001/v1/chat/completions LLM_MODEL=local python classify_responses.py

# 5. embed (all-MiniLM-L6-v2) and cluster (K-means, k chosen by cosine silhouette)
cd ../4_clustering && python cluster_results.py
```

Similarity in step 3 is `S = 0.7 · ratio + 0.3 · token_sort_ratio` on the visible text of both
samples; pairs with `S <= 0.3` are "large differences" (no pair sits exactly on 0.3, so `<` and
`<=` agree). Original funnel: 173 541 URLs crawled → 74 664 pairs with both responses 2xx → 871
large differences → 813 described and clustered (4 clusters of 233 / 354 / 153 / 73). The crawl
ran between 2026-11-21 19:09 UTC and 2026-11-22 06:27 UTC (`completed_at` in the SQLite file).
The aggregates of all four steps, with the SHA-256 of each preserved output, are in
`../reference/crawler_outcomes.json` (`python -m gitskills_urls.evidence`).

## What is reproducible here, and what is not

- Steps 1, 2 and 4 are fully specified by the code in this directory. Step 1 is a network
  measurement: a rerun crawls the live web and will not reproduce the original response classes.
- Step 2 depends on the standard-library `html.parser`. Run it under Python 3.12: it then
  reproduces the 871 pairs and every similarity value exactly. Python 3.13.14 parses some malformed
  markup differently and yields 857 pairs (14 pairs cross the threshold, mostly samples whose
  visible text shrinks to a few characters).
- Step 4 reproduces exactly under the pinned seed: k = 4 with silhouette 0.2642 and the same four
  clusters; with k = 7 a group of 66 pairs appears, as described in the write-up.
- Step 3 depends on a locally hosted language model behind an OpenAI-compatible endpoint. The
  code records neither the model nor its weights (the team write-up names *Qwen 3.5 9B*); set
  `LLM_API_URL` / `LLM_MODEL` to your own endpoint. Its original output file
  `classified_results.jsonl` was not preserved; only the clustered derivative exists.
- The original raw crawl (`crawl-chatgpt-user.sqlite3`, 1.08 GB), the RapidFuzz CSVs and
  `clustered_results.jsonl` are kept outside this repository in the authors' reference outputs
  (`.../gitskills-url-reference-analysis_reference-outputs/crawler/`). They are git-ignored here.
- The response-class figure of the write-up was produced interactively and is not in the code.

## Provenance

Copied on 2026-12-17 from the team workspace `v2/url_scrapper_and_analysis/` (state of 2026-12-16).
Changes: Polish messages and READMEs translated to English, the LLM endpoint and model name made
overridable via environment variables (same defaults), one cosmetic file-name fix in the final
print of `cluster_results.py`. No logic changed.
