# Reference aggregates for stages 2 and 6

`replication/results/` stores the validated aggregates of stages 1 and 4 (Tables 1-4 of the
write-up). This directory does the same for the two stages whose outputs are large, network-dated
and therefore not tracked in git: the trust rings (stage 2) and the browser-vs-agent crawl
(stage 6). The two JSON files hold the numbers the write-up quotes, together with the SHA-256 of
every input they were computed from. They were generated from the original run outputs with

```bash
python -m gitskills_urls.evidence --rings <url_rings.parquet> --crawl-db <crawl.sqlite3> \
    --comparisons <all_comparisons.csv> --clustered <clustered_results.jsonl> --out reference/
```

(`src/gitskills_urls/evidence.py`; with no arguments it reads the paths a rerun of the pipeline
writes to). Nothing here contains a URL, a host name or a repository name.

## rings_levels.json (stage 2, second pass of `notebooks/02_trust_rings.ipynb`, 2026-12-01)

Distinct (repo, url) pairs, URLs, hosts and repositories per level, computed from
`url_rings.parquet` (SHA-256 `caea56e6…`, the same file `replication/reference/provenance.json` pins
as the `labels` input of stage 4). Write-up statements covered:

| Statement | Field |
|---|---|
| 2,933,984 repository-URL pairs | `pairs` |
| 275 flagged URLs on 61 hosts in 181 repositories | `by_level.5` |
| 173,266 L4 URLs; 173,541 L4 + L5 candidates for the crawl | `by_level.4.urls` + `by_level.5.urls` |
| 6,522 URLs with more than one label | `urls_with_multiple_levels` |

`level5` additionally splits the 275 URLs by threat category, by origin (`wild`,
`security_tooling`, `benchmark`, see `src/gitskills_urls/benchmarks.py`) and by the feed(s) that
flagged them. The category and feed labels are the stored strings of the original run (some in
Polish, the validated data); a rerun of the notebook writes the same partition with English
labels. One URL carries the annotation `cert_pl:host` from a feed that was later dropped from the
package; the annotation never promoted anything, so the levels are unaffected.

## crawler_outcomes.json (stage 6, `crawler/`)

Three sections, one per preserved output:

* `crawl` — the SQLite checkpoint of `crawler/1_crawler` (173,541 candidate URLs, requests
  completed between 2026-11-21 19:09 UTC and 2026-11-22 06:27 UTC). `classifications` are the
  scanner's own classes; `outcome_table` maps them onto the nine rows of the write-up's HTTP table
  (`BOTH_NON_2XX` = neither profile 2xx with the same status, `STATUS_DIFFERENT` = neither 2xx with
  different statuses, all `SKIPPED_*` classes = skipped before any request). Also: 74,664 both-2xx
  pairs, 70,836 complete pairs (40.82 %), 82.90 % of them identical, 3,505 one-profile-only URLs.
* `comparison` — `all_comparisons.csv` of `crawler/2_rapidfuzz` run with `--threshold 0.3
  --status-mode 2xx`: 74,664 compared pairs, 871 at or below the threshold (no pair sits exactly on
  it, so `<` and `<=` agree).
* `clustering` — `clustered_results.jsonl` of `crawler/4_clustering`: 813 pairs the model marked
  as substantially different (871 - 58), four clusters of 354 / 233 / 153 / 73.

The two Windows Defender detections mentioned in the write-up were observed interactively on the
crawling host and left no file; they are not reproducible from these outputs.

## Verification against a rerun of the package (2026-12-19)

The package was re-run offline from the raw dataset on the research server (96 cores; about
12 minutes end to end) and compared with the original outputs:

| Step | Command | Result |
|---|---|---|
| Stage 1 corpus + index | `run_pipeline.py full --levels 0 1 2 3 4 5 --stage prepare index` | `chains.parquet` with 4,084,164 pairs; stage-4 `validate` finds the index identical to the historical one |
| Stage 2 trust rings | `02_trust_rings.ipynb` executed with `nbconvert` on the pinned feeds and the original verdict tables (`url_verdicts`, `host_dns` of 2026-11-11) | the level of every one of the 2,933,984 (repo, url) pairs equals the reference; `by_level` and the level-5 split in `rings_levels.json` reproduce exactly. The regenerated file differs from the reference only in stored text: English labels instead of Polish ones in `threat_category`, `flag_source` and `detail`, and the dropped `cert_pl:host` annotation on one URL |
| Stage 4 roles + tables | `run_pipeline.py full --levels 0 1 2 3 4 5 --reuse --stage labels stats contexts aggregate report validate` | T2–T6 and `facts.json` identical to `replication/results/all_levels/`; all 347 cells. `validate` still reports three issues by design: `labels.bytes`, `labels.sha256` (the regenerated parquet is not the pinned file) and, as a consequence, the T1 header rendered as a variant |
| Stage 6, step 2 | `compare_responses_rapidfuzz.py --threshold 0.3 --status-mode 2xx` on the preserved SQLite | Python 3.12: 74,664 compared pairs, 871 selected, every similarity value equal to the preserved CSV. Python 3.13.14: 857 selected (standard-library `html.parser` change) |
| Stage 6, step 4 | `cluster_results.py` on the preserved 813 descriptions | k = 4, silhouette 0.2642, the same four clusters with the same members; k = 7 gives a group of 66 pairs |

Before the feed snapshots were pinned, the same rerun refreshed the Tranco list and the PSL
(both older than 30 days) and moved 21,169 pairs between levels 2, 3 and 4 while leaving level 5
unchanged. The notebook now never refreshes an existing file in `data/raw/feeds/`.
