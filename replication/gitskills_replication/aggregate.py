"""Recount JSONL records without trusting the archived summary."""
from collections import Counter, defaultdict
from itertools import groupby
import json

from .statistics import Counts
from .usage import CATEGORIES
from .common import read, save

KEY = ("repo", "artifact", "source_file")


def file_key(doc):
    return tuple(doc[k] for k in KEY)


def records(path):
    with path.open("rb") as stream:
        for line in stream:
            yield json.loads(line)


def summarize(directory, levels, out):
    counts = Counts()
    missing, missing_content = defaultdict(set), set()
    reasons = Counter()
    for row in records(directory / "unmatched.jsonl"):
        key = file_key(row)
        if row["ring"] not in levels or row["indexed_url"] in missing[key]:
            raise ValueError("Unexpected or duplicate unmatched pair")
        missing[key].add(row["indexed_url"])
        reasons[row["reason"]] += 1
        if row["reason"] == "missing_content":
            missing_content.add(key)
    counts.missing_content_files = len(missing_content)
    roles = {str(r): Counter() for r in levels}
    l5_index_urls, l5_scripts = set(), Counter()
    seen_files = set()
    overrides = []
    aliases = Counter()
    for key, docs in groupby(records(directory / "contexts.jsonl"), key=file_key):
        if key in seen_files:
            raise ValueError("Non-contiguous duplicate file in context input")
        seen_files.add(key)
        used, domains, categories, versions = set(), set(), set(), set()
        for doc in docs:
            digest = doc["content_sha256"]
            if digest in versions or not doc["occurrences"]:
                raise ValueError("Repeated or empty version")
            versions.add(digest)
            counts.versions += 1
            counts.partial_versions += not doc["index_exact"]
            last = -1
            for hit in doc["occurrences"]:
                role, ring = hit["category"], hit["ring"]
                if role not in CATEGORIES or ring not in levels:
                    raise ValueError("Unknown category or level outside selection")
                if hit["url_start"] <= last or hit["matched_text"][hit["url_start"]-hit["start"]:hit["url_end"]-hit["start"]] != hit["url"]:
                    raise ValueError("Invalid text coordinates")
                last = hit["url_start"]
                url = hit.get("indexed_url",hit["url"])
                used.add(url)
                domains.add(hit["domain"])
                categories.add(role)
                roles[str(ring)][role] += 1
                counts.add_occurrence(key[0], hit)
                if "indexed_url" in hit:
                    aliases[str(ring)] += 1
                if ring == 5:
                    l5_index_urls.add(url)
                    if role == "SCRIPT_INCLUDE":
                        l5_scripts[hit["domain"]] += 1
                if role == "PROMPT_OVERRIDE":
                    overrides.append({"content_sha256":digest,"line":hit["line"],"rule":hit["rule"]})
        missed = missing.pop(key,set())
        if missed & used:
            raise ValueError("A pair was both matched and unmatched")
        counts.finish_file(key[0],len(used)+len(missed),len(used),domains,categories)
    for key, missed in missing.items():
        counts.finish_file(key[0],len(missed),0,set(),set())
    summary = counts.summary(tuple(levels),3)
    summary.pop("direct_delegation_in_prose")
    for field in ("domains","repositories"):
        summary["top_3_"+field] = summary.pop(field)
    # The archived run ranked every item. The compact result only stores its top three.
    summary.pop("top_n")
    result = {"summary":summary,"categories_by_ring":roles,
              "l5_index_url_spellings":len(l5_index_urls),"l5_script_hosts":l5_scripts,
              "unmatched_reasons":reasons,"aliases_by_ring":aliases,"override_cases":overrides,
              "unmatched_only_files":len(missing)}
    save(out / "context.json",result)
    return {"files":counts.analyzed_files,"occurrences":counts.roles.total(),"unmatched":counts.missing_file_urls}


def overlap(main, control):
    """Match L5 by file, content and exact URL position. Audit metadata separately."""
    def hits(directory):
        result = {}
        for doc in records(directory / "contexts.jsonl"):
            for hit in doc["occurrences"]:
                if hit["ring"] != 5:
                    continue
                key = (*file_key(doc),doc["content_sha256"],hit["url_start"],hit["url_end"],hit["url"])
                if key in result:
                    raise ValueError("Repeated L5 position")
                result[key] = hit
        return result
    a, b = hits(main), hits(control)
    common = a.keys() & b.keys()
    fields = Counter(k for j in common for k in a[j].keys()|b[j].keys() if a[j].get(k)!=b[j].get(k))
    diff = Counter((str(b[j].get("flag_source")),str(a[j].get("flag_source"))) for j in common
                   if a[j].get("flag_source")!=b[j].get("flag_source"))
    result = {"combined":len(a),"standalone":len(b),"common":len(common),
              "combined_only":len(a)-len(common),"standalone_only":len(b)-len(common),
              "changed_fields":fields,"flag_changes":[{"standalone":k[0],"combined":k[1],"n":n} for k,n in sorted(diff.items())]}
    for name, directory in (("primary",main),("control",control)):
        summary = read(directory / "summary.json")
        result[name] = {k:summary[k] for k in ("method","rings","scope","top_n","occurrences")}
    return result
