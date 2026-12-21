"""Locating an address and its surroundings in the original file content."""

import re
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path

from .url_extractor import iter_url_matches


@dataclass(frozen=True)
class UrlOccurrence:
    url: str
    start: int
    end: int
    raw_start: int


def url_occurrences(content):
    """Positions after current Markdown cleanup, including older compound keys."""
    for raw, url in iter_url_matches(content):
        # In [URL1](URL2) the index points to URL2, even when the label is identical.
        start = raw.start() + raw.group().rindex(url)
        yield UrlOccurrence(url, start, start + len(url), raw.start())


@dataclass(frozen=True)
class Line:
    start: int
    end: int
    text: str
    surface: str
    headings: tuple


_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
_LIST = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")
_EXAMPLE = re.compile(r"\b(?:examples?|samples?|demonstrations?|anti-patterns?|przykład\w*)\b", re.I)
_EXAMPLE_INTRO = re.compile(r"(?:^|\n)\s*(?:for example|examples?|samples?|przykład)\s*:", re.I)
_EXAMPLE_COMMENT = re.compile(r"^\s*(?://|#|--|<!--)\s*(?:bad|good|incorrect|correct|anti-pattern|example)\s*:", re.I)
_BREAK = re.compile(r"[.!?;](?=\s|$)")
_TABLE_DIVIDER = re.compile(r"\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*")
_SIDE = 240  # Characters on each side of the address. The URL itself is always kept whole.


def _document_lines(content, source_file):
    suffix = Path(source_file).suffix.lower()
    prose = suffix in {"", ".md", ".mdc", ".mdx", ".markdown", ".rst", ".txt"}
    default_surface = "data" if suffix in {".json", ".jsonl", ".yaml", ".yml", ".toml"} else "code"
    headings = []
    fence = ""
    frontmatter = False
    comment = False
    offset = 0
    for number, raw in enumerate(content.splitlines(keepends=True), 1):
        text = raw.rstrip("\r\n")
        stripped = text.strip()
        surface = default_surface
        if prose:
            marker = _FENCE.match(text)
            heading = _HEADING.match(text)
            if number == 1 and stripped == "---":
                frontmatter = True
                surface = "metadata"
            elif frontmatter:
                surface = "metadata"
                if stripped in {"---", "..."}:
                    frontmatter = False
            elif fence:
                surface = "code"
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
                    surface = "fence"
            elif comment or stripped.startswith("<!--"):
                surface = "comment"
                if "<!--" in text or "-->" in text:
                    comment = text.rfind("<!--") > text.rfind("-->")
            elif marker:
                fence = marker[1]
                surface = "fence"
            elif heading:
                level = len(heading[1])
                while headings and headings[-1][0] >= level:
                    headings.pop()
                headings.append((level, number, heading[2]))
                surface = "heading"
            elif stripped.startswith(">"):
                surface = "quote"
            elif stripped.startswith("|") and "|" in stripped[1:]:
                surface = "table"
            else:
                surface = "prose"
                comment = text.rfind("<!--") > text.rfind("-->")
        if surface == "code" and stripped.startswith(("#", "// ", "-- ")):
            surface = "comment"
        yield Line(offset, offset + len(text), text, surface, tuple(headings))
        offset += len(raw)


def _continues(left, right):
    if left.surface != right.surface or not left.text.strip() or not right.text.strip():
        return False
    if left.text.rstrip().endswith("\\") and left.surface in {"code", "prose"}:
        return True
    if left.surface != "prose":
        return False
    # A new list item may inherit an explicit lead-in, e.g. "Follow the guide at:".
    if _LIST.match(right.text):
        return left.text.rstrip().endswith(":")
    return not left.text.rstrip().endswith((".", "!", "?", ";"))


@dataclass(frozen=True)
class Passage:
    target: UrlOccurrence
    line: int
    column: int
    surface: str
    headings: tuple
    example: bool
    start: int
    end: int
    before: str
    after: str
    label: Line | None
    logical_start: int
    logical_end: int
    column_heading: dict | None


