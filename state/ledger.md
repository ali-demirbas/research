# Ledger Format

This file defines the ledger format. Each run has its own ledger at `state/runs/<slug>/ledger.md`, following this structure — this file is the spec, not a log itself.

## What a run directory holds

```
state/runs/<slug>/
  run.json             # manifest: which rules and versions produced this run
  brief.md             # the plan (templates/brief.md)
  evidence.jsonl       # evidence records
  findings.jsonl       # findings
  contradictions.jsonl # contradictions
  gaps.jsonl           # gaps — machine-readable, renders into the report
  ledger.md            # this format: the human-readable "how did we get here"
```

`run.json` is required and validated. It answers the question a report cannot answer about itself six months later — *which* architecture, engine rules, validator and source skills produced this:

```json
{
  "run_id": "claude-code-bom-crash-2026-08-15",
  "workflow": "deep-research",
  "started_at": "2026-08-15T09:00:00Z",
  "completed_at": "2026-08-15T11:30:00Z",
  "architecture_version": 1,
  "engine_version": 2,
  "validator_version": "<git sha or tag>",
  "source_skills": ["github-research", "web-research", "reddit-research"],
  "summary_finding_ids": ["F-001", "F-004"]
}
```

Without it a stored report is uninterpretable the moment the rules move: the same evidence can compute a different status under a later engine version, and nothing in the run would say which one applied.

**A finished run is not mutated — this is a workflow invariant, not a technically enforced guarantee.** Later runs never rewrite an earlier one's records (workflows/update-research.md); an update produces a new run directory instead, so "what did we know, and when" stays answerable *as long as every workflow follows this*. Nothing currently hashes a finished run's files or would notice if one were hand-edited after the fact — real immutability would need that (a manifest of file hashes stamped at completion, checked on later access). Until that exists, this is a rule every workflow in this repo follows, not a property the system can prove holds.

The ledger is where everything that isn't an evidence record, a finding, or a contradiction gets written down: the plan, what got dropped and why, what searches came up empty, what the verification pass resolved. Anything referenced elsewhere in this repo as "logged to the ledger" goes here.

```markdown
# Ledger — <slug>

## Plan
<The brief — see templates/brief.md. Amendments as dated addenda below the original, never edited in place.>

## Collection rounds
<One entry per round: round number, sub-questions worked, searches run, new evidence count. This is what "2 consecutive rounds with no new evidence" (constitution rule 11) is checked against.>

### Round 1 — <date>
- Sub-question 1: N searches, N new evidence records
- Sub-question 2: N searches, N new evidence records
...

## Query relaxation log
<Every time references/query-relaxation.md's ladder ran past step 1. Query, steps attempted, which step (if any) succeeded, result count. A full-ladder exhaustion (all 4 steps, still nothing) is what feeds the Gaps section of the report — log it here even though it produced nothing.>

## Dedup log
<Every record dropped by engine/dedup.md, and why: which surviving record it duplicated, on what basis (same root+claim+quote, or syndication collapse). Also every entity/number/date alias mapping used for normalization — auditable if someone questions why two claims were treated as duplicates.>

## Origin tracing notes
<Any non-obvious root resolution: chains longer than 1 hop, roots that hit the 4-hop depth cap, unreachable roots and how their identifier was constructed (engine/origin-tracing.md's canonical id table).>

## Verification summary
<Written by source-verify at the end of its pass: counts of verified/rejected/unreachable/narrowed-by-shrink, and which records got rerouted back to origin tracing because their quote attributed the claim elsewhere.>

## Contradiction notes
<For each contradiction in contradictions.jsonl: which of the three required checks (scope/supersession/derivation, engine/conflict-resolution.md) resolved it before it needed to be recorded as open, if any did.>

## Gaps
<Sub-questions that never met their quality bar by the time the stopping condition fired. What was tried, what the last attempt found (if anything), and whether the gap is "genuinely nothing exists" vs. "access limitation" (e.g. a paywalled academic source, a platform with no scriptable search) — these read very differently in the final report and must not be conflated.>

## Red-team pass (deep-research only)
<What was targeted for refutation, what was found, and whether any finding's status changed as a result.>
```

## Rules

- Append-only within a run. Corrections are new dated entries, not edits to old ones — the ledger is itself an audit trail, so it follows the same "never silently rewrite history" principle as the evidence contract's `limitations` field.
- The ledger is not machine-validated by `scripts/validate_run.py` (which only checks evidence.jsonl/findings.jsonl/contradictions.jsonl) — it's the human-readable "how did we get here" companion to the machine-checked JSONL files.
