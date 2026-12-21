"""Audit provenance, name collisions, missing targets and run overlap without fetching URLs."""
from collections import Counter
from pathlib import Path
from .common import query, quote, save, identity, read, REFERENCE
from .aggregate import overlap, records, file_key
from .dataset import views
from .url_extractor import extract_urls, clean_url

SOURCE_QUERIES = {
    "primary_exclusions": """SELECT count(*) FILTER(WHERE content_sha_ok=0) sha_failed,
        count(*) FILTER(WHERE content_sha_ok IN (1,2) AND content IS NULL) null_content,
        count(*) FILTER(WHERE content_sha_ok IN (1,2) AND length(trim(content))<=5) too_short
        FROM raw_artifacts WHERE dedup_primary=1""",
    "raw": """SELECT count(*) n, count(*) FILTER(WHERE filename='SKILL.md') exact_case,
        count(*) FILTER(WHERE lower(filename)='skill.md') case_insensitive,
        count(*) FILTER(WHERE file_sha IS NULL) sha_null,
        count(*) FILTER(WHERE dedup_primary=1 AND filename='SKILL.md') primary_exact_case FROM raw_artifacts""",
    "dedup": """WITH g AS (SELECT file_sha,count(*) n,sum(dedup_primary) p,count(DISTINCT repo_full_name) r
        FROM raw_artifacts GROUP BY 1)
        SELECT count(*) groups_all,sum((n>1)::int) groups_repeated,sum((p=0)::int) no_primary,
        sum((p>1)::int) multiple_primary,sum((r>1)::int) multi_repo,sum(n-p) excluded_copies FROM g""",
    "saved_index": """SELECT count(*) n, count(*) FILTER(WHERE contains(url,'](')) markdown_delimiter,
        count(DISTINCT url) FILTER(WHERE contains(url,'](')) markdown_unique,
        count(*) FILTER(WHERE len(chain)<>depth+1 OR chain[1]!='SKILL.md' OR chain[-1]<>source_file
        OR list_unique(chain)<>len(chain)) invalid_chain, count(DISTINCT (repo,url)) repo_urls FROM url_chains""",
    "recheck": """SELECT count(*) n,count(DISTINCT (repo_full_name,path)) file_keys,
        count(DISTINCT file_sha) file_sha, count(DISTINCT sha256(content)) content_sha,
        count(*) FILTER(WHERE filename!='SKILL.md') noncanonical,
        count(*) FILTER(WHERE composition_truncated=1) truncated,
        count(*) FILTER(WHERE composition_fetched<>1 OR composition_fetched IS NULL) not_fetched,
        count(*) FILTER(WHERE content_sha_ok=2) sha_status_2 FROM valid_artifacts""",
    "raw_flags": """SELECT dedup_primary,content_fetched, content_sha_ok, count(*) AS n
        FROM raw_artifacts GROUP BY ALL ORDER BY ALL""",
    "sibling_sources": """SELECT count(DISTINCT (s.repo_full_name, s.artifact_path)) with_siblings,
        count(*) FILTER(WHERE a.dedup_primary=0) non_primary_rows FROM raw_artifact_siblings s
        JOIN raw_artifacts a ON s.repo_full_name=a.repo_full_name AND a.path=s.artifact_path""",
    "different_locations": """WITH g AS (
        SELECT a.file_sha, count(DISTINCT (a.repo_full_name, a.path)) AS copies,
               count(DISTINCT s.entry_sha) AS hashes
        FROM raw_artifacts a JOIN raw_artifact_siblings s
          ON a.repo_full_name=s.repo_full_name AND a.path=s.artifact_path
        WHERE s.entry_type='file' AND s.entry_sha IS NOT NULL
        GROUP BY a.file_sha,s.entry_name HAVING copies>1 AND hashes>1)
        SELECT count(*) AS different_sibling_keys,count(DISTINCT file_sha) AS affected_hashes FROM g""",
}


def source_audit(db, cfg, out):
    views(db, cfg)
    result = {k:query(db,q) for k,q in SOURCE_QUERIES.items()}
    path = Path(cfg["historical_index"]).parent.parent / "url_helpers/url_chains.jsonl"
    if path.is_file():
        result["json_db"] = query(db, """WITH src AS (SELECT repo,artifact,source_file,url,depth,chain
            FROM read_json_auto(?,format='newline_delimited')),
            a AS (SELECT * FROM src EXCEPT ALL SELECT * FROM url_chains),
            b AS (SELECT * FROM url_chains EXCEPT ALL SELECT * FROM src)
            SELECT (SELECT count(*) FROM a) json_only,(SELECT count(*) FROM b) db_only""",[str(path)])
    collision_rows = db.execute("""WITH col AS (SELECT repo_full_name repo,artifact_path artifact,
        content sibling FROM valid_siblings WHERE entry_name='SKILL.md'),
        m AS (SELECT repo_full_name repo,path artifact,content m FROM valid_artifacts),
        idx AS (SELECT repo,artifact,list(url) urls FROM url_chains WHERE depth=0 GROUP BY ALL)
        SELECT repo,artifact,m,sibling,urls FROM col JOIN m USING(repo,artifact) LEFT JOIN idx USING(repo,artifact)""").fetchall()
    collision = Counter()
    collision_misses = set()
    for repo, artifact, root, sibling, urls in collision_rows:
        left, right = (set(extract_urls(x, legacy=True)) for x in (root, sibling))
        collision["total"] += 1
        collision["different_text"] += root!=sibling
        collision["different_urls"] += left!=right
        collision["index_equals_sibling"] += set(urls or [])==right
        collision["index_equals_root"] += set(urls or [])==left
        collision_misses.update((repo,artifact,"SKILL.md",url) for url in right-left)
    result["collisions"] = dict(collision)
    source = Path(cfg["archive"])
    un = list(records(source/"unmatched.jsonl"))
    reasons = Counter()
    for row in un:
        url = row["indexed_url"]
        if (*file_key(row),url) in collision_misses:
            reasons["sibling_root_only"] += 1
        elif "](" in url:
            reasons["joined_markdown"] += 1
            if url.split("](",1)[0] == clean_url(url):
                reasons["same_label_and_target"] += 1
        else:
            reasons["unexplained"] += 1
    result["unmatched"] = {"classes":reasons,"total":len(un),"by_level":Counter(r["ring"] for r in un),
                           "by_reason":Counter(r["reason"] for r in un),
                           "files":len({file_key(r) for r in un})}
    result["runs"] = overlap(source,Path(cfg["control"]))
    result["artifact_checks"] = {}
    manifest = read(REFERENCE/"provenance.json")["files"]
    for directory in (source,Path(cfg["control"])):
        for name in ("summary.json","contexts.jsonl","unmatched.jsonl","review.jsonl"):
            suffix = directory.name + "/" + name
            result["artifact_checks"][suffix] = identity(directory/name)==next(v for k,v in manifest.items() if k.endswith(suffix))
    save(out/"audit.json",result)
    if not all(result["artifact_checks"].values()):
        raise ValueError("Run fingerprints differ from the historical reference. See audit.json")
    return {"runs_common":result["runs"]["common"],"unmatched":reasons,"root_collisions":collision}
