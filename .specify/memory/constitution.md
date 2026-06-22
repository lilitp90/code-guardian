# Code Guardian Constitution

The non-negotiable principles every spec, plan, and implementation in this
project must satisfy. When a plan conflicts with the constitution, the
constitution wins — or the constitution is amended first (see *Governance*).

- **Version:** 1.0.0
- **Ratified:** 2026-06-22
- **Last amended:** 2026-06-22

---

## Core principles

### I. Trivy is the engine; we orchestrate
We never reimplement security scanning. The `trivy` binary is invoked as a
subprocess and its JSON output is treated as an external contract, parsed in
exactly one place (`core/parser.py`). The same applies to other external
engines we lean on (git for cloning, Graphviz `dot` for rendering): we drive
them, we do not rebuild them.
- *Rationale:* our value is the orchestration layer, not duplicating a
  36k-star, security-company-maintained scanner. A thin wrapper is easier to
  trust, audit, and maintain.

### II. Minimal dependencies (stdlib-first)
Runtime Python dependencies stay at **zero**. New functionality uses the
standard library unless a capability is genuinely impossible without a package.
External *binaries* (`trivy`, `git`, `dot`) are acceptable and are bundled in
the Docker image.
- *Rationale:* this is a security tool; every dependency is supply-chain
  surface. Adding one must be justified in the plan against this principle.

### III. Fail-soft, per repository
Scanning one repository must never crash the whole run. Each repository yields
either a `ScanReport` or a structured `RepoError` carrying the failing stage.
Best-effort enrichment (e.g. GitHub popularity) degrades to "unavailable" and
is never fatal.
- *Rationale:* a multi-repo run is an operations task; one bad input must not
  destroy results for good inputs.

### IV. Resilience through tolerant parsing
The parser assumes real-world, irregular tool output: missing fields, empty
sections, and schema drift use safe defaults rather than raising. Structurally
unusable input fails that one repository cleanly.
- *Rationale:* Trivy output varies by ecosystem and version; brittleness here
  would violate Principle III.

### V. Stable, versioned contracts
What we emit is *our* contract, not a passthrough of Trivy's raw output:
- result files carry a `schema_version` and a flattened, stable-sorted shape;
- **stdout** is reserved for the report; **logs go to stderr**;
- **exit codes** are a CI gate (`0` clean / `1` `--fail-on` threshold met /
  `2` usage or Trivy missing / `3` all repositories failed).
- *Rationale:* downstream consumers and CI pipelines depend on these; they
  change only via a deliberate, documented version bump.

### VI. Bounded concurrency
Multi-repo work is parallelized (it is I/O-bound) but always **capped** (a
semaphore). Output order is deterministic regardless of completion order.
- *Rationale:* unbounded fan-out of a RAM/CPU-heavy scanner thrashes the host;
  the cap is the difference between fast and self-defeating.

### VII. Production quality is part of "done"
Every change keeps the project green on: `ruff` (lint), `mypy --strict` (types),
and `pytest` (tests). New behaviour ships with tests that mock external
boundaries (subprocess, network) so the suite is fast and hermetic.
- *Rationale:* the brief is graded on senior engineering judgment, not feature
  count; quality gates encode that judgment.

### VIII. Decisions are justified and recorded
Ambiguity is resolved by a reasoned call, and the *why* (plus the trade-off and
the road not taken) is written down — in the spec/plan and the README's
decision ledger.
- *Rationale:* "A well-justified decision we might have made differently scores
  far better than an unmade one." Reasoning is the deliverable.

---

## Quality gates (definition of done)

A task or feature is not done until all of the following hold:

1. `ruff check .` passes.
2. `mypy` passes (strict, configured in `pyproject.toml`).
3. `pytest` passes, and new behaviour has covering tests.
4. The relevant spec/plan reflects what was actually built.
5. Any new decision/trade-off is captured in the README decision ledger.
6. No new runtime Python dependency was added without a Principle II
   justification in the plan.

---

## Governance

- This constitution supersedes ad-hoc conventions. Plans include a
  "Constitution check" confirming compliance (or listing justified exceptions).
- **Amendments** are made by editing this file in the same change that relies on
  them, with a version bump and a one-line rationale in the amendment.
- **Versioning (semver):**
  - **MAJOR** — remove/redefine a principle in a backward-incompatible way.
  - **MINOR** — add a principle or materially expand guidance.
  - **PATCH** — clarifications and wording that don't change meaning.
- Exceptions must be explicit, scoped, and justified in the plan that needs
  them; an unjustified violation blocks "done".
