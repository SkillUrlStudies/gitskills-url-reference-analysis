"""Independent historical regression oracle and cross-stage accounting checks."""
from pathlib import Path
import math
import re
from .common import read, save, identity, REFERENCE, now, code_id
from .usage import CATEGORIES
from .report import facts, tables


def parse_tables(markdown):
    chunks = re.findall(r"^\|[^\n]*\n(?:\|[^\n]*(?:\n|$))+",markdown,re.M)
    result = {}
    for i,chunk in enumerate(chunks,1):
        lines = chunk.splitlines()
        result[f"T{i}"] = [[s.strip().replace("**","").replace("`","") for s in line.strip().strip("|").split("|")]
                            for line in [lines[0],*lines[2:]]]
    return result


def compare(expected, actual, path, issues):
    if type(expected) != type(actual):
        issues.append({"path":path,"expected_type":type(expected).__name__,"actual_type":type(actual).__name__})
    elif isinstance(expected,dict):
        for key in sorted(expected.keys() | actual.keys()):
            if key not in actual or key not in expected:
                issues.append({"path":path+"."+key,"error":"missing" if key not in actual else "extra"})
            else:
                compare(expected[key],actual[key],path+"."+key,issues)
    elif isinstance(expected,list):
        if len(expected)!=len(actual):
            issues.append({"path":path,"expected_length":len(expected),"actual_length":len(actual)})
        for i,(a,b) in enumerate(zip(expected,actual)):
            compare(a,b,f"{path}[{i}]",issues)
    elif expected!=actual and not (isinstance(expected,float) and math.isclose(expected,actual,rel_tol=0,abs_tol=1e-12)):
        issues.append({"path":path,"expected":expected,"actual":actual})


def baseline(cfg):
    return (cfg["mode"]!="demo" and not cfg["categories"] and not cfg["repositories"]
        and not cfg.get("sample_repos") and not cfg["min_depth"] and cfg.get("max_depth") is None
        and cfg["levels"]==[3,4,5] and cfg["parser"]=="historical")


def checks(index,ctx,labels,issues):
    def check(value, name):
        if not value:
            issues.append({"path":name,"error":"inconsistent"})
    s = index["sources"]
    total, direct, indirect = index["scopes"]
    summary = ctx["summary"]
    rows = index["by_depth"]
    expected = {"files":s["valid_artifacts"]["rows"]+s["valid_siblings"]["distinct_files"],
                "repositories":s["valid_artifacts"]["repositories"],"urls":total["urls"],
                "file_urls":total["file_urls"]}
    compare(expected,index["depth_denominators"],"bases",issues)
    for k in ("files","file_urls"):
        check(sum(r[k] for r in rows)==total[k]==direct[k]+indirect[k],k)
    for row in [*rows,index["depth_totals"]]:
        for key, base in expected.items():
            ratio = row[key]*100/base if base else None
            compare(ratio,row[key+"_pct"],f"depth.{row.get('depth','total')}.{key}_pct",issues)
    check(sum(summary["by_depth"].values())==summary["occurrences"]==sum(summary["by_ring"].values()),"occurrenceTotals")
    check(set(summary["by_category"])==set(CATEGORIES),"roleSchema")
    check(set(ctx["categories_by_ring"])==set(map(str,summary["rings"])),"levelSchema")
    for ring,counts in ctx["categories_by_ring"].items():
        check(set(counts)<=set(CATEGORIES) and sum(counts.values())==summary["by_ring"].get(ring,0),"level."+ring)
    for role, counts in summary["by_category"].items():
        check(sum(c.get(role,0) for c in ctx["categories_by_ring"].values())==counts["occurrences"],"role."+role)
    check(summary["indexed_file_urls"]==labels["selected_pairs"],"selectedPairs")
    check(summary["missing_file_urls"]==sum(ctx["unmatched_reasons"].values()),"missingPairs")
    check(summary["analyzed_files"]+ctx["unmatched_only_files"]==summary["eligible_files"],"selectedFiles")
    check(labels["left_join_pairs"]==labels["indexed_pairs"]==total["file_urls"],"joinMultiplicity")
    check(labels["missing_pairs"]==index["depth_totals"]["unclassified_file_urls"],"missingLabels")


