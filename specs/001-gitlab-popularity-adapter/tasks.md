# Tasks: gitlab popularity adapter

> **Demonstration only.** Worked example of the SDD workflow; these tasks were
> **not executed** and the feature is **not implemented**. See `spec.md`.

> The plan broken into small, ordered, individually verifiable units. Prefer
> test-first. Mark independent tasks that can run in parallel with `[P]`.
> Each task names the file(s) it touches and the acceptance criterion / FR it
> serves so progress maps back to the spec.

- **Spec ID:** 001-gitlab-popularity-adapter
- **Status:** Not started

## Legend
- `[ ]` todo · `[x]` done
- `[P]` parallelizable (no dependency on a sibling task)
- `(AC-n / FR-n)` the spec item this task satisfies

## Tasks

- [ ] **T001** — Write failing test: a gitlab.com URL yields stars/forks with
  `source="gitlab"` (mock `urllib`); `project_path_from_url` parses gitlab URLs
  and returns `None` for github/local · `tests/test_gitlab.py` · (AC-1, FR-1, FR-2)
- [ ] **T002** — Implement `project_path_from_url` + `fetch_popularity` to pass
  T001: detect gitlab.com URLs, call `GET /api/v4/projects/<owner%2Frepo>`, read
  `star_count`/`forks_count` · `src/code_guardian/adapters/gitlab.py` · (FR-1, FR-2)
- [ ] **T003** — Write failing test: every fetch failure (HTTPError incl. rate
  limit, URLError, timeout, bad JSON) returns `Popularity(fetched_ok=False)` and
  never raises · `tests/test_gitlab.py` · (AC-3, FR-3, FR-4)
- [ ] **T004** — Make T003 pass: wrap the request in the same fail-soft error
  handling as the GitHub adapter · `src/code_guardian/adapters/gitlab.py` · (FR-3, FR-4)
- [ ] **T005** — Write failing test: dispatch routes a gitlab URL to the gitlab
  adapter, a github URL to the github adapter, and a local path to no popularity
  · `tests/test_pipeline.py` · (AC-1, AC-2)
- [ ] **T006** — Add the provider registry and replace the hardcoded
  `github.fetch_popularity` call with a host-based lookup · `src/code_guardian/pipeline.py` · (FR-1)
- [ ] **T007** — Docs: add the dispatch decision to the README "Key decisions &
  trade-offs" ledger; flip spec.md/plan.md status to Implemented · `README.md`

## Definition of done (per Constitution quality gates)

- [ ] `ruff check .` clean
- [ ] `mypy` clean
- [ ] `pytest` green, new behaviour covered
- [ ] spec.md / plan.md status updated to reflect reality
- [ ] new decisions/trade-offs recorded in README
