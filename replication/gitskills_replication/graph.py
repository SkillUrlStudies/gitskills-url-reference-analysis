"""Original local path matcher and BFS with explicit index parser version."""
import posixpath
import re
from collections import deque

from .url_extractor import extract_urls, remove_urls

PATH_RE = re.compile(
    r'(?<![\w/:])'
    r'((?:\.{1,2}/)?(?:[\w.-]+/)*'
    r'[\w.-]+\.(?:md|mdc|txt|py|sh|js|ts|json|yaml|yml|toml|rst))'
    r'(?![\w.-])',
    re.I
)
"""Paths in Markdown, backticks and plain text."""


def extract_file_references(content, available, current, *, legacy=True):
    # Paths inside URLs are not interpreted as local files.
    clean = remove_urls(content, legacy=legacy)
    result = set()

    for match in PATH_RE.finditer(clean):
        reference = match.group(1)
        current_dir = posixpath.dirname(current)

        # Path relative to the current file.
        relative = posixpath.normpath(
            posixpath.join(current_dir, reference)
        )

        # Path relative to the SKILL.md directory.
        root_relative = posixpath.normpath(reference)

        # For explicit ./ and ../ we use only the
        # interpretation relative to the current file.
        candidates = (
            [relative]
            if reference.startswith(("./", "../"))
            else [relative, root_relative]
        )

        for candidate in candidates:
            if candidate in available and candidate != current:
                result.add(candidate)

    return result


def find_url_chains(files, *, legacy=True):
    """One shortest path per file and URL, for a package mapping paths to text."""
    available = set(files)
    queue = deque([("SKILL.md", ["SKILL.md"])])
    visited = {"SKILL.md"}
    results = []

    while queue:
        current, path = queue.popleft()
        content = files[current]

        for url in extract_urls(content, legacy=legacy):
            results.append({
                "depth": len(path) - 1,
                "chain": path,
                "url": url,
                "source_file": current
            })

        if len(available) == len(visited):
            continue  # No undiscovered target remains.
        references = extract_file_references(content, available, current, legacy=legacy)

        for target in sorted(references):
            if target not in visited:
                visited.add(target)
                queue.append((target, path + [target]))

    return results
