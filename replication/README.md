# GitSkills replication · static URL reachability and context

This directory is the corpus, URL-index and role-classification backbone of the repository
(stages 1 and 4 in the top-level `entrypoint.ipynb`). It was written as a self-contained,
validated replication module; it is kept here verbatim apart from the path configuration in
`config/reproduction.toml` and this README. Reports: [L0–L5](results/all_levels/render/report.md)
(the tables used in the team write-up), [historical L3–L5](results/report/report.md).

## All six levels

The L0–L5 report can be rebuilt offline from the [checked run](results/all_levels/) without reprocessing GitSkills. From this directory use the repository's Python environment (see the top-level README) and, for `--pdf`, the TeX tools described below.

```bash
PY=../.venv/bin/python
"$PY" -B run_pipeline.py report --levels 0 1 2 3 4 5 \
  --intermediates results/all_levels --out results/runs/preview --reuse --pdf
```

The six tables reproduce the supplied run. The interpretation also uses a [separate repository count](docs/RESULTS_MAP.md#repository-reach-in-the-current-report) for two roles. The default `report` command without the extended parameters still reproduces L3–L5.

A full L0–L5 recomputation writes its run to `../data/derived/replication` (the `out` path in the configuration). Large working files stay in its run/ subdirectory. The extended validation checks the full corpus and index against the original experiment and compares each L3–L5 role count. L0–L2 have internal consistency checks only.

## Historical baseline

This offline module rebuilds the skill corpus, indexes local paths and URLs, joins external L ratings, classifies textual occurrences into 13 roles and reproduces six tables. It does not crawl URLs, run skills, query reputation services or assign L ratings. The historical baseline is the team's [working report](reference/original_report.md).

Read the [L3–L5 report](results/report/report.md), [execution evidence](results/STATUS.md), [method](docs/METHODOLOGY.md), [data contract](docs/DATA_SCHEMA.md) and [table lineage](docs/RESULTS_MAP.md).

## Installation

Run the following commands from this directory. The module can also be copied on its own; in that case start in the directory containing run_pipeline.py. Python 3.11+ is needed for tomllib and hashlib.file_digest. The tested Linux environment uses CPython 3.13.14, DuckDB 2.0.0 and NumPy 2.5.4. DuckDB needs NumPy to register the Python host function in the stats stage. No import from other modules of this repository is required.

```bash
cd replication
python3 -m venv .venv              # or reuse the repository's ../.venv, which already has duckdb and numpy
.venv/bin/python -m pip install -r requirements.txt
PY=.venv/bin/python
```

Offline installation can use an approved local wheel directory and pip's --no-index and --find-links options. Only --pdf needs Pandoc and pdfLaTeX with babel (English), Latin Modern, geometry, booktabs, array, microtype, graphicx, xcolor, fancyhdr and hyperref. The checked build used Pandoc 3.10 and TeX Live 2026. Neither tests nor Markdown rendering require TeX.

## Quick paths without large inputs

```bash
"$PY" -B run_pipeline.py --help
"$PY" -B run_pipeline.py report --out results/runs/report
"$PY" -B run_pipeline.py report --pdf --out results/runs/print
"$PY" -B run_pipeline.py demo --out results/runs/demo
"$PY" -B -m unittest discover -s tests -v
```

* **report** verifies the checksums and population of the small [archival intermediates](reference/intermediates/intermediates.json), generates tables.json, facts.json and report.md, and compares them with the frozen reference. These intermediates were recomputed from filtered sources, the original index and archived JSONL. No raw-data recomputation takes place in report mode. The expected table cells are read only for validation.
* **demo** converts [a readable synthetic fixture](tests/fixtures/demo.json) into small Parquet files under the chosen output, then runs the full algorithm with internal checks. Its report is marked DEMO. Counts from this mode have no empirical interpretation.
* **full** starts with both original GitSkills relations and external label data. It calculates the graph and classifies text again. The old database is optional for an additional row-level comparison. It never supplies rows to the full computation.
* **archive** also prepares the source population, then reuses the saved index and recounts archived JSONL. This gives an independent bridge between report-only and full reproduction. The extra audit stage needs both archived runs.

Use a new empty --out per run. Defaults are under results/runs/MODE. Rerunning commands against an existing output requires --reuse, except a standalone validation. A mode or population change requires another directory. The supplied evidence under results/ is a compact record of completed experiments. Use fresh run directories for new calculations.

## Obtain the full inputs

1. Obtain the team's frozen GitSkills checkout or the same revision of [mvaccargiu/gitskills](https://huggingface.co/datasets/mvaccargiu/gitskills/tree/ebab17454a7c236f8f26b183567f1a126f42e3f8/data). The recorded checkout revision is `ebab17454a7c236f8f26b183567f1a126f42e3f8`. The local dataset card cites Destefanis, Graziotin, Vaccargiu and Ortu, *GitSkills: A Dataset of Agent Skills on GitHub*, [dataset DOI](https://doi.org/10.5281/zenodo.21875637). The file hashes determine equivalence across distributions. Obtain actual Parquet data, not Git LFS pointers or a repacked dataset with a different layout.
2. Keep the original file names under data/artifacts/ and data/artifact_siblings/. The manifest records 78 observed Parquet files across four tables. Only the 76 shards of the two source relations, 13,406,205,681 bytes in total, are consumed. Point --dataset at the checkout root or its data directory. No repo metadata or mining-runs table is needed.
3. Obtain the team's external url_rings.parquet. The checked SHA-256 is `caea56e62cc55d8e45fb8282b35c67214b307ab681091d08f69e41b93713b9bf`. The file has 2,933,984 distinct (repo, url) keys. The supplier controls the level method. No new label file can be inferred from this module. The exact [schemas](docs/DATA_SCHEMA.md) and [manifest](reference/provenance.json) are included.
4. In this repository the snapshot lives in `../data/raw/gitskills` and the labels in `../data/derived/rings/url_rings.parquet` (written by `notebooks/02_trust_rings.ipynb`); both are the defaults in [reproduction.toml](config/reproduction.toml), so no CLI paths are needed. All paths in that file are relative to this directory. CLI paths are resolved relative to the invoking directory and override the file.

```bash
GITSKILLS=../data/raw/gitskills
LABELS=../data/derived/rings/url_rings.parquet
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" --out ../data/derived/replication
```

The measured full run used --threads 12 --workers 24 --memory 16GB. Defaults are four DuckDB threads, four worker processes and 6GB per connection. The memory limit applies to each DuckDB connection. Workers also hold Python objects. Use fewer workers on smaller hosts. Allow tens of GB of free scratch space under the output directory in addition to the snapshot. The final raw context JSONL alone was about 1.12 GB. Temporary partitions are cleaned after normal completion. Each run can take several minutes or longer depending on I/O and memory.

## Stages, restart and validation

The default stage order for full, archive and demo is prepare → index → labels → stats → contexts → aggregate → report → validate. A specified --stage list runs in the supplied order. Reuse verifies prior receipts, software versions, population, dependency timestamps and artifact hashes. Keep the external sources available for resumed raw-data stages. Start a new run after a source or code change. Report mode can operate solely on compact intermediates. Reusing an existing report directory renders it again.

```bash
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" \
  --out results/runs/staged --stage prepare index labels stats
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" \
  --out results/runs/staged --reuse --stage contexts aggregate report validate
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" \
  --out results/runs/staged --reuse --stage extras sample
"$PY" -B run_pipeline.py full --out results/runs/staged --stage validate
"$PY" -B run_pipeline.py report --intermediates results/runs/staged --out results/runs/from-full
"$PY" -B run_pipeline.py report --out results/runs/report --stage validate
```

* prepare writes inputs.json and dataset.json. index writes chains.parquet and graph.json. labels audits the join in labels.json. stats writes index.json for corpus, overlap and depth statistics. contexts writes contexts.jsonl, unmatched.jsonl and selection.json. aggregate independently recounts these in context.json. report also writes an intermediates.json file manifest. The compact files are enough for later table reproduction with the same population settings.
* validate checks count identities and denominators, versioned inputs, all six Markdown tables including headings, cell text and percentages, and the historical raw aggregates used in them. A successful baseline produces historical / verified and 266 cells in validation.json. Recorded fingerprints of contexts and unmatched records are compared to the archived run when available. With a historical database present, labels also records the exact multiset difference including depth and chain. For a standalone full run without this optional database, that extra index row comparison is absent. A full record regeneration and table comparison are still available.
* A discrepancy returns a nonzero exit code and an issue path in validation.json. Invalid inputs may stop earlier with an error and failed stage receipt in run.json. An invalid compact manifest stops before rendering. Inspect labels.json and the failed stage before retrying. Deliberate negative tests print mismatches. The final unittest status determines test success.
* Subsets, changed depth bounds, other level selections, category restrictions and the current parser receive internal checks only. They are labelled as variants. A different snapshot or labels with baseline settings fails historical validation. Keep custom runs separate. Full and archive classification data must come from the same package and label version.

## Historical archive and source audit

The archive and audit modes and the optional row-level index comparison need three historical artifacts from the original 2026 team workspace: the old `work.duckdb` index and the two archived role-classification runs (`rings_3_4_5/run-hee5qqla`, `ring_5/run-6v07cs7u`). They are not produced by this repository and are not tracked in it; the configuration expects them under `../data/derived/historical/` (obtain them from the authors' reference outputs), or use --historical-index, --archive and --control to supply other locations. Full and report modes do not need them. The audit optionally compares the JSONL index at url_helpers/url_chains.jsonl beside the original db_dir. The database is attached read-only. The main run uses all L3–L5 occurrences. The second run is checked for overlap only.

```bash
"$PY" -B run_pipeline.py archive --dataset "$GITSKILLS" --labels "$LABELS" \
  --out results/runs/archive --stage prepare index labels stats contexts aggregate report validate audit
"$PY" -B run_pipeline.py report --intermediates results/runs/archive --out results/runs/from-archive
```

## Alternative questions and sampling

```bash
"$PY" -B run_pipeline.py demo --repositories demo/alpha --levels 4 5 --min-depth 2 --max-depth 3 \
  --categories SCRIPT_INCLUDE --out results/runs/small
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" --sample-repos 500 --seed 2027 \
  --levels 0 1 2 3 4 5 --threads 4 --workers 2 --memory 6GB --out results/runs/survey
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" --parser current \
  --out results/runs/current --stage prepare index labels stats
"$PY" -B run_pipeline.py full --dataset "$GITSKILLS" --labels "$LABELS" --reuse \
  --out results/runs/full --stage extras sample --sample-per-stratum 3
```

--repositories accepts exact names. --sample-repos selects a deterministic subset before primary filtering. Depth bounds filter indexed pairs after traversal. Level selection determines the contextual population and level columns. --categories limits T6, optional role breakdowns and annotation sampling. The full category summary remains available and percentages retain all selected occurrences as the denominator. Set --seed consistently across all stages of a run. A selected population with no retained main files is rejected.

extras writes separate matrices, reach, concentration and coverage in extras.json. sample exports unlabelled annotation.jsonl and the separate sample_design.json. Default roles are FOLLOW_INSTRUCTIONS, AUTHORITY_TRANSFER, READ_INSTRUCTIONS, UNKNOWN and REFERENCE. Do not mix the design with the annotation sheet. Do not open or execute extracted URLs or code. Keep raw text, manifests containing names and the historical references under review before release.

## Python integration

Run from the package root or make that directory available on the Python import path. The following uses the local fixture. Wrap full executions in a main guard for multiprocessing.

```python
from run_pipeline import main
from gitskills_replication.graph import find_url_chains
from gitskills_replication.usage import classify_text

if __name__ == "__main__":
    files = {"SKILL.md": "guide.md", "guide.md": "Read the guide at https://example.org/a"}
    print(find_url_chains(files, legacy=True))
    print(classify_text(files["guide.md"], "guide.md"))
    raise SystemExit(main(["demo", "--out", "results/runs/python-demo"]))
```

## Layout

| Directory | Role |
|---|---|
| config/ | Default settings for the historical population |
| gitskills_replication/ | Local data adapters, graph, classifier, aggregation, reporting, checks and extensions |
| templates/ | Single working-report narrative with calculated placeholders |
| reference/ | Frozen historical report and aggregates, SHA-256 manifests and portable intermediates |
| tests/ | Offline unittest suite and synthetic fixture |
| docs/ | Method, schemas and result lineage |
| results/ | Compact evidence for the checked runs and space for new runs under runs/ |

The reference report describes a filtered corpus. External labels, host identities, URL spellings and textual roles answer different questions; see [results/STATUS.md](results/STATUS.md) for the known version effects (current-parser variant).
