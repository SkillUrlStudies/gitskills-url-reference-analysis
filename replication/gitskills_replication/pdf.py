"""Typeset the generated Markdown. Pandoc handles prose and TeX handles table widths."""
import re
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from .common import read
from .report import table_text

PREAMBLE = r"""\documentclass[a4paper,10pt]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage[english]{babel}
\usepackage[margin=18mm,top=18mm,bottom=19mm,headheight=13pt,headsep=6mm,footskip=10mm]{geometry}
\usepackage{booktabs,array,microtype,graphicx,xcolor,fancyhdr}
\usepackage[hidelinks]{hyperref}
\definecolor{ink}{HTML}{153D50}
\definecolor{accent}{HTML}{0A6869}
\setcounter{secnumdepth}{-2}
\setlength{\parindent}{0pt}
\setlength{\parskip}{4pt}
\setlength{\tabcolsep}{3pt}
\setlength{\emergencystretch}{2em}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\DeclareUnicodeCharacter{2192}{\ensuremath{\rightarrow}}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small\sffamily\bfseries\color{accent}GitSkills}
\fancyhead[R]{\small\sffamily\color{ink}Reachability and role of URLs}
\fancyfoot[R]{\small\sffamily\color{ink}\thepage}
\renewcommand{\headrulewidth}{0.3pt}
\makeatletter
\renewcommand\section{\@startsection{section}{1}{0pt}{-7pt}{7pt}{\LARGE\sffamily\bfseries\color{ink}}}
\renewcommand\subsection{\@startsection{subsection}{2}{0pt}{-8pt}{4pt}{\large\sffamily\bfseries\color{ink}}}
\renewcommand\subsubsection{\@startsection{subsubsection}{3}{0pt}{-5pt}{2pt}{\normalsize\sffamily\bfseries\color{accent}}}
\makeatother
\raggedbottom
\begin{document}
"""


def tabular(key, rows):
    def escape(value):
        return re.sub(r"([%&#_$])",r"\\\1",value)
    lines = []
    for pos,row in enumerate(rows):
        cells = [escape(v) for v in row]
        if pos==0 or (pos==len(rows)-1 and key in ("T3","T4","T6")):
            cells = [r"\textbf{"+v+"}" for v in cells]
            if pos:
                lines.append(r"\midrule")
        lines.append(" & ".join(cells)+r" \\")
        if not pos:
            lines.append(r"\midrule")
    fmt = ("rlrr" if key=="T4" else "l"+"r"*(len(rows[0])-1))
    size = r"\footnotesize" if key in ("T3","T6") else r"\small"
    if len(rows[0])>=9:
        size = r"\footnotesize\setlength{\tabcolsep}{1.5pt}"
    if key=="T6":
        width = .38 if len(rows[0])==9 else .49 - .052*(len(rows[0])-6)
        fmt = r">{\raggedright\arraybackslash}p{"+str(round(width,3))+r"\linewidth}" + fmt[1:]
    return "\n".join([r"\par\begingroup"+size+r"\renewcommand{\arraystretch}{1.13}",
                r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}"+fmt+r"@{}}\toprule",
                *lines,r"\bottomrule\end{tabular*}\par\endgroup"])


def typeset(out):
    markdown = (out/"report.md").read_text(encoding="utf-8")
    tables = read(out/"tables.json")
    for key,rows in tables.items():
        markdown = markdown.replace(table_text(key,rows),"BLOCK"+key)
    body = subprocess.run(["pandoc","-f","markdown-raw_tex","-t","latex","--wrap=none"],
                          input=markdown,capture_output=True,encoding="utf-8",check=True).stdout
    for key,rows in tables.items():
        if body.count("BLOCK"+key)!=1:
            raise ValueError(f"Missing table {key}")
        body = body.replace("BLOCK"+key,tabular(key,rows))
    for title in (r"\subsubsection{Reference depth",r"\subsection{3."):
        body = body.replace(title,r"\clearpage"+"\n"+title)
    tex = out/"report.tex"
    tex.write_text(PREAMBLE+body+"\n\\end{document}\n",encoding="utf-8")
    with TemporaryDirectory(dir=out) as scratch:
        for _ in range(2):
            build = subprocess.run(["pdflatex","-no-shell-escape","-interaction=nonstopmode","-halt-on-error",
                                    str(tex.resolve())], cwd=scratch,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if build.returncode:
                raise RuntimeError(build.stdout[-1200:].decode(errors="replace"))
        log = (Path(scratch)/"report.log").read_text(errors="replace")
        for line in log.splitlines():
            if "Overfull" in line or "Missing character" in line:
                print(line)
        (Path(scratch)/"report.pdf").replace(out/"report.pdf")
