"""Counters of textual occurrences and distinct files. The ring does not affect the category."""

from collections import Counter
from dataclasses import dataclass, field

from .usage import CATEGORIES


@dataclass
class Ranking:
    occurrences: Counter = field(default_factory=Counter)
    files: Counter = field(default_factory=Counter)

    def rows(self, key: str, top_n: int | None) -> list[dict]:
        names = sorted(self.occurrences, key=lambda name: (-self.occurrences[name], name))
        return [
            {key: name, "occurrences": self.occurrences[name], "files": self.files[name]}
            for name in names[:top_n]
        ]


@dataclass
class Counts:
    eligible_files: int = 0
    analyzed_files: int = 0
    versions: int = 0
    missing_content_files: int = 0
    partial_versions: int = 0
    indexed_file_urls: int = 0
    missing_file_urls: int = 0
    files_with_role: int = 0
    urls: set[str] = field(default_factory=set)
    repositories: Ranking = field(default_factory=Ranking)
    domains: Ranking = field(default_factory=Ranking)
    roles: Counter = field(default_factory=Counter)
    role_files: Counter = field(default_factory=Counter)
    direct: Counter = field(default_factory=Counter)
    surfaces: Counter = field(default_factory=Counter)
    depths: Counter = field(default_factory=Counter)
    rings: Counter = field(default_factory=Counter)
    examples: int = 0
    negated: int = 0
    delegations: int = 0

    def add_occurrence(self, repo: str, use: dict) -> None:
        role = use["category"]
        self.urls.add(use["url"])
        self.repositories.occurrences[repo] += 1
        self.domains.occurrences[use["domain"]] += 1
        self.roles[role] += 1
        self.depths[use["depth"]] += 1
        ring = "unclassified" if use["ring"] is None else str(use["ring"])
        self.rings[ring] += 1
        self.surfaces[use["surface"]] += 1
        self.examples += use["example"]
        self.negated += use["negated"]
        self.delegations += use["asserted_delegation"]
        if use["basis"] == "direct":
            self.direct[role] += 1

    def finish_file(self, repo: str, selected_count: int, seen_count: int,
                    domains: set[str], roles: set[str]) -> None:
        """Close out all versions of one file, including a file without any matches."""
        self.eligible_files += 1
        self.indexed_file_urls += selected_count
        self.missing_file_urls += selected_count - seen_count
        if seen_count:
            self.analyzed_files += 1
            self.repositories.files[repo] += 1
            self.domains.files.update(domains)
            self.role_files.update(roles)
            if roles - {"UNKNOWN"}:
                self.files_with_role += 1

    def summary(self, rings: tuple[int, ...] | None, top_n: int | None) -> dict:
        total = self.roles.total()
        return {
            "method": "url-context-13", "scope": "url_chains", "rings": rings,
            "top_n": top_n, "eligible_files": self.eligible_files,
            "analyzed_files": self.analyzed_files, "analyzed_versions": self.versions,
            "missing_content_files": self.missing_content_files,
            "partial_versions": self.partial_versions, "indexed_file_urls": self.indexed_file_urls,
            "missing_file_urls": self.missing_file_urls, "files_with_known_role": self.files_with_role,
            "occurrences": total, "unique_urls": len(self.urls),
            "unique_repositories": len(self.repositories.occurrences),
            "unique_domains": len(self.domains.occurrences),
            "known_role_occurrences": total - self.roles["UNKNOWN"],
            "example_occurrences": self.examples, "negated_occurrences": self.negated,
            "direct_delegation_in_prose": self.delegations,
            "by_surface": dict(sorted(self.surfaces.items())),
            "by_depth": dict(sorted(self.depths.items())),
            "by_ring": dict(sorted(self.rings.items())),
            "by_category": {
                role: {"description": description, "occurrences": self.roles[role],
                       "files": self.role_files[role], "direct": self.direct[role]}
                for role, description in CATEGORIES.items()
            },
            "repositories": self.repositories.rows("repo", top_n),
            "domains": self.domains.rows("domain", top_n),
        }