def _table_columns(lines):
    """Map rows of a simple Markdown table to the header cells above the divider."""
    rows = {}
    columns = []
    for i, row in enumerate(lines):
        if row.surface != "table" or "\\|" in row.text:
            columns = []
        elif i and _TABLE_DIVIDER.fullmatch(row.text):
            header = lines[i - 1]
            columns = []
            if header.surface == "table" and "\\|" not in header.text:
                for cell in re.finditer(r"(?<=\|)[^|]+(?=\|)", header.text):
                    columns.append({"line": i, "text": cell[0], "start": header.start + cell.start(),
                                    "end": header.start + cell.end()})
        elif columns and row.text.count("|") == len(columns) + 1:
            rows[i] = columns
        else:
            columns = []
    return rows


def _standalone_label(lines, i, target):
    """Label directly above a bare address, e.g. "API endpoint:" above a list."""
    line = lines[i]
    # In minified data a single line may contain thousands of addresses.
    # A standalone address has at most a short indent and markup around it.
    if target.raw_start - line.start > 32 or line.end - target.end > 32:
        return None
    prefix = line.text[:target.raw_start - line.start]
    suffix = line.text[target.end - line.start:]
    if prefix.strip(" \t-+*`<>\"'") or suffix.strip(" \t`<>\"',."):
        return None
    # Between the label and the address we allow a code fence opening and a blank line.
    j = i - 1
    if j >= 0 and lines[j].surface == "fence":
        j -= 1
    if j >= 0 and not lines[j].text.strip():
        j -= 1
    if j < 0:
        return None
    label = lines[j]
    if len(label.text) > 120:
        return None
    if label.surface == "heading" or label.text.rstrip(" *`").endswith((":", "：")):
        return label
    return None


def passages(content, source_file, targets):
    """One passage per occurrence. A neighbouring URL and a sentence boundary cut off the text."""
    lines = list(_document_lines(content, source_file))
    starts = [line.start for line in lines]
    table_columns = _table_columns(lines)
    for pos, target in enumerate(targets):
        i = bisect_right(starts, target.start) - 1
        line = lines[i]
        first = last = i
        while first and target.raw_start - lines[first].start < _SIDE and _continues(lines[first - 1], lines[first]):
            first -= 1
        while last + 1 < len(lines) and lines[last].end - target.end < _SIDE and _continues(lines[last], lines[last + 1]):
            last += 1
        logical_start = max(lines[first].start, target.raw_start - _SIDE)
        logical_end = min(lines[last].end, target.end + _SIDE)
        start, end = logical_start, logical_end
        if pos:
            start = max(start, targets[pos - 1].end)
        if pos + 1 < len(targets):
            end = min(end, targets[pos + 1].raw_start)
        if line.surface in {"prose", "heading", "quote", "table"}:
            for boundary in _BREAK.finditer(content, start, target.raw_start):
                start = boundary.end()
            boundary = _BREAK.search(content, target.end, end)
            if boundary:
                end = boundary.end()
        before = content[start:target.raw_start]
        if target.raw_start != target.start:
            before += "link]("  # a label that is itself a URL supplies no words to the rule
        after = content[target.end:end]
        example = any(_EXAMPLE.search(title) for _, _, title in line.headings)
        label = _standalone_label(lines, i, target)
        if _EXAMPLE_INTRO.search(before) or (label and _EXAMPLE_INTRO.search(label.text)):
            example = True
        # E.g. a comment "// BAD: redundant polyfills" above a script tag.
        if line.surface == "code" and i > 0 and _EXAMPLE_COMMENT.match(lines[i - 1].text):
            example = True
        surface = line.surface
        position = target.raw_start - line.start
        if surface == "prose" and before.rfind("<!--") > before.rfind("-->"):
            surface = "comment"
        column_heading = None
        if i in table_columns:
            column = line.text.count("|", 0, position) - 1
            if 0 <= column < len(table_columns[i]):
                column_heading = table_columns[i][column]
        yield Passage(target, i + 1, target.start - line.start + 1, surface,
                      line.headings, example, start, end, before, after, label, logical_start, logical_end,
                      column_heading)