def validate(source,out,cfg):
    import time
    started = time.monotonic()
    start_utc = now()
    issues = []
    historical = baseline(cfg)
    extended = cfg["levels"]==list(range(6)) and baseline({**cfg,"levels":[3,4,5]})
    counts, records = {}, {}
    try:
        index,ctx,labels = (read(source/f) for f in ("index.json","context.json","labels.json"))
        actual = read(out/"tables.json")
        markdown = (out/"report.md").read_text(encoding="utf-8")
        checks(index,ctx,labels,issues)
        compare(index["sources"],read(source/"dataset.json"),"dataset",issues)
        compare(cfg["levels"],ctx["summary"]["rings"],"population.levels",issues)
        if (source/"intermediates.json").is_file():
            from .ledger import population
            manifest = read(source/"intermediates.json")
            compare(population(cfg),manifest["population"],"population",issues)
            for name, saved_id in manifest["files"].items():
                if Path(name).name != name:
                    raise ValueError("Invalid manifest filename")
                compare(saved_id,identity(source/name),"intermediate."+name,issues)
        compare(labels["index_repo_urls"],labels["label_keys"]-labels["unused_label_keys"]+labels["missing_label_keys"],"labelKeys",issues)
        for key in ("invalid_labels","conflicting_keys","duplicate_keys","invalid_chains","duplicate_pairs","multiple_file_depths"):
            compare(0,labels[key],"labels."+key,issues)
        compare(actual,parse_tables(markdown),"markdown",issues)
        compare(facts(index,ctx,labels),read(out/"facts.json"),"facts",issues)
        if historical:
            provenance = read(REFERENCE/"provenance.json")["files"]
            for filename, original in [("original_report.md","author_a/report.md"),("expected_results.json","author_a/aggregates.json")]:
                compare(provenance[original],identity(REFERENCE/filename),filename,issues)
            reference = read(REFERENCE/"expected_results.json")
            old = (REFERENCE/"original_report.md").read_text(encoding="utf-8")
            oracle = parse_tables(old)
            compare(oracle,actual,"historicalTables",issues)
            counts = {name:sum(len(row) for row in table) for name,table in oracle.items()}
            expected_idx = reference["index"]
            expected_idx.pop("depth_ring_source")  # location is not a measured value
            compare(expected_idx,index,"index",issues)
            saved = reference["contexts"]
            summary = saved["runs"]["L3-L5"]
            for key in ("run","top_n","review_records"):
                summary.pop(key)
            compare(summary,ctx["summary"],"summary",issues)
            for k in ("categories_by_ring","l5_script_hosts","l5_index_url_spellings"):
                compare(saved[k],ctx[k],k,issues)
            compare(True,read(source/"inputs.json")["matches_snapshot"],"snapshot",issues)
            inventory = read(REFERENCE/"snapshot.json")
            compare({k:v for k,v in inventory.items() if k.split("/")[1] in ("artifacts","artifact_siblings")},
                    read(source/"inputs.json")["shards"],"sourceShards",issues)
            compare(provenance["malicious_url_analysys_v2/url_rings.parquet"],labels["source"],"labels",issues)
            if labels.get("index_comparison"):
                compare({"rebuilt_only":0,"archived_only":0},labels["index_comparison"],"indexRecords",issues)
            elif (source/"archive_index.json").exists():
                compare(provenance["db_dir/work.duckdb"],read(source/"archive_index.json"),"savedIndex",issues)
            if (source/"archived_contexts.json").exists():
                records = read(source/"archived_contexts.json")
            elif (source/"contexts.jsonl").exists():
                records = {name:identity(source/name) for name in ("contexts.jsonl","unmatched.jsonl")}
            for name,record in records.items():
                key = "intents_analysys/url_rings_intents/results/rings_3_4_5/run-hee5qqla/"+name
                compare(provenance[key],record,"records."+name,issues)
            for k in ("only","only_pct","near_pct","missed","selected","matched","missed_pct","script","follow","authority","directory_rows"):
                value = read(out/"facts.json")[k]
                if value not in old or value not in markdown:
                    issues.append({"path":"historicalProse."+k,"error":"missing or changed"})
        else:
            counts = {name:sum(len(row) for row in table) for name,table in actual.items()}
            if extended:
                # Check the unchanged part against the frozen L3–L5 experiment.
                old = read(REFERENCE/"expected_results.json")
                prior = old["index"]
                prior.pop("depth_ring_source")
                projection = {**index}
                def original_columns(row):
                    return {k:v for k,v in row.items() if k not in ("l0_urls","l1_urls","l2_urls")}
                projection["by_depth"] = list(map(original_columns,index["by_depth"]))
                projection["depth_totals"] = original_columns(index["depth_totals"])
                compare(prior,projection,"historicalIndex",issues)
                for level in ("3","4","5"):
                    compare(old["contexts"]["categories_by_ring"][level],ctx["categories_by_ring"][level],
                            "historicalRoles.L"+level,issues)
                compare(True,read(source/"inputs.json")["matches_snapshot"],"snapshot",issues)
                compare(read(REFERENCE/"provenance.json")["files"]["malicious_url_analysys_v2/url_rings.parquet"],
                        labels["source"],"labels",issues)
                compare(labels["indexed_pairs"],labels["selected_pairs"],"allPairs",issues)
                compare(tables(index,ctx),actual,"allLevelTables",issues)
                if labels.get("index_comparison"):
                    compare({"rebuilt_only":0,"archived_only":0},labels["index_comparison"],"indexRecords",issues)
            if len(actual)!=6:
                issues.append({"path":"tables","error":"expected six tables"})
    except (KeyError,ValueError,TypeError,IndexError,AttributeError,OSError) as exc:
        issues.append({"path":"schema","error":str(exc)})
    result = {"started_utc":start_utc,"finished_utc":now(),"elapsed_s":round(time.monotonic()-started,3),
              "validator_sha256":code_id()["validate.py"],"mode":cfg["mode"],
              "status":"mismatch" if issues else "verified",
              "comparison":"historical" if historical else "internal + historical index and L3-L5 roles" if extended else "internal only",
              "cells_by_table":counts,"cells_checked":sum(counts.values()),"record_files_checked":sorted(records),
              "issues":issues}
    save(out/"validation.json",result)
    print(f"{result['comparison']} validation: {result['status']}, {len(issues)} issues", flush=True)
    return result
