# Evidence map

The L0–L5 run uses the same units and six tables. The full pipeline selects levels 0 through 5 in a single run. T3 shows six distinct URL counts per depth. T5 covers all matched levels, and T6 divides each role count by all L0–L5 occurrences. The added contribution in the prose is the sum of summary.by_ring for levels 0, 1 and 2, divided by summary.occurrences. The generated validation.json compares the original index projection and L3–L5 role counts with history. L0–L2 have no historical context oracle.

## Repository reach in the current report

The [source run](../results/all_levels/run.json) contains the original artifact identities. Its [tables](../results/all_levels/tables.json) are unchanged in the [revised rendering](../results/all_levels/render/). Editorial findings in [the template](../templates/all_levels.md) are specific to this run. The report-only command regenerates the six tables. The following calculations document the additional interpretation and must be checked again for any other corpus or classifier.

* Cumulative coverage uses [extras.json](../results/all_levels/extras.json) → cumulative at depths 0, 1 and 2. Count each indexed spelling at its minimum depth across the corpus and divide by all distinct spellings. T4 instead counts each file–URL pair.
* [role_reach.sql](role_reach.sql) selects occurrences whose single role is FOLLOW_INSTRUCTIONS or AUTHORITY_TRANSFER. A request to read, an unresolved role and the bibliographic false positive do not enter this subset. The query accepts all surfaces and flags as in T6. Each occurrence counts once. The result is [role_reach.json](../results/all_levels/role_reach.json), including the query and input fingerprints.
* The two roles account for 358 + 146 = 504 occurrences in 476 distinct files and 263 + 116 − 2 = 377 repositories. Repository reach is 377 divided by 122,498 repositories with at least one matched textual occurrence (0.31%). Among those 377 repositories, 139 have hits only in linked files, 232 only in main files and 6 in both. The 36.87% share uses 377 as its denominator. The 35.32% share uses 178 linked occurrences divided by 504.
* Group separately by rating. Among the same 377 repositories, 209 have hits only at L0–L2, 153 only at L3–L5 and 15 in both groups. Group rates use 100,000 × 275 / 3,412,271 and 100,000 × 229 / 1,450,086. These are descriptive counts of rule matches, with repeated occurrences included. They do not measure vulnerabilities, agent behaviour or a causal effect of the level.

To recheck the additional analysis, run from the package directory with the original occurrence export available. This reads the completed JSONL without starting a pipeline.

```bash
"$PY" -B - ../data/derived/replication/run/contexts.jsonl <<'PY'   # path of the completed full run's occurrence export
import sys, duckdb
from pathlib import Path
from gitskills_replication.common import identity, query, read, sha

sql = Path("docs/role_reach.sql")
expected = read("results/all_levels/role_reach.json")
assert expected.pop("source") == identity(sys.argv[1])
assert expected.pop("query_sha256") == sha(sql)
with duckdb.connect(config={"threads": 4}) as db:
    actual, = query(db, sql.read_text(), [sys.argv[1]])
assert actual == expected
print(actual)
PY
```

## Historical baseline

The six tables are numbered in reading order in [the frozen report](../reference/original_report.md). Values in [expected_results.json](../reference/expected_results.json) are regression oracles only. The original source files are identified by their paths below relative to v2 and by SHA-256 in [provenance.json](../reference/provenance.json). A missing project commit is recorded as null. The snapshot has a separate Git revision and per-file checksums.

## Shared inputs

* **S** uses GitSkills artifacts and artifact_siblings from the [snapshot manifest](../reference/snapshot.json). The original SQL is in loaders/data_loader.py, Loader._create_missing_views. The checked work.duckdb views use those predicates. Keep dedup_primary = 1, content_fetched = 1, content_sha_ok in (1, 2), non-null text of trimmed length > 5. Join siblings to retained (repo_full_name, path) using (repo_full_name, artifact_path) and keep files with positive size, fetched non-null text and the same length threshold. No sibling SHA filter.
* **I** uses S and the original url_helpers/url_chains_creator.py, find_url_chains, with URL parsing from url_helpers/url_extractor.py. The recorded index is db_dir/work.duckdb.url_chains, also exported as url_helpers/url_chains.jsonl. File F = (repo, artifact, source_file). Link P = (F, indexed URL spelling). One shortest chain per reached F, one row per P. See [results/STATUS.md](../results/STATUS.md) (current-parser variant) for index version drift.
* **L** uses the external malicious_url_analysys_v2/url_rings.parquet joined on (repo, url). A level belongs to a repository and exact index spelling. L3–L5 do not exhaust the index.
* **C** uses I, S and L. The only report population is intents_analysys/url_rings_intents/results/rings_3_4_5/run-hee5qqla, method url-context-13, rings 3, 4, 5, all depths, no ranking limit. sources.py, passages.py, usage.py, pipeline.py and statistics.py select files, re-extract text targets and assign one decision per occurrence before retaining the requested levels. Context URL is the cleaned target. indexed_url, where present, retains the matching I spelling. The separate ring_5/run-6v07cs7u has top_n = 20 and file cards. It is an overlap check only. No addition or union of the runs.
* **A** refers to author_a/aggregate.py, functions index_counts, depth_counts and context_counts. These read I and the saved runs. Code that writes report tables from raw numerators in this package is in [report.py](../gitskills_replication/report.py). The shared result is results/<run>/tables.json and its Markdown rendering.

