# Scenario 1 — GitHub + Web Technical Research

**Status:** Ready to run. Not yet executed live.

## Tests

That github-research and web-research produce independently-rooted evidence for the same technical claim, and that the ladder combines them into a `confirmed` `implementation` finding when the bar is met.

## Setup

Pick a real, currently-open technical question with a checkable answer: e.g. "does library X's v-latest release support feature Y, and is there a working example." Something with both an official/docs answer and independent GitHub activity (issues, a merged PR, or a maintainer comment).

## Procedure

1. Run research-planner on the question. Expect: 1-2 sub-questions, source skills = `github-research` + `web-research` (+ `official-source-research` if the docs page is known).
2. Dispatch github-research: expect at least one record with `quality.repro.type` set honestly (`actual-run` vs `maintainer-confirmed`), `root_id: github:<owner>/<repo>`, and the quote pinned to a commit SHA rather than a branch — per skills/github-research/SKILL.md steps 2, 3 and 5.
3. Dispatch web-research: expect a record from official docs or a practitioner writeup, with a proper archive_url per references/citation-rules.md.
4. Run source-verify on both. Both should reach `verified` if the underlying claim is real and correctly quoted.
5. Synthesize one `fact` or `interpretation` finding citing both evidence ids.
6. Run `scripts/validate_run.py` against the resulting run directory.

## Expected outcome

- Both records have **different `root_id`** (`github:<owner>/<repo>` vs. an independent `org:`/`person:` root) — 2 independent roots. Note that a second GitHub artifact from the *same* repo would NOT add a root; independence for a project's own claims has to come from outside the project.
- If the implementation bar is met (tier ≤3 among the counting set + at least one record with `repro.type: actual-run`), the validator recomputes `confirmed`. If the only repro evidence is `maintainer-confirmed`, or the other side is documentation-only, `probable` is the correct and expected outcome — not a validator bug.
- `validate_run.py` exits 0 with no errors.

## What this scenario specifically exercises

engine/confidence-rules.md's implementation bar (tier ≤3 + `actual-run` repro), independence counted over `root_id` rather than URLs, engine/ranking.md's self-interest cap (irrelevant here unless one source is the vendor's own — worth picking a question where it isn't, to keep this scenario about the basic 2-root case), skills/github-research's SHA-pinning discipline.
