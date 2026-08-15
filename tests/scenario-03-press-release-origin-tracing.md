# Scenario 3 — Press Release Fan-Out → Single Root

**Status:** Ready to run. Not yet executed live.

## Tests

That news-research's origin tracing correctly collapses N outlets rewriting the same press release into 1 root — the exact failure mode the whole architecture exists to avoid (constitution rule 5).

## Setup

Pick a recent company announcement/press release that got covered by several (5+) news outlets in a short window — a funding round, a product launch, an earnings figure. Real-world, easy to find.

## Procedure

1. news-research searches and collects from at least 4-5 different outlets covering the same announcement.
2. For each hit, run engine/origin-tracing.md step 1 (detect derivativeness): check for wire bylines, "the company announced" phrasing, near-identical wording across outlets in a narrow time window.
3. Follow the chain to the root per step 2 — this should land on the company's own press release or filing. Dispatch official-source-research to fetch that root directly if it's reachable (skills/news-research/SKILL.md step 2-3 explicitly calls for this).
4. Write `root_origin` on every relayed record pointing at the same resolved root; `primary_source: false` on the relays, `true` on the official-source-research record for the root itself (if fetched directly).
5. Run engine/dedup.md — records with the same root/claim/quote collapse; records with the same root but different phrasing stay as separate evidence but count as **one root** for independence purposes.
6. Build a finding citing this evidence. Even with 5 outlets, this should be **1 independent root** unless a genuinely separate, non-derivative source (e.g., an analyst's independent estimate) also exists.
7. Run `scripts/validate_run.py`.

## Expected outcome

- All 5 outlet records share the same canonical independence identity. Whether they are written as `event:<org>:<slug>` or the official record is written as `org:<org>`, **they must collapse to one root** — `event:acme:launch` canonicalizes to `org:acme` (engine/origin-tracing.md). This is the specific thing to check: an earlier version of the validator counted the org's own press release and the outlets relaying it as two independent roots, which is the failure this scenario exists to catch.
- The finding's status caps at `probable` (single root) unless a second, genuinely independent root was also collected — this is the scenario's core assertion: **fan-out alone must never produce `confirmed`.**
- Validator's origin-independence recount (E-series checks in evidence, F108 status mismatch check) does not flag a false positive here — 5 records, 1 counted root, status matches what's written.

## What this scenario specifically exercises

engine/origin-tracing.md end-to-end (detection → chain-following → canonical root id), engine/dedup.md's syndication-collapse rule, and the validator's `roots_of()` independence counting actually working against a realistic fan-out shape rather than the synthetic 2-record cases in tests/test_validate_run.py.
