"""One source for Markdown, machine-readable tables and optional TeX/PDF."""
from pathlib import Path
import re
from .common import ROOT, read, save

# Stable original table order and display names.
ROLES = {
 "REFERENCE":"reference or source", "UNKNOWN":"no recognised role",
 "URL_VALUE":"address as a configuration value", "HTTP_REQUEST":"HTTP request target",
 "OPEN_RESOURCE":"open a resource", "EMBEDDED_RESOURCE":"image or other embedded resource",
 "DOWNLOAD":"download a resource", "SCRIPT_INCLUDE":"script included in a page",
 "FETCH_EXECUTE":"fetch and pipe content to a shell",
 "READ_INSTRUCTIONS":"read instructions", "FOLLOW_INSTRUCTIONS":"apply external instructions",
 "AUTHORITY_TRANSFER":"treat the source as binding", "PROMPT_OVERRIDE":"override earlier instructions",
}


def number(n):
    return f"{n:,}"


def pct(n,base, *, max_places=5):
    if not base:
        return "—"
    value = 100*n/base
    digits = 2 if not value or value >= .01 else 4 if value >= .0001 else 5
    return f"{value:.{min(digits,max_places)}f}"+"%"


def share(n,base,show_base=False):
    return number(n) + (" of "+number(base) if show_base else "") + " (" + pct(n,base) + ")"


def tables(index, context, categories=()):
    s = index["sources"]
    total, direct, indirect = index["scopes"]
    bases = index["depth_denominators"]
    t = context["summary"]
    levels = t["rings"]
    names = [f"L{level}" for level in levels]
    title = "L3–L5" if levels == [3,4,5] else "L0–L5" if levels == list(range(6)) else ", ".join(names)
    a, b = s["raw_artifacts"], s["valid_artifacts"]
    raw_s, valid_s = s["raw_artifact_siblings"], s["valid_siblings"]
    m = t["occurrences"]
    main = t["by_depth"].get("0",0)
    common = ["Of which in main SKILL.md files","Of which in bundled files"]
    result = {
      "T1":[["Quantity","All of GitSkills","Analysed set"],
            ["Repositories containing skills",number(a["repositories"]),number(b["repositories"])],
            ["SKILL.md files",number(a["rows"]),number(b["rows"])],
            ["Files bundled with skills",number(raw_s["entry_types"].get("file",0)),number(valid_s["rows"])]],
      "T2":[["Quantity","Result"],
            ["URL occurrences, i.e. file–URL pairs",number(total["file_urls"])],
            [common[0],share(direct["file_urls"],total["file_urls"])],
            [common[1],share(indirect["file_urls"],total["file_urls"])],
            ["Distinct URLs",number(total["urls"])],
            ["Distinct hosts in these URLs",number(total["hosts"])],
            ["Files containing a found URL",share(total["files"],bases["files"],True)],
            ["Repositories containing a found URL",share(total["repositories"],bases["repositories"],True)]],
      "T3":[["Depth","Distinct URLs","Files with URLs",*names,"Repositories"]],
      "T4":[["Depth","Where the URL is located","File–URL pairs","Share"]],
      "T5":[["What the context analysis covered","Result for "+title],
            ["Repositories",share(t["unique_repositories"],total["repositories"],True)],
            ["SKILL.md and bundled files, together",share(t["analyzed_files"],total["files"],True)],
            ["URL occurrences in the text",number(m)],
            [common[0],share(main,m)], [common[1],share(m-main,m)],
            ["Distinct URLs",share(t["unique_urls"],total["urls"],True)],
            ["Distinct hosts",share(t["unique_domains"],total["hosts"],True)]],
      "T6":[["Role and its meaning",*names,"Total","Share"]]}
    for row in [*index["by_depth"],index["depth_totals"]]:
        d = row.get("depth")
        result["T3"].append([str(d) if d is not None else "Total",
              share(row["urls"],bases["urls"]), share(row["files"],bases["files"]),
              *(number(row[f"l{r}_urls"]) for r in levels),share(row["repositories"],bases["repositories"])])
        location = "" if d is None else "In SKILL.md itself" if not d else (
              "In a file reached after 1 hop" if d==1 else f"In a file reached after {d} hops")
        result["T4"].append([str(d) if d is not None else "Total",location,number(row["file_urls"]),
                             pct(row["file_urls"],total["file_urls"])])
    col_totals = [0]*len(levels)
    for category, meaning in ROLES.items():
        if categories and category not in categories:
            continue
        row = [context["categories_by_ring"][str(r)].get(category,0) for r in levels]
        col_totals = [a+b for a,b in zip(col_totals,row)]
        places = 4 if levels == [3,4,5] else 5
        result["T6"].append([category+" — "+meaning, *map(number,row), number(sum(row)),pct(sum(row),m,max_places=places)])
    result["T6"].append(["Selected roles" if categories else "Total",*map(number,col_totals),
                         number(sum(col_totals)),pct(sum(col_totals),m)])
    return result


