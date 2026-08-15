# Deduplication

Goal: the same claim arriving from several places must collapse into **one claim supported by several evidence records**, and the same underlying source must never be counted twice.

Dedup runs after collection, before synthesis. It never deletes information silently: every drop is logged in the run ledger.

## Step 1 — Normalize the claim

Build a canonical form of each `claim` for comparison:

1. Unicode-fold and lowercase, strip punctuation and filler ("reportedly", "apparently"). Implemented once in `scripts/normalize.py` and imported everywhere, so "same claim" cannot mean different things in dedup, the validator and update-research. The folding is deliberately Unicode-aware: an ASCII-only pass splits "İstanbul" from "Istanbul" and "kapattı" from "kapatti", which breaks dedup precisely on multilingual runs.
2. **Entity normalization:** map aliases to one canonical name per run ("Anthropic's CLI" / "claude-code" / "Claude Code CLI" → `claude-code`). Keep the alias table in the run ledger so decisions are auditable.
3. **Number normalization:** unify magnitude notation (`7,8 Mrd`, `7.8 billion`, `~8B` → `7.8e9`), covering EN/TR/DE magnitude words and both decimal-separator conventions. Anything outside that is left alone rather than guessed at — a silently mis-scaled number is worse than an unnormalized one.
4. **Date/version normalization:** ISO dates, bare version numbers (`v2.3.0` → `2.3.0`).

## Step 2 — Match

Two claims are duplicates only if, after normalization, they assert the **same subject, same predicate, same object, same scope** and their numbers agree **within the rounding of the stated precision** ("~8B" vs "7.8B" agree; "7.8B" vs "9.4B" do not).

The semantic pass may use model judgment for phrasing variants, but the acceptance question is fixed: *would both claims verify against the same assertion?* If unsure, do not merge.

## Step 3 — Decide

| Case | Action |
|---|---|
| Same claim, same `root_id`, same quote | Drop the duplicate record. Keep the one that is primary-source, else higher tier, else earlier `retrieved_at`. Log the drop. |
| Same claim, same `root_id`, different outlets (syndication) | Keep **one** record per root (prefer the primary source). The others add no independence (constitution §5) and only add noise. Log. |
| Same claim, **different `root_id`s** | Keep all. This is corroboration: the records attach to the same finding's `evidence_ids`, and independent-root counting in engine/confidence-rules.md does the rest. |
| Nearly-same claim, numbers/polarity differ beyond rounding | **Never merge.** Route to engine/conflict-resolution.md as a candidate contradiction. |
| Same subject, different scope (v1 vs v2, US vs global, 2024 vs 2026) | Not duplicates, not contradictions. Keep as separate claims; the scope stays inside each `claim` sentence. |

## The content key (identity across runs)

`evidence_id` is unique **within a run only** — two different runs can both contain `gh-2026-0142` meaning different things. So cross-run identity (which update-research depends on for diffing) is never by id. It is by **content key**:

```
content_key = (normalized claim, root_id, normalized quote)
```

the same tuple dedup already compares on. Two records from different runs are the same evidence iff their content keys match. workflows/update-research.md dedups new evidence against a prior run on this key, and matches "the same record, re-verified" on it too.

A record whose `claim` was narrowed by shrink gets a *different* content key by construction — which is correct: a narrowed claim is genuinely different evidence about the same source, and `claim_revision` records that lineage.

## What counts as "new evidence"

The stopping condition (constitution §11: two consecutive rounds with no new evidence) and update-research's delta both depend on this, so it needs a definition rather than an intuition. A record is **new** if any of:

- **New root** — its `root_id` is not already in the pool. Always new, always meaningful (this is what independence counting cares about).
- **New claim or scope** — same root, but asserting something the pool doesn't already contain, or the same assertion at a different scope (different version, region, time period).
- **Materially changed passage** — same root and same claim, but the source now says it differently in a way that changes what it supports (a revised figure, an added qualifier, a retraction). Relevant almost only to update-research.

A record is **not** novel if it restates an existing claim from an existing root with no change in what it supports — that is corroboration-shaped noise, and counting it as new would keep a saturated run alive indefinitely.

**Novelty and freshness are two different signals**, and conflating them made two workflows contradict each other. A 2026 report restating a 2024 market figure unchanged is *not novel* (same claim, and if it relays the same origin, same root) but it *is* a freshness update — real news for a market-research run, and irrelevant to whether collection has saturated. Record both:

```yaml
evidence_delta:
  novelty: none | new-root | new-claim | new-scope | revised-passage
  freshness_update: true | false
```

- **Stopping condition** (constitution §11) counts **novelty only**. A stream of fresher restatements must not keep a saturated run running forever.
- **update-research** delta counts **novelty OR a material freshness update** — "the same figure, reconfirmed this quarter" is exactly what an update run exists to surface.
- **market-research** treats a freshness update as a delta signal in its own right, for the same reason.

## Invariants

- Dedup changes which records exist; it never edits `claim`, `quote`, or `verification_status` (narrowing claims is source-verify's job).
- A merge can only reduce record count, never independence count: independence is computed from surviving distinct **canonical** `root_id` values (engine/origin-tracing.md).
- Every drop and every alias mapping is written to `state/runs/<slug>/` ledger notes.

## Enforced by validate_run.py

Same canonical `root_id` never counted as two independent origins · no two surviving records with identical content key.
