# Scenario 6 — Overclaim → Shrink → Re-verify

**Status:** Ready to run. Not yet executed live.

## Tests

The shrink-not-discard path (constitution rule 6): a claim broader than what its quote actually supports gets narrowed and re-verified, rather than rejected outright or left overclaiming.

## Setup

Deliberately construct or find a real case where a source skill's first-pass claim overstates its own quote — e.g., a global figure claimed from evidence that's actually segment-specific, or an absolute claim from evidence that's actually conditional/qualified. This is easiest to construct on purpose (write a claim slightly broader than the quote supports) to test the mechanism precisely, then confirm it also happens naturally when a source skill over-generalizes during real collection.

## Procedure

1. Collect a record where `claim` says more than `evidence.quote` supports — e.g. `claim: "Revenue grew 40% globally"`, `quote: "...enterprise segment revenue grew 40% year over year..."`.
2. source-verify runs check (a) — quote exists verbatim → passes.
3. Check (b) — semantic support — finds **partial** support: the passage supports "enterprise segment" growth, not "globally".
4. Apply source-verify/SKILL.md's shrink procedure exactly:
   - Rewrite `claim` to `"Enterprise segment revenue grew 40% year over year"`.
   - Append to `limitations`: `"claim narrowed from: Revenue grew 40% globally"`.
   - **Increment `claim_revision`** (1 → 2).
   - Re-run check (b) against the new claim → should now pass.
   - Set `verification_status: verified`.
5. Confirm the record was never deleted or set to `rejected` at any point in this process.
6. If this record was already cited by a finding under its original (broader) claim, re-synthesize that finding against the narrowed claim and record the acknowledgment (`acknowledged_revisions: {"<evidence_id>": 2}`). Log the narrowing in the ledger too.
7. Run `scripts/validate_run.py`.

## Expected outcome

- The record ends as `verified`, with a materially different (narrower) `claim` than it started with, and a `limitations` entry showing the original claim text.
- No record is dropped from `evidence.jsonl` in this process — shrink only rewrites `claim` and appends to `limitations`, per engine/evidence-contract.md's field rules.
- **A finding citing the narrowed record fails validation (F113) until it carries a current `acknowledged_revisions` entry.** This is the enforcement point: the validator cannot semantically compare a finding's sentence to a narrowed claim, so it instead refuses to pass a run where a narrowing was never acknowledged. Confirm both halves — that the un-acknowledged version fails, and that adding the acknowledgment (after actually re-examining the statement) passes.
- Validator exits 0 once the acknowledgment is in place and the finding's statement genuinely matches the narrowed claim (the second half is human/synthesizer judgment; the validator only guarantees the question was asked).

## What this scenario specifically exercises

The one rule most competitor skills get wrong or skip entirely (per the recon in research-intelligence-recon-2026-08-15.md — nobody else has a shrink mechanism, they either accept overclaims uncritically or discard the evidence). Confirms it's actually implementable as written, not just documented aspiration.
