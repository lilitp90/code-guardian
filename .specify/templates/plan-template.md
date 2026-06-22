# Plan: <FEATURE NAME>

> The **how**. Derived from the approved spec. This is where engineering
> judgment and trade-offs are recorded. Do not introduce requirements here that
> aren't in the spec — change the spec instead.

- **Spec ID:** <NNN-short-slug>  (see `spec.md` in this folder)
- **Status:** Draft | Approved | Implemented
- **Created:** <YYYY-MM-DD>

## 1. Constitution check

Confirm this plan complies with each principle, or justify an exception.

| Principle | Complies? | Note / justified exception |
|-----------|-----------|----------------------------|
| I. Trivy is the engine | yes/no | |
| II. Minimal dependencies | yes/no | (any new dep MUST be justified here) |
| III. Fail-soft per repo | yes/no | |
| IV. Tolerant parsing | yes/no | |
| V. Stable contracts | yes/no | (schema/exit-code/stdout-stderr impact?) |
| VI. Bounded concurrency | yes/no | |
| VII. Production quality | yes/no | |
| VIII. Decisions recorded | yes/no | |

## 2. Technical context

- **Affected modules:** <e.g. adapters/trivy.py, core/parser.py>
- **External tools touched:** <trivy / git / dot / GitHub API>
- **New dependencies:** none  (if not none, justify against Principle II)

## 3. Approach

<The chosen design in prose. How data flows; where the new logic lives; how it
reuses existing seams (adapter / parser / analyzer / report).>

## 4. Data model / contract changes

- **Domain models (`models.py`):** <new/changed fields>
- **Result-file schema:** <unchanged | bump `schema_version` to N because ...>
- **CLI surface:** <new flags, defaults, help text>
- **Exit codes:** <unchanged | ...>

## 5. Error handling & resilience

<Which new failure modes exist; how each maps to a `RepoError` stage or a
graceful degradation; what must never abort the run.>

## 6. Alternatives considered (trade-offs)

| Option | Pros | Cons | Verdict |
|--------|------|------|---------|
| <chosen> | | | chosen |
| <alt A> | | | rejected because ... |

## 7. Testing strategy

- <Unit tests and the boundary each mocks (subprocess/network).>
- <Which acceptance criteria from the spec map to which tests.>

## 8. Rollout / sequencing

<Any ordering constraints, migration of result files, docs to update.>
