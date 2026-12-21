# GitSkills URL & Reference-Chain Analysis

Replication package for the study of external references in *agent skill* packages from the
HuggingFace dataset [`mvaccargiu/gitskills`](https://huggingface.co/datasets/mvaccargiu/gitskills)
(1.88 M `SKILL.md` files + 3.48 M helper files after filtering, 242 717 repositories). The study asks
three questions: where do the URLs in skill packages lead and how trustworthy are they, what does the
text tell the agent to do with them, and does a server answer an agent differently than a browser.

**Start with `entrypoint.ipynb`.** It lists every stage in the order it runs, with the exact call,
and says what each stage reads and writes.

> **Status as of 2026-12-19.** The repository contains code, raw inputs and compact aggregates of
> the original runs: `replication/results/` for stages 1 and 4 (Tables 1-4) and `reference/` for
> stages 2 and 6 (URLs, hosts and repositories per trust level; crawl outcomes, similarity and
> clustering). `data/derived/` and `results/` are empty and are filled by running the pipeline.
> The large outputs of the original runs (November-December 2026) are kept outside the repository
> (`../gitskills-url-reference-analysis_reference-outputs/`).

## Layout

```
.
├── README.md                 <- this file
├── entrypoint.ipynb          <- ordered walkthrough of the pipeline (start here)
├── LICENSE                   <- MIT
├── pyproject.toml            <- two packages: gitskills_urls (src/) and gitskills_replication (replication/)
├── requirements.txt
├── replication/              <- stages 1 and 4: corpus, URL index, role classification, Tables 1-4 (Author A)
│   ├── run_pipeline.py          CLI: full | report | demo | archive
│   ├── gitskills_replication/   22 modules, self-contained
│   ├── config/reproduction.toml paths relative to this directory
│   ├── reference/               frozen aggregates and SHA-256 manifests used for validation
│   ├── results/                 compact evidence of the validated runs (all_levels/, baseline/, ...)
│   ├── docs/                    METHODOLOGY, DATA_SCHEMA, RESULTS_MAP (table lineage)
│   ├── templates/               report narrative with placeholders
│   └── tests/                   offline unittest suite
├── notebooks/
│   ├── 02_trust_rings.ipynb              stage 2 (run twice: before and after stage 3)
│   └── 05c_level5_skill_review.ipynb     stage 5: level-5 sheet + GitHub live recheck
├── src/gitskills_urls/       <- glue: config.py (all paths), benchmarks.py, feeds/ (stage 3), evidence.py
├── crawler/                  <- stage 6: browser-vs-agent HTTP study, 4 steps (see crawler/README.md)
├── reference/                <- compact aggregates of stages 2 and 6 from the original runs (see reference/README.md)
├── tests/                    <- repository layout tests (no data needed)
├── data/
│   ├── raw/gitskills/           HF clone, commit ebab1745 (26 GB, 78 Parquet files; not tracked)
│   ├── raw/feeds/               PSL, Tranco, hagezi TIF, PhishTank/OpenPhish, ThreatView
│   └── derived/                 EMPTY; produced by stages 1-4 and 6
└── results/                  <- EMPTY; produced by stage 5 (manual-review sheets)
```

## Pipeline

| Stage | What it does | Code | Input | Output |
|---|---|---|---|---|
| 1 corpus + URL index | filters the dataset (dedup, SHA, content), walks local references from `SKILL.md` by BFS, extracts URLs with their depth | `replication/` (`prepare`, `index`) | `data/raw/gitskills` | `derived/replication/chains.parquet` (repo, artifact, source_file, url, depth, chain) |
| 2 trust rings | assigns every (url, repo) pair a level 0-5: local/placeholder, own repo, Tranco, platform with third-party content (PSL PRIVATE + UGC), unknown, flagged; **run twice**, the second pass after stage 3 | `notebooks/02_trust_rings.ipynb` | `chains.parquet`, `raw/feeds` | `derived/rings/rings.duckdb`, `url_rings.parquet` |
| 3 external verdicts | Google Safe Browsing v4 (URLs L1-5), filtering DNS resolvers Cloudflare 1.1.1.2 + Quad9 (hosts L2-5); the hagezi TIF list only annotates | `src/gitskills_urls/feeds/` | `url_rings.parquet`, network | tables `url_verdicts`, `host_dns` in `rings.duckdb` |
| 4 roles + tables | joins the rings to the index, classifies every textual URL occurrence into 13 roles, aggregates and renders Tables 1-4 of the write-up, validates against frozen reference | `replication/` (`labels` ... `validate`) | `chains.parquet`, `url_rings.parquet` | `derived/replication/{contexts.jsonl, tables.json, report.md}` |
| 5 level-5 review | one row per (skill, flagged URL) with links and an automatic hint, live recheck of `raw.githubusercontent.com` = second measurement in time | `notebooks/05c_level5_skill_review.ipynb` | `rings.duckdb`, `chains.parquet`, raw dataset | `results/level5_review/level5_skill_review.csv` |
| 6 browser vs agent | two GET profiles per L4/L5 URL, RapidFuzz similarity, LLM descriptions, embedding clustering | `crawler/` (4 steps) | `rings.duckdb`, network, local LLM | `derived/crawler/` (see `crawler/README.md`) |

Shared helper: `src/gitskills_urls/benchmarks.py` lists 70 research corpora of malicious skills
(MalSkillBench, PoisonedSkills, ...) so that stages 2 and 5 can separate "benchmark" from "wild".

Stage 2 runs twice on purpose: the first pass has only the local feeds; stage 3 then writes its
verdicts into `rings.duckdb`, and the second pass promotes Google Safe Browsing hits and hosts
blocked by both resolvers to level 5. Stages 3, 5 and 6 are network measurements with a date; a
rerun gives different numbers by design.

## Installation

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt     # = pip install -e .[notebooks,crawler,dev]
.venv/bin/pytest -q tests/                     # layout, imports, paths (no data needed)
(cd replication && ../.venv/bin/python -B -m unittest discover -s tests -v)   # Author A's offline suite
.venv/bin/python -m ipykernel install --user --name gitskills-urls --display-name gitskills-urls-venv
.venv/bin/jupyter lab --notebook-dir .         # open entrypoint.ipynb
```

Python >= 3.12. `replication/` can also be used on its own (`cd replication && python -B run_pipeline.py --help`).
Rendering its report to PDF additionally needs Pandoc and pdfLaTeX; everything else is pure Python.

## Inputs

- `data/raw/gitskills/`: git clone of `mvaccargiu/gitskills` at commit
  `ebab17454a7c236f8f26b183567f1a126f42e3f8` (2026-09-11, the current HF revision), licence CC BY 4.0.
  Only `data/artifacts/*.parquet` and `data/artifact_siblings/*.parquet` are consumed. Not tracked
  in git (26 GB); `replication/reference/snapshot.json` records the shard hashes.
- `data/raw/feeds/`: snapshots used by stage 2: `public_suffix_list.dat`, `tranco_top1m.csv.zip`
  (2026-11-11), `malicious_urls.txt` (PhishTank/OpenPhish) and `malicious_domains.txt` (ThreatView,
  2026-10-29), `hagezi_tif_20261201.txt` (annotation only). The PSL and Tranco files are pinned
  snapshots: the notebook never refreshes an existing file, because a fresher Tranco list moves
  thousands of hosts between levels 2 and 4 (see `reference/README.md`). Level 5 is defined exactly as in the
  write-up: an exact-URL hit in Google Safe Browsing or PhishTank/OpenPhish, or a host blocked by
  both filtering resolvers while the control resolvers answer.
- Google Safe Browsing key for stage 3: environment variable `GSB_API_KEY` or
  `~/.config/google-safe-search/.env`; never in code.

## Provenance

Three authors, three code bases, merged on 2026-12-17 into this repository:

- **`replication/`** is Author A's module, copied verbatim from the team workspace (`v2/author_a_report/`,
  state of 2026-12-16) except for `config/reproduction.toml` (paths now point at `../data/`), its
  README (paths, removed links to files that were never written) and English translations of
  comments, docstrings, report templates, table labels and role descriptions. The frozen
  reference report and aggregates were re-rendered from the same numbers in English on
  2026-12-21, so the cell-by-cell validation compares English tables. Its own
  `results/STATUS.md` records that all 347 cells of the six report tables were reproduced and
  the offline test suite passes.
- **`notebooks/`, `src/`** are Author B's trust-ring and feed work (`v2/malicious_url_analysys_v2/`,
  state of 2026-12-06), with hard-coded server paths replaced by `config.py`, imports rewritten,
  and all comments, markdown, column names and stored labels translated to English. The two
  notebooks were re-pointed on 2026-12-17 from the retired `work.duckdb` to `chains.parquet`.
- **`crawler/`** is Author C's browser-vs-agent study (`v2/url_scrapper_and_analysis/`, 2026-12-16),
  see its README.

Every copied `.py` carries a `# Provenance:` first line or a provenance docstring; every notebook
starts with a tagged `provenance` cell. Code that the write-up does not rely on was deliberately left
out: the first-generation reference-chain analysis (`analysis/reference_chains`, 2026-10), the earlier
threat-feed scripts (`malicious_url_analysys` v1), an abandoned injection-pattern scan
(`inject_patterns.ipynb`), two superseded level-5 review notebooks, a Cisco Skill Scanner helper,
and our own extraction/intent modules that `replication/` duplicates in validated form.

## Known limitations

- Stage 1 of the original analysis was a different code path (`url_helpers` + `work.duckdb`);
  `replication/` rebuilt it and verified the index equal row-for-row, so the retired path is not
  included. The `archive`/`audit` modes of `replication/` that compare against that historical
  index need artifacts from the authors' reference outputs (see `replication/README.md`).
- Stages 3, 5 and 6 need network access and are time-dependent. The reference outputs are dated
  measurements: Google Safe Browsing and DNS on 11 November, the GitHub live recheck on 17 November
  and 1 December, the crawl on 21-22 November 2026 (`reference/crawler_outcomes.json`).
- Stage 4 validation pins the SHA-256 of the original `url_rings.parquet`. A regenerated file has
  a different hash (English labels, no `cert_pl` annotation), so `validate` reports `labels.sha256`
  and renders the report as a variant even when every level is identical; compare `tables.json`
  with `replication/results/all_levels/tables.json` instead (see `reference/README.md`).
- The RapidFuzz step of the crawler (stage 6, step 2) depends on the standard-library `html.parser`,
  which changed in Python 3.13: Python 3.12 reproduces the 871 strongly different pairs exactly,
  Python 3.13.14 yields 857.
- The crawler's LLM step (stage 6, step 3) queried a local OpenAI-compatible endpoint served via
  KoboldCPP running `gguf/Qwen3.5-9B-GGUF` (`Qwen3.5-9B-Q4_K_M.gguf`; the endpoint URL was
  configured without logging the model identifier in the client code, and minor generation
  variance may occur across quantizations or inference backends).
- Ring rules live in notebook cells rather than a module.

## Licence

Code and documentation in this repository: MIT (see `LICENSE`). Dataset `mvaccargiu/gitskills`: CC BY 4.0.
The feed snapshots in `data/raw/feeds/` remain under their providers' terms.
Code authors: Author A (`replication/`), Author B (`notebooks/`, `src/`), Author C (`crawler/`).
