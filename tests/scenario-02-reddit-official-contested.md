# Scenario 2 — Reddit vs. Official Source Contradiction

**Status:** Ready to run. Not yet executed live.

## Tests

The full pipeline path for a genuine contradiction: reddit-research and official-source-research disagreeing, source-verify confirming both sides independently, the synthesizer building `contradictions.jsonl` correctly, and the finding landing on `contested` with a non-empty qualifier — end-to-end, not just the validator's structural check (that part is covered separately by scenario 7 / test_validate_run.py).

## Setup

Find a real case where an official changelog/announcement says something is fixed/resolved/true, and Reddit discussion (ideally recent, ideally more than one thread) says otherwise. Bug-still-happens-after-the-fix-shipped is the classic shape.

## Procedure

1. official-source-research collects the official claim (e.g., "fixed in version X.Y.Z").
2. reddit-research collects the contradicting user reports — apply the query-pattern table in skills/reddit-research/SKILL.md, and make sure at least 2 independent threads/communities are checked, not just one (a single thread is one root, not corroboration — engine/origin-tracing.md).
3. source-verify both sides. Both should reach `verified` if genuinely well-quoted.
4. Run engine/conflict-resolution.md's three checks (scope, supersession, derivation) before recording a contradiction:
   - Scope: same version being discussed on both sides? If Reddit users are on an older version, this isn't a contradiction, it's two separate claims — the scenario should be set up so scope genuinely matches.
   - Supersession: is the Reddit evidence dated before or after the official fix shipped? Only post-fix reports count as contradicting.
   - Derivation: make sure the Reddit reports aren't just relaying the same official statement misread.
5. If all three checks pass and it's genuinely still-open, write it to `contradictions.jsonl` with `checks_done: [scope, supersession, derivation]`, `resolution: open`.
6. Build the finding: `contradictions: [C-id]`, non-empty `qualifier`.
7. Run `scripts/validate_run.py`.

## Expected outcome

- `contradictions.jsonl` has one entry, all three checks marked done.
- The finding's status recomputes to `contested` (both sides verified, contradiction open).
- The finding's `qualifier` is non-empty and actually states both positions, not just filled with a placeholder (the validator only checks presence — a human/reviewer should still confirm the qualifier says something real).
- Validator exits 0.

## What this scenario specifically exercises

The full collection→verify→conflict-resolution→synthesis chain for a contradiction, not just the validator's isolated status computation. Confirms reddit-research's independence counting (2 threads, not 1) actually feeds correctly into the contest.
