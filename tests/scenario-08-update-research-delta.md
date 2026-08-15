# Scenario 8 — update-research Produces Only the Delta

**Status:** Ready to run. Not yet executed live.

## Tests

That workflows/update-research.md actually produces a delta report — not a full re-run dressed up as an update, and not a report that silently drops something that genuinely changed.

## Setup

1. Run any prior scenario (scenario 1 is a good base — a technical claim) to produce a real prior run at `state/runs/<old-slug>/`.
2. Let some real time pass, or pick a question where you know something changed since the prior run (a new release shipped, a price changed, a thread got new replies) — or simulate it by manually editing one evidence record's underlying claim to no longer match its source (simulates "this went stale").

## Procedure

1. Invoke workflows/update-research.md with `<old-slug>` as input.
2. Confirm research-planner reuses the prior run's sub-questions/source-skill assignments rather than re-decomposing from scratch (step: "Re-plan, don't re-invent").
3. Confirm collection scope follows priority order: short-freshness-class sub-questions re-run automatically, explicitly-named sub-questions re-run, everything else gets only a light spot-check — not a full re-collection across the board.
4. Confirm new evidence dedups against the **prior run's** evidence.jsonl (engine/dedup.md), not just within this round.
5. Confirm a sample of the prior run's already-verified evidence gets re-verified (not just newly collected evidence) — this is what catches a source going dead/stale/revised since the last run.
6. Compare `findings.jsonl` old vs. new (both validator-recomputed, not eyeballed) and confirm the delta report shows:
   - Any status changes
   - Any new findings
   - Any findings whose evidence flipped verification status on re-check
   - New/newly-resolved contradictions
   - An explicit "unchanged" one-liner for everything else — NOT a full re-statement of unchanged sections.

## Expected outcome (this is the actual pass/fail bar)

- If nothing genuinely changed: delta report is short — mostly "unchanged" lines, no full re-print of the prior report's content.
- If the simulated change (stale evidence) was introduced: the delta report surfaces exactly that finding as changed, with the flipped evidence and why, and does NOT bury it inside an otherwise-unchanged-looking report.
- The new run's own `findings.jsonl` still contains the full current state (so `validate_run.py` runs clean against it as a normal run) — the delta report is a presentation layer on top, not a different data model.

## What this scenario specifically exercises

workflows/update-research.md's re-verify-old-evidence-too step (the part most "just diff the new stuff" implementations skip, and the part most likely to actually catch real staleness), and the discipline of NOT re-printing unchanged content — the actual test of "is this a delta or a fresh report with extra steps."
