"""Repository layout test: imports, paths, no server traces, expected files.

Opens no database, reads no data, touches no network. It checks what a reviewer
wants to know without running the pipeline: both packages import, every configured
path resolves under the repository root, and no code cell or module still contains
hard-coded paths from the original research server or imports from the legacy
``v2`` tree.
"""

import importlib
import json
from pathlib import Path

import pytest

from gitskills_urls import config

ROOT = config.PACKAGE_ROOT
NOTEBOOKS = ROOT / "notebooks"

MODULES = [
    "gitskills_urls.config",
    "gitskills_urls.benchmarks",
    "gitskills_urls.feeds",
    "gitskills_urls.feeds.gsb_lookup",
    "gitskills_urls.feeds.dns_check",
    "gitskills_urls.evidence",
    "gitskills_replication",
    "gitskills_replication.common",
    "gitskills_replication.dataset",
    "gitskills_replication.graph",
    "gitskills_replication.url_extractor",
    "gitskills_replication.usage",
    "gitskills_replication.statistics",
    "gitskills_replication.report",
    "gitskills_replication.validate",
]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    importlib.import_module(name)


def test_replication_root_is_the_replication_directory():
    from gitskills_replication.common import ROOT as REPL_ROOT

    assert REPL_ROOT == ROOT / "replication"
    for sub in ("config/reproduction.toml", "run_pipeline.py", "reference/expected_results.json",
                "results/all_levels/tables.json", "templates/levels_3_5.md", "docs/RESULTS_MAP.md"):
        assert (REPL_ROOT / sub).is_file(), sub


def test_all_config_paths_live_under_repository_root():
    for attr in dir(config):
        value = getattr(config, attr)
        if attr.isupper() and isinstance(value, Path):
            assert value.is_relative_to(ROOT), f"{attr} = {value} escapes the repository"
    assert config.DUCKDB_TEMP_DIR.is_relative_to(ROOT)   # never the system temp directory


def test_stage_paths():
    assert config.CHAINS_PARQUET == ROOT / "data" / "derived" / "replication" / "chains.parquet"
    assert config.RINGS_DB_PATH == ROOT / "data" / "derived" / "rings" / "rings.duckdb"
    assert config.URL_RINGS_PARQUET.parent == config.RINGS_DIR
    assert config.FEEDS_RAW_DIR == ROOT / "data" / "raw" / "feeds"
    assert config.FEEDS_DIR == ROOT / "data" / "derived" / "feeds"
    assert config.REVIEW_DIR == ROOT / "results" / "level5_review"


def test_replication_config_points_at_repository_data():
    import tomllib

    cfg = tomllib.loads((ROOT / "replication" / "config" / "reproduction.toml").read_text(encoding="utf-8"))
    assert cfg["dataset"] == "../data/raw/gitskills"
    assert cfg["labels"] == "../data/derived/rings/url_rings.parquet"
    assert cfg["out"] == "../data/derived/replication"
    assert cfg["levels"] == [3, 4, 5]   # historical baseline; L0-L5 via --levels (entrypoint.ipynb)


def test_benchmarks_sieve():
    from gitskills_urls.benchmarks import BENCH_REPOS, is_benchmark

    assert "lxyeternal/MalSkillBench" in BENCH_REPOS
    assert is_benchmark("qyb156/PoisonedSkills")
    assert is_benchmark("someone/my-toxic-skill-corpus")  # via the regex
    assert not is_benchmark("dvcrn/openclaw-skills-marketplace")
    assert not is_benchmark(None)


def test_shared_url_parser_is_the_replication_one():
    # Notebook 02 classifies hosts with the same parser the index was built with.
    from gitskills_replication.url_extractor import get_domain

    assert get_domain("https://Sub.Example.COM:8080/p?q=1") == "sub.example.com"
    assert get_domain("http://999.1.2.3/") is None


# "work.duckdb" itself is allowed: replication/ names the historical index in its provenance keys.
FORBIDDEN = ("/home/", "/mnt/data/", "from v2.", "import v2", "from bench_repos",
             "sys.path.insert", "gitskills_urls.extraction", "gitskills_urls.intents", "config.DB_PATH", "WORK_DB")
CODE_FILES = (
    sorted((ROOT / "src").rglob("*.py"))
    + sorted((ROOT / "replication" / "gitskills_replication").glob("*.py"))
    + [ROOT / "replication" / "run_pipeline.py"]
    + sorted((ROOT / "crawler").rglob("*.py"))
    + sorted(NOTEBOOKS.glob("*.ipynb"))
)


def _code_of(path: Path) -> str:
    if path.suffix == ".ipynb":
        nb = json.loads(path.read_text(encoding="utf-8"))
        return "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", CODE_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_server_paths_or_legacy_imports(path):
    code = _code_of(path)
    for bad in FORBIDDEN:
        assert bad not in code, f"{path.name} contains {bad!r}"


def test_notebooks_present_and_carry_provenance():
    names = sorted(p.name for p in NOTEBOOKS.glob("*.ipynb"))
    assert names == ["02_trust_rings.ipynb", "05c_level5_skill_review.ipynb"]
    for p in NOTEBOOKS.glob("*.ipynb"):
        nb = json.loads(p.read_text(encoding="utf-8"))
        first = nb["cells"][0]
        assert first["cell_type"] == "markdown" and "provenance" in first["metadata"].get("tags", [])


def test_reference_aggregates_carry_the_write_up_numbers():
    rings = json.loads((ROOT / "reference" / "rings_levels.json").read_text(encoding="utf-8"))
    assert rings["pairs"] == 2933984 and rings["urls"] == 1193947 and rings["hosts"] == 158502
    assert rings["by_level"]["5"] == {"pairs": 731, "urls": 275, "hosts": 61, "repositories": 181}
    assert rings["by_level"]["4"]["urls"] + rings["by_level"]["5"]["urls"] == 173541
    crawl = json.loads((ROOT / "reference" / "crawler_outcomes.json").read_text(encoding="utf-8"))
    table = crawl["crawl"]["outcome_table"]
    assert crawl["crawl"]["candidate_urls"] == 173541 == sum(r["urls"] for r in table.values())
    assert table["skipped_before_request"]["urls"] == 3297
    assert crawl["comparison"]["compared_pairs"] == 74664
    assert crawl["comparison"]["similarity_at_or_below_threshold"] == 871
    assert crawl["clustering"]["clustered_pairs"] == 813
    assert crawl["clustering"]["cluster_sizes"] == [354, 233, 153, 73]


def test_crawler_stages_present():
    for sub in ("1_crawler/crawler/scanner.py", "1_crawler/docker-compose.yml", "1_crawler/README.md",
                "2_rapidfuzz/compare_responses_rapidfuzz.py", "3_model/classify_responses.py",
                "4_clustering/cluster_results.py", "README.md"):
        assert (ROOT / "crawler" / sub).is_file(), sub
