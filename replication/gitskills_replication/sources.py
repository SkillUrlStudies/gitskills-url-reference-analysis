"""Reading reachable files, their addresses and the stored trust verdicts."""

from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import groupby
from operator import itemgetter
from pathlib import Path

import duckdb

from .passages import UrlOccurrence, url_occurrences


@dataclass(frozen=True, slots=True)
class IndexedURL:
    url: str
    depth: int
    ring: int | None
    host_class: str | None
    flag_source: str | None
    threat_category: str | None


@dataclass
class SourceVersion:
    content: str
    targets: list[UrlOccurrence]
    # The url_chains key for each target, in the same order as in the text.
    index_keys: list[str | None]
    exact: bool


@dataclass
class SourceFile:
    repo: str
    artifact: str
    source_file: str
    urls: dict[str, IndexedURL]
    contents: list[str]

    def _index_key(self, content: str, target: UrlOccurrence) -> str | None:
        if target.url in self.urls:
            return target.url
        # The index also holds "URL](URL)" entries with an identical label and target.
        # We join them only at the position of such a link in the original. The verdict
        # for the exact URL does not carry over from the faulty key to the cleaned target.
        if target.raw_start == target.start or content[target.raw_start:target.start] != target.url + "](":
            return None
        if content[target.end:target.end + 1] != ")":
            return None
        spelling = content[target.raw_start:target.end]
        for key in (spelling + ")", spelling):
            info = self.urls.get(key)
            if info is None:
                continue
            scopes = {flag.partition(":")[2] for flag in (info.flag_source or "").split(";") if flag}
            if scopes - {"host", "etld1"} or (info.ring == 5 and not scopes):
                continue
            return key
        return None

    def versions(self) -> Iterator[SourceVersion]:
        """The index has no version ID. Prefer contents with exactly this set of URLs.

        When no version reproduces the index, we keep the actual matches
        from the individual versions. Identical copies were already merged on read.
        """
        candidates = []
        for content in self.contents:
            targets = list(url_occurrences(content))
            keys = [self._index_key(content, target) for target in targets]
            candidates.append(SourceVersion(content, targets, keys, set(keys) == self.urls.keys()))
        has_exact = any(version.exact for version in candidates)
        for version in candidates:
            if version.exact or not has_exact:
                yield version


def _ring_labels(db: duckdb.DuckDBPyConnection, rings_path: Path | None) -> None:
    """Each verdict concerns a (repo, URL) pair. Older exports carry only the level."""
    optional = ("host_class", "flag_source", "threat_category")
    if rings_path is None:
        db.execute("""
            CREATE TEMP VIEW ring_labels AS
            SELECT NULL::VARCHAR AS repo, NULL::VARCHAR AS url, NULL::INTEGER AS level,
                   NULL::VARCHAR AS host_class, NULL::VARCHAR AS flag_source,
                   NULL::VARCHAR AS threat_category WHERE false
        """)
        return
    labels = db.read_parquet(str(rings_path))
    columns = ["repo", "url", "level"]
    for name in optional:
        columns.append(name if name in labels.columns else f"NULL::VARCHAR AS {name}")
    labels.project(", ".join(columns)).create_view("ring_labels")


# The key order is fixed, also across runs with a different number of workers.
_FILES_PER_BATCH = 16_384


def _select_files(db, rings):
    ring_join = ""
    parameters = []
    if rings is not None:
        ring_join = """
            SEMI JOIN (SELECT repo, url FROM ring_labels WHERE level IN (SELECT unnest(?))) r
            USING (repo, url)
        """
        parameters.append(list(rings))
    db.execute(f"""
        CREATE TABLE selected_files AS
        WITH keys AS (
            SELECT DISTINCT c.repo, c.artifact, c.source_file FROM url_chains c
            {ring_join}
            WHERE c.url IS NOT NULL AND trim(c.url) <> ''
        )
        SELECT *, (row_number() OVER (ORDER BY repo, artifact, source_file) - 1) // ? AS batch
        FROM keys
    """, [*parameters, _FILES_PER_BATCH])


def _stage_batches(db, scratch):
    """Scan each source into separate partitions. Do not sort the whole corpus's contents.

    Joining the text with every URL would duplicate a multi-kilobyte document.
    A partition holds separate index rows and content-version rows sharing the file key.
    """
    queries = {
        "index": """
            SELECT f.*, c.url, c.depth, r.level AS ring, r.host_class,
                   r.flag_source, r.threat_category, NULL::VARCHAR AS content
            FROM url_chains c JOIN selected_files f USING (repo, artifact, source_file)
            LEFT JOIN ring_labels r USING (repo, url)
            WHERE c.url IS NOT NULL AND trim(c.url) <> ''
        """,
        "main_files": """
            SELECT f.*, a.content FROM valid_artifacts a
            JOIN selected_files f ON f.repo = a.repo_full_name AND f.artifact = a.path
                AND f.source_file = 'SKILL.md'
        """,
        "related_files": """
            SELECT f.*, d.content FROM valid_siblings d
            JOIN selected_files f ON f.repo = d.repo_full_name AND f.artifact = d.artifact_path
                AND f.source_file = d.entry_name
            WHERE d.entry_name <> 'SKILL.md'
        """,
    }
    for name, query in queries.items():
        db.execute(f"COPY ({query}) TO ? (FORMAT PARQUET, PARTITION_BY (batch), ROW_GROUP_SIZE 2048)",
                   [str(scratch / name)])


def _rows(cursor):
    while batch := cursor.fetchmany(64):
        yield from batch


def _assemble_file(key, rows):
    urls = {}
    contents = set()
    for row in rows:
        url, depth, ring, host_class, flag_source, threat_category, content = row[3:]
        if url is None:
            if content:
                contents.add(content)
            continue
        info = IndexedURL(url, depth, ring, host_class, flag_source, threat_category)
        previous = urls.get(url)
        if previous:
            if replace(previous, depth=depth) != info:
                raise ValueError(f"Conflicting ring classifications for {key[0]!r}, URL {url!r}")
            if previous.depth <= depth:
                continue
        urls[url] = info
    return SourceFile(*key, urls, sorted(contents))


def batch_files(db, scratch, batch):
    """Provide one ordered batch of file versions to a worker."""
    shards = []
    for name in ("index", "main_files", "related_files"):
        shards.extend(str(path) for path in (scratch / name / batch.name).glob("*.parquet"))
    cursor = db.execute("""
        SELECT repo, artifact, source_file, url, depth, ring, host_class, flag_source,
               threat_category, content
        FROM read_parquet(?, union_by_name=true)
        ORDER BY repo, artifact, source_file
    """, [shards])
    for key, rows in groupby(_rows(cursor), key=itemgetter(0, 1, 2)):
        yield _assemble_file(key, rows)