## Table lineage

| Table | Upstream and historical calculation | Unit, deduplication and denominator | Replication output |
|---|---|---|---|
| T1. Corpus | S → A.index_counts, raw_artifacts, raw_artifact_siblings, valid_artifacts, valid_siblings | Distinct repository names in the main table. Count all main rows and sibling file rows, excluding directories. Valid counts after S. No percentages. | dataset.json, index.json → sources → T1 |
| T2. URL inventory | I → A.index_counts, scope all, direct and indirect. host_v2 = get_domain. | Distinct P. Depth 0 and > 0 divided by all P. Distinct URL strings and non-null hostnames. Distinct F over all retained main and sibling files. Distinct repos with P over retained main repos. | index.json → scopes, overlap → T2 |
| T3. Depth and levels | I + L → A.depth_counts using grouping sets by depth and globally | Distinct URL, F and repo per depth. Denominators are all distinct I URLs, all retained S files including unreachable ones, and all retained S repos. L columns count distinct URL strings within each level, without percentages. Recompute overall distinct sets, never sum the rows. | index.json → by_depth, depth_totals, depth_denominators → T3 |
| T4. Pairs by depth | I → A.depth_counts | Each P contributes to exactly one depth. Divide by the total number of P. The separate artifact_urls_at_min_depth count groups by (repo, artifact, url) and is not used in this table. | index.json → by_depth.file_urls → T4 |
| T5. Context coverage | C → summary.json, contexts.jsonl, unmatched.jsonl → A.context_counts | Count distinct repo, F, cleaned URL and host among retained occurrences. Divide by the corresponding whole I counts from T2. Direct and indirect counts use individual text occurrences divided by all retained occurrences. | context.json → summary → T5 |
| T6. Roles | C → occurrences[].category × ring → A.context_counts | Each retained text position in each retained content version contributes once, including repeats, code, examples and quotations. Sum across selected levels for each row and divide by all retained occurrences, including UNKNOWN. | context.json → categories_by_ring → T6 |

## Statements outside the tables

| Statement | Numerator or check | Denominator or evidence |
|---|---|---|
| Total retained files | valid_artifacts rows + distinct valid_siblings keys | S counts under the original convention, including any main/sibling name collision |
| Directories | raw_artifact_siblings where entry_type = dir | excluded from both file totals |
| URL spellings only in linked files | all distinct URLs minus distinct depth-0 URLs | all distinct URLs in I |
| First two depths | T4 counts at 0 + 1 | all P, round after adding |
| Longest path | maximum recorded depth | observed, no configured cutoff |
| Repository–URL keys and variation of L | labels.json → index_repo_urls, multi_level_urls and multi_level_urls_345 from metrics.coverage | Count distinct (repo, url), then count spellings with multiple distinct verdicts in the indexed label keys, both across all levels and within 3–5 |
| Indexed, matched and missed | selected P, minus missing_file_urls, and count of unmatched records | missed divided by selected P. Multiple text positions never increase P. |
| Dominant role, unresolved, reading, following and authority | respective T6 rows | T6 total including UNKNOWN |
| L5 script host | count by domain for L5 and SCRIPT_INCLUDE | all L5 SCRIPT_INCLUDE occurrences |
| Bibliographic false positive | C, PROMPT_OVERRIDE, override_with_source, References, line 342, content hash 0a4016d711e203bb1aae3481d9ef41c6d7a5fdcf854a586315fcb7c7f68ca8b8 | case inspection of a link title, no adjustment to T6, no independent annotation |

The validation command compares each table header, row label, count, denominator and displayed percentage against the archived Markdown, independently of JSON comparison. Decimal rounding is performed at display time. Additional analyses have separate output and do not supply the historical tables.


## Reproduction graph and checks

Use [reproduction.toml](../config/reproduction.toml), population historical, all repositories and depths, levels 3, 4 and 5, all roles. The [commands](../README.md) run the following functions via run_pipeline.py. Paths in code references below are relative to gitskills_replication/.