def table_text(name, table):
    def row_text(row, head=False):
        cells = []
        for i,value in enumerate(row):
            if name=="T6" and not i and not head and " — " in value:
                role,description=value.split(" — ",1)
                value=f"`{role}` — {description}"
            value=value.replace("SKILL.md","`SKILL.md`")
            if not head and name in ("T3","T4","T6") and row is table[-1] and value:
                value="**"+value+"**"
            cells.append(value)
        return "| "+" | ".join(cells)+" |"
    sep = ["---:"]*len(table[0])
    if name!="T3":
        sep[1 if name=="T4" else 0]="---"
    return "\n".join([row_text(table[0],True),"|"+"|".join(sep)+"|",*(row_text(r) for r in table[1:])])


def facts(index,context,labels):
    ts = index["depth_totals"]
    den = index["depth_denominators"]
    s = context["summary"]
    roles = s["by_category"]
    only = index["overlap"]["urls"]["indirect_only"]
    near = sum(r["file_urls"] for r in index["by_depth"] if r["depth"]<=1)
    return {"repos":number(den["repositories"]), "files":number(den["files"]),
            "pairs":number(ts["file_urls"]), "urls":number(ts["urls"]),
            "repo_urls":number(labels["index_repo_urls"]),
            "directory_rows":number(index["sources"]["raw_artifact_siblings"]["entry_types"].get("dir",0)),
            "only":number(only),"only_pct":pct(only,ts["urls"]),
            "near":number(near),"near_pct":pct(near,ts["file_urls"]),
            "deepest":str(max((r["depth"] for r in index["by_depth"]),default="—")),
            "selected":number(s["indexed_file_urls"]),"missed":number(s["missing_file_urls"]),
            "matched":number(s["indexed_file_urls"]-s["missing_file_urls"]),
            "missed_pct":pct(s["missing_file_urls"],s["indexed_file_urls"]),
            "n":number(s["occurrences"]), "ref_pct":pct(roles["REFERENCE"]["occurrences"],s["occurrences"]),
            "unknown_pct":pct(roles["UNKNOWN"]["occurrences"],s["occurrences"]),
            "read":number(roles["READ_INSTRUCTIONS"]["occurrences"]),
            "follow":number(roles["FOLLOW_INSTRUCTIONS"]["occurrences"]),
            "authority":number(roles["AUTHORITY_TRANSFER"]["occurrences"]),
            "script":number(context["l5_script_hosts"].get("polyfill.io",0)),
            "multi":number(labels["multi_level_urls"])}


def template_path(cfg):
    return ROOT/"templates"/("all_levels.md" if cfg["levels"]==list(range(6)) else "levels_3_5.md")


def render(source, out, cfg):
    idx, ctx, labels = (read(source/f) for f in ("index.json","context.json","labels.json"))
    values = tables(idx,ctx,cfg["categories"])
    derived = facts(idx,ctx,labels)
    custom = (cfg["mode"]=="demo" or cfg["repositories"] or cfg.get("sample_repos") or cfg["min_depth"]
              or cfg.get("max_depth") is not None or cfg["categories"] or cfg["levels"] not in ([3,4,5],list(range(6)))
              or cfg["parser"]!="historical" or not labels["reference_equal"]
              or not read(source/"inputs.json")["matches_snapshot"])
    if custom:
        values["T1"][0][1] = "Before filtering"
        label = "DEMO — synthetic data" if cfg["mode"]=="demo" else "Variant analysis"
        text = f"# {label}\n\nThe scope covers levels {', '.join('L'+str(r) for r in cfg['levels'])}. "
        text += "The configuration and the population restrictions are recorded in run.json. "
        text += "Tables 1–4 describe the selected corpus and index. Tables 5–6 cover textual occurrences. "
        text += "The shares of selected roles refer to all occurrences in the analysed sample. "
        text += "A dash marks a percentage without a denominator.\n\n"
        text += "\n\n".join(f"## {title}\n\n{{{{T{i}}}}}" for i,title in enumerate(
            ["Corpus","Index","Depth and levels","File–URL pairs","Contexts","Roles"],1))
    else:
        text=template_path(cfg).read_text(encoding="utf-8")
    fields = {**derived,**{k:table_text(k,v) for k,v in values.items()}}
    if cfg["levels"]==list(range(6)):
        summary = ctx["summary"]
        added = sum(summary["by_ring"].get(str(r),0) for r in range(3))
        fields.update(added=number(added), added_pct=pct(added,summary["occurrences"]),
                      overrides=number(summary["by_category"]["PROMPT_OVERRIDE"]["occurrences"]))
    text = re.sub(r"\{\{(\w+)\}\}",lambda m:fields[m[1]],text)
    save(out/"tables.json",values)
    save(out/"facts.json",derived)
    (out/"report.md").write_text(text.rstrip()+"\n",encoding="utf-8")
    if cfg["pdf"]:
        from .pdf import typeset
        typeset(out)
    return {"tables":len(values),"cells":sum(len(r) for t in values.values() for r in t)}
