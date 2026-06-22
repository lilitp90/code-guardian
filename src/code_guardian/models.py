"""Domain models for Code Guardian.

Every stage of the pipeline speaks in these types rather than raw Trivy dicts.
Keeping the domain model separate from Trivy's JSON shape means the rest of the
code is insulated from upstream schema changes: only the parser needs to know
what Trivy's output looks like.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class Severity(IntEnum):
    """Vulnerability severity, ordered so we can compute a "worst" severity.

    Ordered (IntEnum) so that ``max(...)`` gives the most severe value and we
    can sort/compare directly. Unknown is lowest so it never masks a real
    finding when ranking a package.
    """

    UNKNOWN = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def from_trivy(cls, value: str | None) -> Severity:
        """Map a Trivy severity string (e.g. "HIGH") to the enum, tolerantly."""
        if not value:
            return cls.UNKNOWN
        try:
            return cls[value.strip().upper()]
        except KeyError:
            return cls.UNKNOWN

    def __str__(self) -> str:
        return self.name


@dataclass(frozen=True, slots=True)
class Package:
    """A single dependency Trivy discovered."""

    name: str
    version: str
    purl: str | None = None
    # Line number in the manifest where this package is declared, if known.
    start_line: int | None = None
    # Trivy's stable package identifier (e.g. "body-parser@1.18.3"). Present for
    # lockfile ecosystems; used as the graph node id and to resolve edges.
    pkg_id: str | None = None
    # "direct" or "indirect" (root-level vs transitive), when Trivy reports it.
    relationship: str | None = None
    # IDs of packages this one depends on, enabling a true transitive graph.
    # Empty for flat manifests (e.g. requirements.txt) that carry no edges.
    depends_on: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Vulnerability:
    """A single vulnerability finding tied to a package.

    ``fixed_version`` is optional on purpose: Trivy emits findings with
    ``Status: affected`` and no fix available, and our parser must not assume
    the field exists.
    """

    vulnerability_id: str
    pkg_name: str
    installed_version: str
    severity: Severity
    fixed_version: str | None = None
    title: str | None = None
    primary_url: str | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class SeverityCounts:
    """Tally of findings by severity."""

    counts: dict[Severity, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def get(self, severity: Severity) -> int:
        return self.counts.get(severity, 0)


@dataclass(frozen=True, slots=True)
class Popularity:
    """Repository popularity from a public API (GitHub).

    Optional/failable by design: if the API is unreachable or rate-limited the
    scan still succeeds with ``fetched_ok = False``.
    """

    stars: int | None = None
    forks: int | None = None
    source: str = "github"
    fetched_ok: bool = False


@dataclass(slots=True)
class ScanReport:
    """The successful result of scanning one repository."""

    repo_name: str
    repo_url: str | None
    packages: list[Package]
    vulnerabilities: list[Vulnerability]
    counts: SeverityCounts
    critical_packages: set[str] = field(default_factory=set)
    popularity: Popularity | None = None


@dataclass(frozen=True, slots=True)
class RepoError:
    """A structured failure for one repository.

    Carrying the failing ``stage`` makes logs and the run summary actionable,
    and lets the orchestrator keep processing other repositories (fail-soft).
    """

    repo: str
    stage: str
    reason: str


# A repository either yields a report or a structured error; never an exception
# that escapes the per-repo boundary.
RepoOutcome = ScanReport | RepoError


@dataclass(frozen=True, slots=True)
class RunSummary:
    """Aggregate view of a whole run across all repositories."""

    succeeded: int
    failed: int
    counts: SeverityCounts

    @property
    def total_repos(self) -> int:
        return self.succeeded + self.failed