| Stage | Function or query | Checked output in this package |
|---|---|---|
| prepare | dataset.views and dataset.prepare use S from the 76 Parquet shards | [dataset](../results/baseline/dataset.json) |
| index | index.build_index → graph.find_url_chains → url_extractor with legacy=True | [graph](../results/baseline/graph.json) and index_comparison in labels |
| labels | metrics.coverage, workflow.label_stage, index.compare_index, exact join key and level selection | [labels](../results/baseline/labels.json) |
| stats | metrics.index_counts selects distinct scope totals, grouping sets, overlap and hosts | [index](../results/baseline/index.json) |
| contexts | sources._select_files → SourceFile.versions → contexts._analyze_file → usage.classify_occurrences | [selection](../results/baseline/selection.json) and record hashes in [run](../results/baseline/run.json) |
| aggregate | aggregate.summarize recounts each record with statistics.Counts | [context](../results/baseline/context.json) |
| report | report.tables, report.facts and templates/report.md | [tables](../results/report/tables.json) and [facts](../results/report/facts.json) |
| validate | validate.parse_tables, checks and compare, plus original hashes | [full comparison](../results/baseline/validation.json) |
| audit | audit.SOURCE_QUERIES, source_audit and aggregate.overlap | [archival checks](../results/archived/audit.json) |
| extras and sample | extras.additional and extras.sample | [extensions](../results/baseline/extras.json) and [sampling design](../results/baseline/sample_design.json) |

The independent [preflight](../results/audit/historical_recheck.json) ran both original aggregation functions against the archived sources. Its [complete output](../results/audit/recomputed.json) equals expected_results.json, including the L5-only auxiliary summary. In the packaged computation the historical index source path, run directory name, ranking limit and number of review records are provenance, not estimates. The compact main-run summary stores the first three names from each ranking as in the original aggregation. Its evidence excludes auxiliary control counts. The original copies retain their historical relative links.

## Diagnostic for compound Markdown keys

This optional, read-only source check expands the unmatched classes in audit.json. It uses a completed full run before large artifacts are removed. It yields [the detailed breakdown](../results/audit/unmatched_detail.json). “inspect” is a subtotal. Both records in that subtotal lack the required closing parenthesis. The other 30 missing pairs are separately verified by comparing main and sibling texts in audit.source_audit. These are counts of indexed keys, not a count of lost textual occurrences.

```bash
python -B - "$GITSKILLS" results/runs/full <<'PY'
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from run_pipeline import options
from gitskills_replication import dataset
from gitskills_replication.aggregate import records, file_key
from gitskills_replication.common import connect, save
from gitskills_replication.url_extractor import clean_url, iter_url_matches

out = Path(sys.argv[2])
cfg = options(["full","--dataset",sys.argv[1]])
rows = []
for r in records(out/"unmatched.jsonl"):
    key = r["indexed_url"]
    if "](" in key:
        rows.append((*file_key(r),key,clean_url(key)))
with TemporaryDirectory(dir=out) as tmp, connect(cfg,tmp) as db:
    dataset.views(db,cfg)
    db.execute("CREATE TABLE misses(repo VARCHAR,artifact VARCHAR,source_file VARCHAR,key_url VARCHAR,target VARCHAR)")
    db.executemany("INSERT INTO misses VALUES (?,?,?,?,?)",rows)
    db.execute("""CREATE TEMP TABLE candidates AS
        SELECT m.*,c.url IS NOT NULL exact_key FROM misses m
        LEFT JOIN read_parquet(?) c ON m.repo=c.repo AND m.artifact=c.artifact
            AND m.source_file=c.source_file AND m.target=c.url""",[str(out/"chains.parquet")])
    stats = Counter()
    for key,target,exact in db.execute("SELECT key_url,target,exact_key FROM candidates").fetchall():
        if key.split("](",1)[0]!=target:
            stats["different_label"] += 1
        elif exact:
            stats["exact_key_first"] += 1
        else:
            stats["inspect"] += 1
    remaining = db.execute("""SELECT key_url,target,content FROM candidates
        JOIN valid_artifacts ON repo_full_name=repo AND path=artifact
        WHERE NOT exact_key AND source_file='SKILL.md' AND split_part(key_url,'](',1)=target""").fetchall()
    for key,target,content in remaining:
        spans = [raw for raw,u in iter_url_matches(content,legacy=True) if u==key]
        if spans and all(content[m.start()+len(key):m.start()+len(key)+1]!=")" for m in spans):
            stats["inspect_no_closing_parenthesis"] += 1
    save(out/"unmatched_detail.json",dict(stats))
    print(dict(stats))
PY
```
