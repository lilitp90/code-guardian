# Spec: gitlab popularity adapter

> **Demonstration only.** This feature is a worked example of the spec-driven
> workflow (spec → clarify → plan → tasks → analyze). It is **not implemented** —
> no code was written for it. Its purpose is to show how a new feature would flow
> through SDD, not to ship the feature.

> The **what** and **why**. No technology choices, no code, no file names.
> Describe behaviour an operator/user can observe. Mark every unknown with
> `[NEEDS CLARIFICATION: question]` rather than guessing.

- **Spec ID:** 001-gitlab-popularity-adapter
- **Status:** Clarified
- **Created:** 2026-06-22
- **Owner:** Lilit

## 1. Summary

Code Guardian enriches each scanned repository with popularity (stars/forks).
Today that only works for GitHub-hosted repositories; a GitLab-hosted repo
shows no popularity at all. This feature adds popularity enrichment for GitLab
repositories, reported identically to GitHub's.

## 2. Motivation / why

Popularity is a signal operators use to judge how widely a dependency is
trusted. Many real targets live on GitLab; silently returning "unavailable"
for them is a gap. This serves the brief's "popularity from a public API"
requirement and Constitution III (best-effort enrichment, never fatal).

## 3. User scenarios (acceptance criteria)

Write each as Given / When / Then so it is directly testable.

- **AC-1** — Given a GitLab repository URL, when it is scanned with enrichment
  enabled, then the report shows the repository's stars and forks.
- **AC-2** — Given a GitHub repository URL, when it is scanned, then popularity
  behaviour is unchanged (no regression).
- **AC-3 (failure path)** — Given a GitLab URL whose popularity cannot be
  fetched (network error, rate limit, unexpected response), when scanned, then
  popularity is reported as unavailable and the scan still succeeds (fail-soft
  per Constitution III).

## 4. Functional requirements

Each requirement is atomic and testable.

- **FR-1** — The system MUST recognise gitlab.com-hosted repository URLs and
  fetch their stars and forks from a public API.
- **FR-2** — The system MUST record which source the popularity came from.
- **FR-3** — The system MUST treat any popularity-fetch failure as "unavailable"
  and never fail the scan because of it.
- **FR-4** — The system MUST query the public API unauthenticated; rate-limited
  responses are treated as a fetch failure (FR-3), not an error.

## 5. Non-functional requirements

- **NFR-1 (resilience)** — Every popularity-fetch failure degrades to
  "unavailable"; it is never fatal to the scan.
- **NFR-2 (performance)** — At most one popularity request per repository, with a
  bounded timeout.
- **NFR-3 (operability)** — Failures log to stderr; stdout (the report) and exit
  codes are unaffected.

## 6. Out of scope

- Self-hosted GitLab instances (gitlab.com only for now), to bound the work.
  Resolves the host-scope open question.
- Authenticated requests / token support (unauthenticated best-effort only;
  a token-backed higher rate limit can be a follow-up). Resolves the auth open
  question.
- Popularity for local-path scans with no remote URL (no host to query).

## 7. Open questions

_None — all clarifications resolved (see §6 and FR-4)._

## 8. Review checklist

- [x] No implementation detail leaked into this spec (no stack/files/APIs).
- [x] Every requirement is testable.
- [x] At least one failure-path acceptance criterion exists.
- [x] All `[NEEDS CLARIFICATION]` markers resolved before planning.
- [x] Consistent with the Constitution (no principle silently violated).
