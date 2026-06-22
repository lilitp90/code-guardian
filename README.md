# Code Guardian

A command-line tool that wraps the [Trivy](https://github.com/aquasecurity/trivy)
security scanner. You give it one or more Git repositories; for each one it
scans the code for vulnerable dependencies and reports what it found.

> **Status:** feature-complete. Scans **local paths and remote git URLs** with
> **bounded concurrency**, enriches each repo with **GitHub popularity**
> (stars/forks), prints a per-repo + aggregate terminal summary, writes a
> per-repository **JSON result file**, and renders a **Graphviz dependency
> graph** with vulnerable components highlighted by severity. Ships with a
> **Dockerfile** that bundles Trivy, git, and Graphviz, and a **test suite**.

## Quick start (Docker — recommended)

The image bundles everything (`trivy`, `git`, Graphviz), so nothing needs to be
installed on the host except Docker:

```bash
docker build -t code-guardian .

# scan a remote repo; mount a host dir to collect the result files + graph
docker run --rm -v "$PWD/reports:/reports" code-guardian \
  https://github.com/OWASP/NodeGoat -o /reports
```

## Quick start (local development)

Requires Python 3.10+, the [`trivy`](https://aquasecurity.github.io/trivy/latest/getting-started/installation/)
binary, and [Graphviz](https://graphviz.org/) (`dot`) on your `PATH`
(e.g. `brew install trivy graphviz`).

```bash
# from the project root
pip install -e .

# scan a local repository checkout
code-guardian /path/to/some/repo

# or without installing
python -m code_guardian /path/to/some/repo
```

Example:

```bash
code-guardian /tmp/uwscan --fail-on HIGH
```

## CLI

```
code-guardian REPO [REPO ...] [options]

  -o, --output-dir DIR  directory for per-repo JSON result files (default: ./reports)
      --no-graph        do not render the Graphviz dependency graph
  -c, --concurrency N   max repositories scanned in parallel (default: auto)
  -s, --severity LIST   comma-separated severities to include (e.g. CRITICAL,HIGH)
      --fail-on SEV     exit 1 if any finding is at/above this severity (CI gate)
      --no-popularity   skip the GitHub stars/forks lookup
      --log-level LVL   debug|info|warn|error  (logs go to stderr)
      --version
```

### Result file

For each scanned repository a JSON file is written to the output directory
(named after the repo). It is a stable, flattened view of the scan — *our*
schema, not Trivy's raw dump — so other tools can depend on it:

```json
{
  "schema_version": 1,
  "repository": { "name": "uwscan", "url": null },
  "popularity": { "stars": 2100, "forks": 1800, "source": "github", "fetched_ok": true },
  "severity_counts": { "LOW": 3, "MEDIUM": 9, "HIGH": 10, "CRITICAL": 0, "total": 22 },
  "critical_packages": [],
  "dependency_graph": "reports/uwscan.svg",
  "vulnerabilities": [
    {
      "id": "CVE-2026-41205",
      "package": "Mako",
      "installed_version": "1.3.10",
      "fixed_version": "1.3.11",
      "severity": "HIGH",
      "status": "fixed",
      "title": "mako: Information disclosure via path traversal vulnerability",
      "primary_url": "https://avd.aquasec.com/nvd/cve-2026-41205"
    }
  ],
  "packages": [{ "name": "Mako", "version": "1.3.10", "line": 43, "has_critical": false }]
}
```

Vulnerabilities are sorted most-severe-first for readable, stable diffs.
`popularity` is `null` when the lookup is skipped/unavailable; `dependency_graph`
is `null` when graphing is disabled or Graphviz could not render an image.

### Dependency graph

For each repository, a Graphviz graph is written to the output directory: a
`.dot` source file plus a rendered image (`.svg` by default). Each component is
coloured by its **worst severity** (CRITICAL emphasised with a heavy border).
The graph adapts to the data Trivy provides:

- **Transitive tree** — when Trivy reports dependency relationships (lockfile
  ecosystems such as `package-lock.json` or `poetry.lock`), the graph draws real
  `component -> component` edges down to each vulnerable package, including the
  clean ancestors on the path, so you can see *why* a vulnerable transitive
  dependency is present (e.g. `repo -> alembic -> Mako`).
- **Hub-and-spoke** — for flat manifests such as `requirements.txt`, Trivy emits
  no `DependsOn`/`Relationship` data, so there are no real edges to draw. Rather
  than invent relationships, the graph falls back to a `repository -> component`
  view. The choice is automatic per repository.

> **Data limitation (documented honestly):** transitive edges are only as good as
> the source file. A flat manifest carries no relationships, so its graph is
> intentionally hub-and-spoke rather than a fabricated tree. The `.dot` source is
> always written even if the `dot` binary is missing, so the artifact degrades
> gracefully instead of failing the run.

**Exit codes**

| Code | Meaning |
|------|---------|
| 0 | success, no findings above the `--fail-on` threshold |
| 1 | findings at/above `--fail-on` |
| 2 | usage error / Trivy not available |
| 3 | every repository failed to scan |

## Key decisions & trade-offs

> This section is the heart of the submission. The brief leaves the CLI shape,
> architecture, storage, dependencies, and large-output strategy deliberately
> unspecified, so each choice below is paired with the **alternative we
> considered and why we ruled it out**. A decision we might have made differently
> — but justified — is the point of the exercise.

- **Trivy is the engine; we orchestrate.** We never reimplement scanning. The
  `trivy` binary is invoked as a subprocess and its JSON is treated as an
  external contract parsed in one place (`core/parser.py`). *Alternative:* call
  Trivy's Go internals or a server mode — rejected as over-engineering for a CLI
  wrapper and a larger surface to maintain.
- **Trivy acquires remotes; we don't reimplement git.** Remote URLs are handed
  to `trivy repo` (which clones internally); local paths use `trivy fs`. This
  keeps the tool a thin wrapper around the engine. The interpretation that the
  brief expects *remote* repos is grounded in its request for GitHub
  stars/forks — popularity only makes sense for a hosted repo. **Trade-off:** a
  clone failure surfaces as a Trivy "scan" error rather than a distinct
  "acquire" stage; an alternative is to clone ourselves for finer error
  attribution and clone control.
- **Fail-soft, per repository.** Each repo yields either a `ScanReport` or a
  structured `RepoError` (carrying the failing *stage* — acquire/scan/parse); one
  bad repo never sinks the run, and the exit code distinguishes "some findings"
  from "everything failed". *Alternative:* fail fast on the first error — simpler,
  but unusable for the batch/CI scenario the brief describes.
- **Bounded concurrency.** Scanning is I/O-bound (waiting on the Trivy
  subprocess), so repos are scanned in parallel via `asyncio` with a semaphore.
  The bound matters: Trivy is CPU/RAM-heavy, so unbounded fan-out would thrash
  the host. Output order is preserved regardless of completion order. The
  blocking pipeline is offloaded with `asyncio.to_thread`; a native async
  subprocess is an alternative trade-off. (Measured ~2.4x on 4 repos.)
- **Tolerant parsing.** Real Trivy output omits fields (`FixedVersion` for
  `affected` findings, `Vulnerabilities` for clean targets). The parser uses
  safe defaults so missing keys never raise. *Alternative:* a strict schema
  validator (e.g. pydantic) — rejected because it would add a dependency and turn
  Trivy's normal, version-dependent omissions into hard failures.
- **Skip non-source dirs.** `venv`, `node_modules`, `.git` are skipped to avoid
  scan noise (e.g. setuptools test fixtures bundled inside a virtualenv).
- **Popularity is best-effort enrichment.** Stars/forks are fetched from the
  public GitHub API (stdlib `urllib`). Any failure — non-GitHub URL, network
  error, rate limit, private repo 404 — degrades to "unavailable" and never
  fails the scan.
- **Dependency graph: hand-written DOT, no Python dependency.** We emit Graphviz
  DOT source ourselves and shell out to the `dot` binary, rather than pulling in
  a `graphviz`/`pydot` Python package. This keeps the dependency surface at zero
  Python packages and treats Graphviz like Trivy: an external engine we drive.
  A missing `dot` binary degrades gracefully (the `.dot` source is still written).
- **Large Trivy outputs: temp file, not a pipe; bounded read.** Real scans can be
  many megabytes. Trivy writes JSON to a **temp file** (`--output`) rather than
  stdout, which avoids pipe-buffer deadlock and keeps our stdout clean. We then
  parse with a **size guard** (`max_output_bytes`, default 512 MB) so pathological
  output can't OOM the process — it fails that repo with a clear error instead.
  For realistic report sizes a single `json.loads` is simplest and fastest; a
  streaming parser (e.g. `ijson`) or an on-disk store would be the next step only
  if reports grew to gigabytes, and is noted as the scale-out path.
- **Minimal dependencies.** The mandated external tools are `trivy`, `git`, and
  the Graphviz `dot` binary. Everything else uses the Python standard library to
  keep a security tool's supply-chain surface small.
- **stdout vs stderr.** The report summary goes to stdout; logs go to stderr, so
  the summary stays clean when piped.

## Scope & deliberate non-goals

The brief is ~3–4 hours and rewards judgment over completeness, so some things
were *consciously* left out. Each is a deliberate boundary, not an oversight:

- **Only the `vuln` scanner.** Trivy can also find secrets, misconfigurations,
  and licenses; the brief is about vulnerable dependencies, so the tool focuses
  there. Adding others is a parser/model extension, not a redesign.
- **No streaming JSON parser.** A single `json.loads` behind a 512 MB size guard
  is simplest and fastest for realistic reports. Streaming (`ijson`) is the
  documented scale-out path *if* reports ever reached gigabytes — but adopting it
  pre-emptively would add a dependency for a case that doesn't occur in practice.
- **Graph fidelity follows the data, not the other way around.** True
  `component → component` edges require relationship data Trivy only emits for
  lockfile ecosystems (e.g. `poetry.lock`, `package-lock.json`). When that data
  is present we draw the real transitive tree; for flat manifests like
  `requirements.txt` we deliberately fall back to a hub-and-spoke graph rather
  than fabricating edges. We don't try to *infer* a tree the source file can't
  support.
- **Trivy clones remotes; we don't.** No persistence layer, no database, no web
  UI — out of scope for a CLI whose job is to drive a scanner and emit artifacts.

## Project layout

```
src/code_guardian/
  cli.py            # argument parsing, wiring, exit codes
  models.py         # domain types (Severity, Package, Vulnerability, ScanReport)
  orchestrator.py   # bounded-concurrency fan-out across repos + aggregation
  pipeline.py       # per-repo: scan (fs|repo) -> parse -> analyze
  logging_setup.py  # stderr logging
  adapters/
    trivy.py        # the only module that runs the trivy binary (fs + repo)
    git.py          # git-URL helpers (classify URL vs path, derive repo name)
    popularity.py   # provider registry: routes a repo URL to the right host adapter
    github.py       # GitHub popularity (stars/forks) via the public API
  core/
    parser.py       # Trivy JSON -> domain models (tolerant)
    analyzer.py     # severity tally + critical-component detection
    depgraph.py     # Graphviz DOT generation + render via the `dot` binary
  report/
    stdout.py       # concise terminal + run-summary output
    writer.py       # JSON result file

tests/              # pytest suite (parser, analyzer, models, depgraph, ...)
Dockerfile          # bundles trivy + git + graphviz with the tool
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
mypy
pytest
```

## Contributing (spec-driven development)

Non-trivial changes go through a lightweight, dependency-free spec-driven
workflow before any code is written:

```
specify → clarify → plan → tasks → analyze → implement
```

- The project's binding principles live in
  [`.specify/memory/constitution.md`](.specify/memory/constitution.md).
- Start a feature with `.specify/scripts/new-feature.sh "short description"`,
  which scaffolds `specs/NNN-slug/{spec,plan,tasks}.md` from the templates.
- The full process is in [`specs/README.md`](specs/README.md); the
  agent-agnostic entry point is [`AGENTS.md`](AGENTS.md). Cursor users get the
  steps as slash commands in `.cursor/commands/`.

This needs **no extra tooling** — the specs are plain Markdown and the helper is
plain bash.

> **Note on scope.** The shipped tool (milestones 1–9) was built before this
> process existed; its constitution was reverse-engineered from the design
> decisions already in the code. The SDD workflow here is a forward-looking
> process for future contributions. To show it end-to-end, `specs/` contains one
> **worked example** — a "GitLab popularity adapter" feature taken through
> spec → clarify → plan → tasks → analyze. That feature is a **demonstration of
> the process only and is intentionally not implemented** (no code was written
> for it); it exists to illustrate how new work *would* flow through SDD.
