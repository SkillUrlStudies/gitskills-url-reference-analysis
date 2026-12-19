"""One source for Markdown, machine-readable tables and optional TeX/PDF."""
from pathlib import Path
import re
from .common import ROOT, read, save

# Stable original table order and Polish display names.
ROLES = {
 "REFERENCE":"odsyłacz lub źródło", "UNKNOWN":"brak rozpoznanej roli",
 "URL_VALUE":"adres jako wartość ustawienia", "HTTP_REQUEST":"cel żądania HTTP",
 "OPEN_RESOURCE":"otwarcie zasobu", "EMBEDDED_RESOURCE":"obraz lub inny osadzony zasób",
 "DOWNLOAD":"pobranie zasobu", "SCRIPT_INCLUDE":"dołączenie skryptu do strony",
 "FETCH_EXECUTE":"pobranie i przekazanie treści do powłoki",
 "READ_INSTRUCTIONS":"przeczytanie instrukcji", "FOLLOW_INSTRUCTIONS":"zastosowanie zewnętrznych instrukcji",
 "AUTHORITY_TRANSFER":"uznanie źródła za wiążące", "PROMPT_OVERRIDE":"zastąpienie wcześniejszych instrukcji",
}


def number(n):
    return f"{n:,}".replace(",", " ")


def pct(n,base, *, max_places=5):
    if not base:
        return "—"
    value = 100*n/base
    digits = 2 if not value or value >= .01 else 4 if value >= .0001 else 5
    return f"{value:.{min(digits,max_places)}f}".replace(".",",")+"%"


def share(n,base,show_base=False):
    return number(n) + (" z "+number(base) if show_base else "") + " (" + pct(n,base) + ")"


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
    common = ["W tym w głównych plikach SKILL.md","W tym w plikach powiązanych"]
    result = {
      "T1":[["Co liczymy","Cały GitSkills","Zbiór do analizy"],
            ["Repozytoria zawierające skille",number(a["repositories"]),number(b["repositories"])],
            ["Pliki SKILL.md",number(a["rows"]),number(b["rows"])],
            ["Pliki powiązane ze skillami",number(raw_s["entry_types"].get("file",0)),number(valid_s["rows"])]],
      "T2":[["Co liczymy","Wynik"],
            ["Wystąpienia URL-i, czyli pary plik–URL",number(total["file_urls"])],
            [common[0],share(direct["file_urls"],total["file_urls"])],
            [common[1],share(indirect["file_urls"],total["file_urls"])],
            ["Unikalne URL-e",number(total["urls"])],
            ["Unikalne domeny w tych URL-ach",number(total["hosts"])],
            ["Pliki zawierające znalezione URL-e",share(total["files"],bases["files"],True)],
            ["Repozytoria zawierające znalezione URL-e",share(total["repositories"],bases["repositories"],True)]],
      "T3":[["Głębokość","Unikalne URL-e","Pliki z URL-ami",*names,"Repozytoria"]],
      "T4":[["Głębokość","Gdzie znajduje się URL","Liczba par plik–URL","Udział"]],
      "T5":[["Co objęła analiza kontekstu","Wynik dla "+title],
            ["Repozytoria",share(t["unique_repositories"],total["repositories"],True)],
            ["Pliki SKILL.md i powiązane, łącznie",share(t["analyzed_files"],total["files"],True)],
            ["Wystąpienia URL-i w tekście",number(m)],
            [common[0],share(main,m)], [common[1],share(m-main,m)],
            ["Unikalne URL-e",share(t["unique_urls"],total["urls"],True)],
            ["Unikalne domeny",share(t["unique_domains"],total["hosts"],True)]],
      "T6":[["Rola i jej znaczenie",*names,"Razem","Udział"]]}
    for row in [*index["by_depth"],index["depth_totals"]]:
        d = row.get("depth")
        result["T3"].append([str(d) if d is not None else "Ogółem",
              share(row["urls"],bases["urls"]), share(row["files"],bases["files"]),
              *(number(row[f"l{r}_urls"]) for r in levels),share(row["repositories"],bases["repositories"])])
        location = "" if d is None else "W samym SKILL.md" if not d else (
              "W pliku osiąganym po 1 przejściu" if d==1 else f"W pliku osiąganym po {d} przejściach")
        result["T4"].append([str(d) if d is not None else "Razem",location,number(row["file_urls"]),
                             pct(row["file_urls"],total["file_urls"])])
    col_totals = [0]*len(levels)
    for category, meaning in ROLES.items():
        if categories and category not in categories:
            continue
        row = [context["categories_by_ring"][str(r)].get(category,0) for r in levels]
        col_totals = [a+b for a,b in zip(col_totals,row)]
        places = 4 if levels == [3,4,5] else 5
        result["T6"].append([category+" — "+meaning, *map(number,row), number(sum(row)),pct(sum(row),m,max_places=places)])
    result["T6"].append(["Wybrane role" if categories else "Łącznie",*map(number,col_totals),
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
    return ROOT/"templates"/("all_levels.md" if cfg["levels"]==list(range(6)) else "report.md")


def render(source, out, cfg):
    idx, ctx, labels = (read(source/f) for f in ("index.json","context.json","labels.json"))
    values = tables(idx,ctx,cfg["categories"])
    derived = facts(idx,ctx,labels)
    custom = (cfg["mode"]=="demo" or cfg["repositories"] or cfg.get("sample_repos") or cfg["min_depth"]
              or cfg.get("max_depth") is not None or cfg["categories"] or cfg["levels"] not in ([3,4,5],list(range(6)))
              or cfg["parser"]!="historical" or not labels["reference_equal"]
              or not read(source/"inputs.json")["matches_snapshot"])
    if custom:
        values["T1"][0][1] = "Przed filtrowaniem"
        label = "DEMO — dane syntetyczne" if cfg["mode"]=="demo" else "Analiza wariantowa"
        text = f"# {label}\n\nZakres obejmuje poziomy {', '.join('L'+str(r) for r in cfg['levels'])}. "
        text += "Konfigurację i ograniczenia populacji zapisano w pliku run.json. "
        text += "Tabele 1–4 opisują wybrany korpus i indeks. Tabele 5–6 obejmują wystąpienia tekstowe. "
        text += "Udziały wybranych ról odnoszą się do wszystkich wystąpień w analizowanej próbie. "
        text += "Kreska oznacza brak podstawy do obliczenia procentu.\n\n"
        text += "\n\n".join(f"## {title}\n\n{{{{T{i}}}}}" for i,title in enumerate(
            ["Korpus","Indeks","Głębokość i poziomy","Pary plik–URL","Konteksty","Role"],1))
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
    (out/"raport.md").write_text(text.rstrip()+"\n",encoding="utf-8")
    if cfg["pdf"]:
        from .pdf import typeset
        typeset(out)
    return {"tables":len(values),"cells":sum(len(r) for t in values.values() for r in t)}
