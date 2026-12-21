# Execution record

## Current L0–L5 report

The supplied [full run](all_levels/run.json) finished on 2026-12-14. The [report](../report.md) was rendered from its compact intermediates on 2026-12-15 and re-rendered in English, with English table labels and number formatting, on 2026-12-21; the frozen L3–L5 reference report and aggregates were re-rendered the same way from unchanged numbers. All 347 cells of the six tables match the supplied run. The [validation](all_levels/render/validation.json) checks the historical index projection, L3–L5 role counts and internal consistency. Independent read-only checks of the recorded files confirmed stage hashes, the 60 depth-by-level URL counts and the 78 role-by-level counts, including zeros. The two-role [repository analysis](all_levels/role_reach.json) uses the same occurrence export. See the [query and interpretation](../docs/RESULTS_MAP.md#repository-reach-in-the-current-report).

## Historical L3–L5 evidence

Evidence was collected on 2026-12-14. Stage receipts contain UTC timestamps, software versions, SHA-256 identities, populations, timings and execution checks. The archived and full paths were run independently. The [preflight](audit/historical_recheck.json) preceded the reconstruction. A complete raw-data rerun was then executed with the final Python sources. All files in the original v2 tree were treated as read-only. The [final source check](audit/integrity.json) found no change among the 46 recorded files.

**Verified** means that the stated check was executed successfully. **Mismatch** means an observed difference against a specified historical criterion. **Not run** means that no corresponding result is claimed. Stage completion alone does not establish accuracy of the classifier.

| Path and stage | Status | Empirical check |
|---|---|---|
| Original author_a/aggregate.py preflight | Verified | Both original functions and both historical runs. The [entire recomputation](audit/recomputed.json) equals the frozen expected JSON object. |
| Full prepare | Verified | All 76 source shard identities, 242,717 retained repositories, 1,877,917 roots and 3,481,634 retained siblings. |
| Full index | Verified | 1,877,917 packages, 4,084,164 P. Zero rows in each direction of EXCEPT ALL including chain and depth. |
| Full labels | Verified | 2,933,984 distinct labels. No duplicate keys, missing labels, conflicts or extra joined rows. |
| Full stats | Verified | Every historical numerical index field matches, including overlap, denominators, depth rows, top hosts and totals. |
| Full contexts | Verified | 452,922 eligible files. Byte equality of contexts.jsonl and unmatched.jsonl with run-hee5qqla. |
| Full aggregate | Verified | 1,228,520 selected P, 3,019 unmatched P, 1,450,086 textual occurrences. Recount matches classification and the archived summary. |
| Full report and validation | Verified | [Full comparison](baseline/validation.json) has no issues. The same Markdown, facts and tables were obtained via archive and report. |
| Archive prepare, index, labels, stats, contexts, aggregate, report and validate | Verified | [Archival comparison](archived/validation.json) and [input manifest](archived/intermediates.json). JSONL was recounted. |
| Archive audit | Verified | Original DuckDB and JSONL index multisets match. Eight archived file identities match. Identical L5 positions and roles in both runs. |
| L5 flag metadata across runs | Mismatch | Only flag_source differs on 702 of 804 matched occurrences. No records are added to the main run. |
| Portable report, TeX, PDF and validate | Verified | [Comparison](report/validation.json) passed against historical tables. The rendered L3–L5 report is [report/report.md](report/report.md). |
| Demo prepare through validate, extras and sample | Verified | [Internal checks](synthetic/validation.json) and fixture tests only. No empirical claim. |
| Extension matrices, coverage, concentration and reach | Verified | Totals reconcile with the full role summary. Independent full builds agree on [extras](baseline/extras.json). |
| Stratified sample export | Verified | 72 unlabelled rows in 24 populated strata. Two identical SHA-256 digests for repeated exports. |
| Current parser prepare | Verified | Same 76 files and population as the baseline. |
| Current parser index, labels and stats against history | Mismatch | [Variant](variant/labels.json) has 33,658 archived-only and 30,991 rebuilt-only rows. Old labels miss 21,925 new keys. Two variant runs agree with one another. |
| Current parser contexts through report | Not run | The label snapshot is incomplete for these keys. A revised team artifact is needed for a comparable variant. |
| Manual annotation, agent execution, new L ratings, crawling | Not run | Outside the reproduction. No manual gold standard or dynamic evidence was supplied. |
| Unit, regression and integration checks | Verified | [20 passed](tests.json), including intentional failure cases for percentages, key multiplicity, schemas and incompatible populations. |
| Isolated package copy | Verified | [Portable check](audit/portable_check.json) ran report, demo and the full test suite from a copy with no neighbouring v2 modules or private sample. The report and demo tables matched the originals. |

## Comparison coverage

| Table | T1 | T2 | T3 | T4 | T5 | T6 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Compared cells including headers, labels and blank cells | 12 | 16 | 84 | 48 | 16 | 90 | 266 |
| Differences | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The full historical comparison omits only location and export metadata from the scientific aggregate comparison. The auxiliary run and the complete unmodified aggregate object are covered by the original preflight. The archived label artifact is checked by SHA-256. Full-stage text equality is stronger than counts alone, independent of regenerated file ordering in the Parquet index.

## Repeating the measured runs

Use the [README setup](../README.md) to set PY, GITSKILLS and LABELS. The new output paths below avoid mixing fresh work with compact evidence.

```bash
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" \
  --threads 12 --workers 24 --memory 16GB --out results/runs/replica \
  --stage prepare index labels stats contexts aggregate report validate extras sample
"$PY" -B run_pipeline.py archive --dataset "$GITSKILLS" --labels "$LABELS" \
  --threads 8 --memory 12GB --out results/runs/recount \
  --stage prepare index labels stats contexts aggregate report validate audit
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" --parser current \
  --threads 12 --workers 24 --memory 16GB --out results/runs/variant --stage prepare index labels stats
"$PY" -B run_pipeline.py report --pdf --out results/runs/portable
"$PY" -B run_pipeline.py demo --out results/runs/synthetic \
  --stage prepare index labels stats contexts aggregate report validate extras sample
"$PY" -B -m unittest discover -s tests -v
```

[Full](baseline/run.json), [archive](archived/run.json), [variant](variant/run.json), [report](report/run.json) and [demo](synthetic/run.json) receipts detail the actual runs. During development a missing host-parser import interrupted an early classification attempt. The import was fixed and classification was rerun from its inputs. An early archive audit and the repeated current-parser stats process were interrupted externally (exit 143). The audit subsequently ran to completion and variant stats were resumed with --reuse --stage stats from verified dependencies. No partial counts are presented. The final full sequence ran from the original shards through sample without interruption.

## Retention and limits

[Output checks](audit/output_checks.json) were completed before compaction. Large rebuilt Parquet and JSONL files are represented here by their hashes, counts and comparison results. They can be regenerated with the commands above. The working unlabelled text sample is kept separately under the ignored local results/private/ directory. It is not required for testing. The synthetic example is retained in full. Do not try to resume pruned stages from these evidence directories. Use report mode for standalone reproduction from reference/intermediates, or rerun full to recreate the large files.

Source-control metadata for this project was absent from the workspace. Its exact original commit and the historic extractor revision remain unknown. The GitSkills checkout revision and all observed Parquet identities are recorded separately. Upstream representative selection, the semantics of SHA status 2 and unobserved contents of omitted copies are not established by the reproduced counts.
