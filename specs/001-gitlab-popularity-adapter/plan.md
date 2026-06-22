# Plan: gitlab popularity adapter

> **Demonstration only.** Worked example of the SDD workflow; the feature is
> **not implemented** (no code written). See `spec.md` for context.

> The **how**. Derived from the approved spec. This is where engineering
> judgment and trade-offs are recorded. Do not introduce requirements here that
> aren't in the spec — change the spec instead.

- **Spec ID:** 001-gitlab-popularity-adapter  (see `spec.md` in this folder)
- **Status:** Approved
- **Created:** 2026-06-22

## 1. Constitution check

Confirm this plan complies with each principle, or justify an exception.

| Principle | Complies? | Note / justified exception |
|-----------|-----------|----------------------------|
| I. Trivy is the engine | yes | New network I/O lives in an adapter; core stays pure. |
| II. Minimal dependencies | yes | Uses stdlib `urllib`, like the GitHub adapter. No new dependency. |
| III. Fail-soft per repo | yes | Every fetch failure returns `Popularity(fetched_ok=False)`. |
| IV. Tolerant parsing | yes | Missing/odd fields in the API response default to `None`. |
| V. Stable contracts | yes | No `schema_version` bump; reuses the existing `Popularity` shape. |
| VI. Bounded concurrency | yes | Unchanged: one popularity request per repo within the existing fan-out. |
| VII. Production quality | yes | New unit tests mock the network boundary; ruff/mypy/pytest stay green. |
| VIII. Decisions recorded | yes | Dispatch decision recorded below and in the README ledger. |

## 2. Technical context

- **Affected modules:** new `adapters/gitlab.py`; `pipeline.py` (provider dispatch).
- **External tools touched:** GitLab public API (`GET /api/v4/projects/:path`).
- **New dependencies:** none.

## 3. Approach

Add `adapters/gitlab.py` that mirrors `adapters/github.py`:

- A `project_path_from_url(url)` helper that recognises `gitlab.com` URLs (both
  `https://` and scp-like `git@` forms) and extracts the `owner/repo` path,
  returning `None` for non-GitLab URLs.
- A `fetch_popularity(url, *, timeout=...) -> Popularity` that URL-encodes the
  project path (`owner/repo` -> `owner%2Frepo`), calls
  `GET https://gitlab.com/api/v4/projects/<encoded-path>`, and reads
  `star_count` and `forks_count`, returning
  `Popularity(stars=..., forks=..., source="gitlab", fetched_ok=True)`.
- Every failure path (non-GitLab URL, `HTTPError` incl. rate limit, `URLError`,
  timeout, bad JSON) returns `Popularity(fetched_ok=False)` and logs a warning
  to stderr — never raises.

Dispatch: `pipeline.py` currently hardcodes `github.fetch_popularity(...)`.
Replace that single call with a small ordered **provider registry** — a list of
`(detector, fetch_popularity)` pairs — that the pipeline consults to select the
adapter whose detector matches the repo URL. If none matches, popularity stays
`Popularity(fetched_ok=False)` (e.g. local paths, unknown hosts). The GitHub
path is preserved unchanged (AC-2).

## 4. Data model / contract changes

- **Domain models (`models.py`):** none. `Popularity.source` already carries the
  provider name (currently `"github"`; now also `"gitlab"`).
- **Result-file schema:** unchanged (no `schema_version` bump).
- **CLI surface:** unchanged. `--no-popularity` already disables enrichment for
  all providers because it gates the dispatch call, not a specific adapter.
- **Exit codes:** unchanged.

## 5. Error handling & resilience

Popularity is enrichment, not a scan stage, so failures never produce a
`RepoError`. Any GitLab fetch failure (network, rate limit, unexpected payload)
degrades to `Popularity(fetched_ok=False)` and logs a warning to stderr. The
scan result and exit code are unaffected (FR-3, NFR-1, NFR-3).

## 6. Alternatives considered (trade-offs)

| Option | Pros | Cons | Verdict |
|--------|------|------|---------|
| Provider registry (host -> adapter) | open/closed; adding a 3rd provider is one entry; pipeline stays flat | slightly more structure than a single call | chosen |
| Inline `if "gitlab.com" in url:` branch in pipeline | smallest diff | pipeline grows a branch per provider; mixing dispatch with orchestration | rejected — does not scale |
| Single mega-adapter that knows all hosts | one import | violates single-responsibility; harder to test each host in isolation | rejected |

## 7. Testing strategy

- `tests/test_gitlab.py` — mock `urllib`:
  - success: gitlab URL -> stars/forks populated, `source="gitlab"` (AC-1).
  - `project_path_from_url`: gitlab URLs parse; github/local return `None`.
  - failure: `HTTPError` (incl. 429 rate limit), `URLError`, timeout, bad JSON
    each -> `fetched_ok=False` (AC-3, FR-3, FR-4).
- `tests/test_pipeline.py` — dispatch picks the right adapter by host: gitlab URL
  -> gitlab adapter, github URL -> github adapter (no regression), local path ->
  no popularity (AC-1, AC-2).

## 8. Rollout / sequencing

No migration: result-file schema is unchanged, so old reports stay valid. Build
the adapter (with tests) before wiring the dispatch, so `pipeline.py` always
calls a tested function. Update the README "Key decisions & trade-offs" ledger
and flip spec/plan status when implementation lands.
