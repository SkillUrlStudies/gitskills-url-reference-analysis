"""Report units follow author_a/aggregate.py. Extra diagnostics are kept outside the tables."""
from .common import query, quote, identity, read, REFERENCE
from .url_extractor import get_domain


def attach_labels(db, path):
    columns = dict((r[0],r[1]) for r in db.execute("DESCRIBE SELECT * FROM read_parquet(?)",[str(path)]).fetchall())
    if (columns.get("repo") != "VARCHAR" or columns.get("url") != "VARCHAR" or
            columns.get("level") not in {"BIGINT","INTEGER","TINYINT","SMALLINT","UTINYINT"}):
        raise ValueError("Labels require repo VARCHAR, url VARCHAR, level integer")
    for key in ("host_class","flag_source","threat_category"):
        if key in columns and columns[key] != "VARCHAR":
            raise ValueError(f"{key} must be VARCHAR")
    db.execute(f"CREATE VIEW labels AS SELECT repo,url,level FROM read_parquet({quote(path)})")
    return columns


def coverage(db, path):
    columns = attach_labels(db, path)
    result = {"source":identity(path), "schema":columns}
    result["reference_equal"] = result["source"] == read(REFERENCE/"provenance.json")["files"]["malicious_url_analysys_v2/url_rings.parquet"]
    result.update(query(db,"""WITH keys AS (
            SELECT repo,url,count(*) n,count(distinct level) levels,
                count(*) FILTER (WHERE repo IS NULL OR trim(repo)='' OR url IS NULL OR trim(url)=''
                OR level IS NULL OR level NOT BETWEEN 0 AND 5) bad
            FROM labels GROUP BY repo,url)
        SELECT coalesce(sum(n),0) AS label_rows, count(*) AS label_keys,
               count(*) FILTER(WHERE n>1) AS duplicate_keys,
               count(*) FILTER(WHERE levels>1) AS conflicting_keys,
               coalesce(sum(bad),0) AS invalid_labels FROM keys""")[0])
    result.update(query(db,"""WITH keys AS (
            SELECT repo,url,count(*) n FROM url_chains GROUP BY repo,url),
            l AS (SELECT repo,url,count(*) m FROM labels GROUP BY repo,url)
        SELECT count(*) FILTER(WHERE n IS NOT NULL) AS index_repo_urls,
               count(*) FILTER(WHERE n IS NULL) AS unused_label_keys,
               count(*) FILTER(WHERE m IS NULL) AS missing_label_keys,
               coalesce(sum(n) FILTER(WHERE m IS NULL),0) AS missing_pairs,
               coalesce(sum(n),0) AS indexed_pairs,coalesce(sum(n*coalesce(m,1)),0) AS left_join_pairs
        FROM keys FULL OUTER JOIN l USING(repo,url)""")[0])
    result.update(query(db,"""WITH levels AS (
          SELECT url, count(DISTINCT level) AS n,
            count(DISTINCT level) FILTER(WHERE level IN (3,4,5)) AS n345
          FROM labels SEMI JOIN url_chains USING(repo,url) GROUP BY url)
        SELECT count(*) FILTER(WHERE n>1) multi_level_urls,
               count(*) FILTER(WHERE n345>1) multi_level_urls_345 FROM levels""")[0])
    result.update(query(db,"""SELECT count(*) - count(DISTINCT (repo,artifact,source_file,url)) AS duplicate_pairs,
           count(*) FILTER(WHERE depth IS NULL OR depth<0 OR repo IS NULL OR artifact IS NULL
              OR source_file IS NULL OR url IS NULL OR trim(url)='' OR chain IS NULL
              OR len(chain)<>depth+1 OR chain[1]!='SKILL.md' OR chain[-1]<>source_file
              OR list_unique(chain)<>len(chain)) AS invalid_chains
           FROM url_chains""")[0])
    result["multiple_file_depths"] = db.execute("""SELECT count(*) FROM (
        SELECT repo,artifact,source_file FROM url_chains GROUP BY ALL HAVING count(DISTINCT depth)>1)""").fetchone()[0]
    return result


