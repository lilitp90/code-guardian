# Spec: <FEATURE NAME>

> The **what** and **why**. No technology choices, no code, no file names.
> Describe behaviour an operator/user can observe. Mark every unknown with
> `[NEEDS CLARIFICATION: question]` rather than guessing.

- **Spec ID:** <NNN-short-slug>
- **Status:** Draft | Clarified | Planned | Implemented
- **Created:** <YYYY-MM-DD>
- **Owner:** <name>

## 1. Summary

<2-4 sentences: what this feature is and the problem it solves.>

## 2. Motivation / why

<Why now? Which constitution principle or brief requirement does it serve?
What breaks or stays painful if we don't do it?>

## 3. User scenarios (acceptance criteria)

Write each as Given / When / Then so it is directly testable.

- **AC-1** — Given <context>, when <action>, then <observable outcome>.
- **AC-2** — Given <context>, when <action>, then <observable outcome>.
- **AC-3 (failure path)** — Given <bad input>, when <action>, then <graceful
  outcome> (fail-soft per Constitution III).

## 4. Functional requirements

Each requirement is atomic and testable.

- **FR-1** — The system MUST <capability>.
- **FR-2** — The system MUST <capability>.
- **FR-3** — The system SHOULD <capability> (and the trade-off if it doesn't).

## 5. Non-functional requirements

- **NFR-1 (resilience)** — <behaviour under failure>.
- **NFR-2 (performance)** — <expected scale / latency / concurrency limits>.
- **NFR-3 (operability)** — <logging / exit codes / output contract>.

## 6. Out of scope

- <Explicitly not doing X (and why), to bound the work.>

## 7. Open questions

- `[NEEDS CLARIFICATION: ...]`

## 8. Review checklist

- [ ] No implementation detail leaked into this spec (no stack/files/APIs).
- [ ] Every requirement is testable.
- [ ] At least one failure-path acceptance criterion exists.
- [ ] All `[NEEDS CLARIFICATION]` markers resolved before planning.
- [ ] Consistent with the Constitution (no principle silently violated).
