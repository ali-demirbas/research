# Update Research

**Use when:** re-checking a question already researched in a prior run — "is this still true", "what's changed since we last looked at this". Input is a prior run's slug, not a fresh question.

This is the workflow acceptance test 8 checks: **the output must be only the delta, not a fresh full report.**

## Prior runs are never mutated (workflow invariant)

A finished run is a dated snapshot of what was true and checkable at that time. **Never mutate it.** Re-verification during an update writes new records in the *new* run; it does not reach back and change the old run's `verification_status`, `freshness.state`, or anything else. Rewriting a prior run destroys the one thing the audit trail exists for — if last quarter's report said `confirmed` and today's says `contested`, both must remain readable as they were, or "what did we know and when" becomes unanswerable.

This is a rule this workflow follows, not one `validate_run.py` currently enforces — nothing hashes a completed run to detect later edits (see state/ledger.md). Treat it with the same discipline as any other locked rule regardless.

## Parameters

- **Input:** the prior run's `state/runs/<old-slug>/` — its plan (sub-questions, source skills used), its `evidence.jsonl`, its `findings.jsonl`.
- **Re-plan, don't re-invent:** research-planner reuses the prior run's sub-questions and source-skill assignments as the starting plan. Only add a new sub-question if the update request explicitly asks about something the prior run didn't cover — that's scope creep into a new run, log it as a plan revision.
- **Collection scope, in priority order:**
  1. Re-run every sub-question whose evidence includes a freshness class with a short `max_age_days` (pricing, product-availability, security-advisory — see engine/freshness-rules.yaml) even if nothing else prompts it, since those are the ones most likely to have quietly gone stale.
  2. Re-run any sub-question the update request specifically names.
  3. Spot-check the rest with a light pass (1-2 searches) rather than a full re-collection — the point is detecting change, not repeating the original run's full budget everywhere.
- **Cross-run identity is by content key, never by `evidence_id`.** Ids are unique within a run only — both runs can contain `gh-2026-0142` meaning different things. Matching between runs uses the content key defined in engine/dedup.md: `(normalized claim, root_id, normalized quote)`. Every comparison below — dedup, "same record re-verified", "this one changed" — runs on that key.
- **New evidence dedup:** every newly collected record runs through engine/dedup.md against the **prior run's evidence.jsonl**, not just against this round's new records. A record whose content key already exists in the prior run is not *novel* — but it may still be a **freshness update** (the same figure reconfirmed by a newer source), which this workflow does count as delta even though the stopping condition does not. See engine/dedup.md's novelty-vs-freshness split.
- **Re-verify prior evidence too, not just new evidence:** run source-verify against a sample of the prior run's already-`verified` records for sub-questions in scope (priority order above) — a URL that was live and correct at the time can go dead, get edited, or (for `official`/`news` sources) get silently revised. A flip from `verified` to `rejected`/`unreachable` on re-check is itself a delta item.
- **Prior `unreachable` evidence is a re-acquisition candidate**, not a settled dead end: if the claim it was collected for is still load-bearing, try again (the live URL may be back, or an archive snapshot may exist now that didn't before). If it's still unreachable and the claim still matters, that's a gap worth restating rather than quietly inheriting.

## What counts as delta (the only things that appear in output)

- **New evidence records** that survived dedup against the prior run (novel), plus **freshness updates** — an unchanged claim reconfirmed by a newer source is exactly what an update run exists to surface.
- **Findings whose `status` changed** between the prior run's `findings.jsonl` and this run's recomputed status (validator-computed both times — compare the two outputs directly, don't eyeball it).
- **New findings** not present in the prior run (built from new evidence, or from a newly-resolved contradiction).
- **Findings that flipped verification underneath them** — a fact whose evidence just got rejected on re-check, even if no new evidence was found to replace it.
- **New or newly-resolved contradictions.**

## What does NOT appear in output

- Findings whose status is unchanged and whose evidence is unchanged — these are silently confirmed-current, not re-printed.
- A full re-statement of the prior report. If nothing changed for a sub-question, the delta output says so in one line ("no change since <prior date>"), not a repeated paragraph.

## Output

A delta report: what's new, what changed status and why (which evidence flipped), what's newly contradicted or newly resolved, and an explicit "unchanged" list (sub-question → one-line confirmation, not full re-justification). The full current state still lives in the new run's `findings.jsonl`/`evidence.jsonl` for anyone who wants it — the delta report is the human-facing summary layer on top.