def ensure_joinable(result):
    if any(result[key] for key in ("duplicate_keys","conflicting_keys","invalid_labels",
                                   "duplicate_pairs","invalid_chains","multiple_file_depths")):
        raise ValueError("Ambiguous label or index keys. See labels.json")
    if result["indexed_pairs"] != result["left_join_pairs"]:
        raise ValueError("Label join multiplied the population")


def index_counts(db, sources, levels):
    db.create_function("host_v2", get_domain, ["VARCHAR"], "VARCHAR", null_handling="special")
    db.execute("""CREATE TEMP TABLE hosts AS SELECT url,host_v2(url) AS host
                  FROM (SELECT DISTINCT url FROM url_chains)""")
    db.execute("""CREATE VIEW links AS SELECT c.*,h.host,c.depth>0 AS indirect
                  FROM url_chains c LEFT JOIN hosts h USING(url)""")
    scopes = query(db, """SELECT CASE WHEN grouping(indirect)=1 THEN 'all'
                  WHEN indirect THEN 'indirect' ELSE 'direct' END AS scope,
             count(*) AS rows,count(DISTINCT (repo,artifact,source_file,url)) AS file_urls,
             count(DISTINCT url) AS urls,count(DISTINCT host) AS hosts,
             count(DISTINCT (repo,artifact,source_file)) AS files,
             count(DISTINCT (repo,artifact,url)) AS artifact_urls,
             count(DISTINCT (repo,artifact)) AS artifacts,count(DISTINCT repo) AS repositories
        FROM links GROUP BY GROUPING SETS ((indirect), ()) ORDER BY indirect NULLS FIRST""")
    total = scopes[0]
    by_name = {s["scope"]:s for s in scopes}
    for scope in ("direct","indirect"):
        by_name.setdefault(scope, {**dict.fromkeys(total,0),"scope":scope})
    direct, indirect = by_name["direct"], by_name["indirect"]
    overlap = {k: {"direct_only":total[k]-indirect[k], "indirect_only":total[k]-direct[k],
                   "both":direct[k]+indirect[k]-total[k]}
               for k in ("urls","hosts","artifacts","repositories","artifact_urls")}
    level_fields = ", ".join(f"count(DISTINCT url) FILTER(WHERE level={level}) AS l{level}_urls" for level in levels)
    depths = query(db, f"""SELECT depth, count(DISTINCT (repo,artifact,source_file,url)) AS file_urls,
                 count(DISTINCT url) AS urls,count(DISTINCT (repo,artifact,source_file)) AS files,
                 count(DISTINCT repo) AS repositories, {level_fields},
                 count(*) FILTER(WHERE level IS NULL) AS unclassified_file_urls
          FROM url_chains LEFT JOIN labels USING(repo,url)
          GROUP BY GROUPING SETS ((depth), ()) ORDER BY depth NULLS LAST""")
    overall = depths.pop()
    overall.pop("depth")
    denominators = {"file_urls":total["file_urls"],"urls":total["urls"],
                    "files":sources["valid_artifacts"]["rows"]+sources["valid_siblings"]["distinct_files"],
                    "repositories":sources["valid_artifacts"]["repositories"]}
    minimum = dict(db.execute("""SELECT depth,count(*) FROM (
         SELECT repo,artifact,url,min(depth) AS depth FROM url_chains
         WHERE url IS NOT NULL AND trim(url)<>'' GROUP BY repo,artifact,url)
         GROUP BY depth ORDER BY depth""").fetchall())
    for row in [*depths,overall]:
        for key, base in denominators.items():
            row[key+"_pct"] = 100*row[key]/base if base else None
        if "depth" in row:
            row["artifact_urls_at_min_depth"] = minimum.get(row["depth"],0)
    top = query(db,"""SELECT host,count(DISTINCT (repo,artifact,source_file)) AS files FROM links
                  WHERE host IS NOT NULL GROUP BY host ORDER BY files DESC,host LIMIT 5""")
    return {"sources":sources,"scopes":[total,direct,indirect],"overlap":overlap,"by_depth":depths,
            "depth_totals":overall,"depth_denominators":denominators,"top_hosts":top}
