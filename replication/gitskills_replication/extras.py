"""Descriptive extensions and local, unannotated probability samples."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

from .aggregate import file_key, records
from .common import query, save, read
from .usage import CATEGORIES
from .metrics import attach_labels

FOCUS = ("FOLLOW_INSTRUCTIONS","AUTHORITY_TRANSFER","READ_INSTRUCTIONS","UNKNOWN","REFERENCE")


def percentage(n, total):
    return 100*n/total if total else None


def additional(db, cfg, source, out):
    attach_labels(db,cfg["labels"])
    levels = cfg["levels"]
    cumulative = query(db,"""WITH first_seen AS (
        SELECT url,min(depth) first_depth FROM url_chains GROUP BY url),
        levels AS (SELECT DISTINCT depth FROM url_chains),
        new AS (SELECT first_depth AS depth, count(*) new_urls FROM first_seen GROUP BY first_depth)
        SELECT depth, coalesce(new_urls,0) new_urls,
               sum(coalesce(new_urls,0)) OVER (ORDER BY depth) cumulative_urls,
               100.0*cumulative_urls/(SELECT count(*) FROM first_seen) AS cumulative_pct
        FROM levels LEFT JOIN new USING(depth) ORDER BY depth""")
    # Two notions of exclusivity. An address may have a direct occurrence outside L3–L5.
    only = query(db,"""WITH linked AS (
          SELECT repo,url,level,depth FROM url_chains JOIN labels USING(repo,url)
          WHERE level IN (SELECT unnest(?))),
        all_min AS (SELECT url,min(depth) overall_min FROM url_chains GROUP BY url),
        firsts AS (SELECT level,url,min(depth) AS d FROM linked GROUP BY GROUPING SETS ((level,url),(url)))
        SELECT level, count(*) urls,count(*) FILTER(WHERE d>0) indirect_only_in_group,
               count(*) FILTER(WHERE overall_min>0) indirect_only_in_index
        FROM firsts JOIN all_min USING(url) GROUP BY level ORDER BY level NULLS LAST""",[levels])
    roles = cfg["categories"] or list(CATEGORIES)
    by_depth, by_level = defaultdict(Counter),defaultdict(Counter)
    url_sets, repo_sets = defaultdict(set),defaultdict(set)
    repo_counts, host_counts = Counter(), Counter()
    seen = defaultdict(set)
    for doc in records(source/"contexts.jsonl"):
        for hit in doc["occurrences"]:
            cat = hit["category"]
            by_level[hit["ring"]][cat] += 1
            by_depth[hit["depth"]][cat] += 1
            repo_counts[doc["repo"]] += 1
            host_counts[hit["domain"]] += 1
            if cat in roles:
                url_sets[cat].add(hit["url"])
                repo_sets[cat].add(doc["repo"])
                seen[cat].add(file_key(doc))
    def matrix(rows,keys):
        return {k:{"occurrences":rows[k].total(),"roles":{cat:{"n":rows[k][cat],
              "pct":percentage(rows[k][cat],rows[k].total())} for cat in roles}} for k in keys}
    distinct = {cat:{"urls":len(url_sets[cat]),"files":len(seen[cat]),"repositories":len(repo_sets[cat])}
                for cat in roles}
    def concentration(counts):
        names = sorted(counts, key=lambda x:(-counts[x],x))
        return {"distinct":len(names),"total":counts.total(),
                "top_shares":[{"k":k,"n":sum(counts[x] for x in names[:k]),
                  "pct":percentage(sum(counts[x] for x in names[:k]),counts.total())}
                  for k in (1,5,10,100) if k<=len(names)]}
    s = read(out/"context.json")["summary"]
    if s["occurrences"] != repo_counts.total():
        raise ValueError("Occurrence population changed")
    result = {"unit":"text occurrences except distinct counts and index coverage",
              "levels":levels,"by_depth":matrix(by_depth,[r["depth"] for r in cumulative]),
              "by_level":matrix(by_level,levels),"role_reach":distinct,
              "repository_concentration":concentration(repo_counts),"host_concentration":concentration(host_counts),
              "cumulative":cumulative,"linked_only":only,
              "matched_pairs_pct":percentage(s["indexed_file_urls"]-s["missing_file_urls"],s["indexed_file_urls"]),
              "analyzed_files_pct":percentage(s["analyzed_files"],s["eligible_files"])}
    save(out/"extras.json",result)
    return {"occurrences":repo_counts.total(),"distinct_roles":len(roles)}


def sample(source, out, cfg):
    """Lowest seeded SHA-256 ranks per role, level and direct/indirect stratum."""
    k = cfg["sample_per_stratum"]
    selected, sizes = defaultdict(list), Counter()
    focus = cfg["categories"] or FOCUS
    for doc in records(source/"contexts.jsonl"):
        for hit in doc["occurrences"]:
            if hit["category"] not in focus:
                continue
            stratum = (hit["category"],hit["ring"],"linked" if hit["depth"] else "root")
            key = [cfg["seed"],*file_key(doc),doc["content_sha256"],hit["url_start"],hit["url_end"]]
            rank = sha256(json.dumps(key,ensure_ascii=False).encode()).hexdigest()
            sizes[stratum] += 1
            bucket = selected[stratum]
            if len(bucket)==k and rank>=bucket[-1]["sample_id"]:
                continue
            bucket.append({"sample_id":rank,"matched_text":hit["matched_text"],"url":hit["url"],
                           "line":hit["line"],"url_start":hit["url_start"],"url_end":hit["url_end"],
                           "content_sha256":doc["content_sha256"],"annotation":None,"notes":None})
            bucket.sort(key=lambda x:x["sample_id"])
            del bucket[k:]
    items = sorted((item for bucket in selected.values() for item in bucket),key=lambda x:x["sample_id"])
    path = out / "annotation.jsonl"
    with path.open("w",encoding="utf-8") as file:
        for record in items:
            file.write(json.dumps(record,ensure_ascii=False)+"\n")
    design = [{"role":s[0],"level":s[1],"location":s[2],"population":sizes[s],
               "selected":[r["sample_id"] for r in selected[s]]} for s in sorted(sizes)]
    save(out/"sample_design.json",{"seed":cfg["seed"],"cap":k,"roles":list(focus),"strata":design})
    return {"strata":len(design),"sample_size":len(items)}
