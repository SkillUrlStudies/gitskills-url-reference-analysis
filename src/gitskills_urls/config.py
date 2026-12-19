"""Locations of data and results, independent of the working directory.

Every path is relative to the repository root (``data/raw``, ``data/derived``,
``results``); each can be overridden with an environment variable. The layout
mirrors the pipeline stages described in the README and ``entrypoint.ipynb``.
"""

import os
from pathlib import Path


def _env_path(name: str, default: Path) -> Path:
    """Path from environment variable ``name``, or the default."""
    value = os.environ.get(name)
    return Path(value).expanduser().resolve() if value else default


# src/gitskills_urls/config.py -> parents[2] is the repository root.
PACKAGE_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PACKAGE_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DERIVED_DIR = _env_path("GITSKILLS_DERIVED_DIR", DATA_DIR / "derived")
RESULTS_DIR = PACKAGE_ROOT / "results"

# ---- input data (data/raw) ------------------------------------------------
# Clone of the HF dataset mvaccargiu/gitskills, commit ebab1745 (Parquet under data/).
DATASET_DIR = _env_path("GITSKILLS_DATASET_DIR", RAW_DIR / "gitskills")
# Externally downloaded feeds: Public Suffix List, Tranco, hagezi TIF (annotation only),
# PhishTank/OpenPhish (malicious_urls.txt), ThreatView (malicious_domains.txt).
FEEDS_RAW_DIR = RAW_DIR / "feeds"

# ---- stage 1: corpus and URL index (replication/, Author A's pipeline) ----------
# `python -B replication/run_pipeline.py full ...` writes its run here
# (config/reproduction.toml: out = "../data/derived/replication").
REPLICATION_RUN_DIR = DERIVED_DIR / "replication"
CHAINS_PARQUET = REPLICATION_RUN_DIR / "chains.parquet"   # repo, artifact, source_file, url, depth, chain

# ---- stage 2: trust rings 0-5 (notebooks/02_trust_rings.ipynb) --------------
RINGS_DIR = DERIVED_DIR / "rings"
RINGS_DB_PATH = RINGS_DIR / "rings.duckdb"      # url_rings, host_rings, run_info, url_verdicts, host_dns
URL_RINGS_PARQUET = RINGS_DIR / "url_rings.parquet"   # = the `labels` input of replication/

# ---- stage 3: feeds (GSB and DNS results, logs, progress) -------------------
FEEDS_DIR = DERIVED_DIR / "feeds"

# ---- stage 5: level-5 review sheets (notebooks/05c_level5_skill_review.ipynb) --
REVIEW_DIR = RESULTS_DIR / "level5_review"

# ---- stage 6: browser-vs-agent crawler (crawler/) ---------------------------
CRAWLER_DIR = DERIVED_DIR / "crawler"

# DuckDB temporary files. Deliberately NOT under /tmp: on the research server
# /tmp sits on the full system disk, while data/ is on the disk with free space.
DUCKDB_TEMP_DIR = _env_path("GITSKILLS_DUCKDB_TEMP_DIR", DERIVED_DIR / ".duckdb_tmp")
