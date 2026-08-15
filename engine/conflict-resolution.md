# Conflict Resolution

A **material contradiction** exists when two pieces of evidence cannot both be true at their claimed scope: opposite polarity, numbers apart beyond stated-precision rounding, or incompatible dates/versions for the same subject.

## Three different activities, deliberately separated

Constitution §9 says contradiction handling is structural. That applies to **validation**, not to the whole pipeline — and the distinction matters:

- **Detection is model-assisted.** Noticing that two passages conflict requires reading them. No rule engine finds contradictions; the synthesizer does, during dedup and synthesis.
- **Resolution is rule-governed.** Once detected, whether it survives as a contradiction is decided by the three mandatory checks below, not by judgment.
- **Validation is structural.** `scripts/validate_run.py` never asks "do these conflict?" It checks that recorded contradictions are well-formed, that the required checks were run, that links are consistent both ways, and that affected findings carry a qualifier. It never inspects the *phrasing* of that qualifier (constitution §9 forbids NLP conditionality checks).

## What is NOT a contradiction

| Situation | Treatment |
|---|---|
| Different scopes (v1 vs v2, US vs global, 2024 vs 2026) | Two separate claims. Scope lives inside each `claim`. |
| Opinion vs opinion | Consensus spread, measured per engine/ranking.md, not conflict. |
| Same root, older vs newer statement | **Supersession:** newer wins; the older record gets a `limitations` note and opens no contradiction. |
| Derivative garbles its root (blog misreads paper) | **Verification failure, not conflict:** origin tracing surfaces the root; the derivative fails the semantic check and is `rejected`. |

## Procedure

1. **Detect** during dedup/synthesis: same normalized subject+predicate, incompatible object/magnitude.
2. **Try to dissolve it** (collection-time work, network allowed):
   - *Scope check* — truly the same thing? If not, split claims and stop.
   - *Supersession check* — same root, different dates? Newer wins, stop.
   - *Derivation check* — is one side a relay that distorted the other? Re-run origin tracing; the distorted record fails verify, stop.
3. **Record** what survives in `state/runs/<slug>/contradictions.jsonl`:

```yaml
c_id: C-002
subject: "claude-code v2.3 startup crash frequency"
side_a: { evidence_ids: [of-2026-0003], summary: "Official changelog: fixed in 2.3.1" }
side_b: { evidence_ids: [rd-2026-0044, gh-2026-0161], summary: "Users still reproduce it on 2.3.1" }
checks_done: [scope, supersession, derivation]
affects_findings: [F-001]     # declared link — see below
resolution: open              # open|resolved
resolution_note: ""
```

`checks_done` must list all three checks before a contradiction may be recorded as `open`.

## Linking contradictions to findings

The link is **declared on both sides and checked both ways**: the contradiction lists `affects_findings`, and each of those findings lists the `c_id` in its `contradictions` field. A mismatch in either direction is a validation error.

Declaration is required because evidence overlap alone is not a reliable signal. Two findings can share an evidence record while a contradiction bears on only one of them — a dispute about pricing does not make a finding about architecture contested just because both cite the same product page. Inferring the link from evidence intersection produced exactly that false positive, so the validator now treats intersection as a **warning** ("this finding shares evidence with an open contradiction but doesn't list it — intended?") rather than an error, while the declared link carries the actual meaning.

## Effect on findings

- A finding listing an **open** contradiction must carry a non-empty `qualifier` (structural check only).
- Status: the finding is `contested` iff both sides of the open contradiction hold **verified** evidence. If one side never verifies, there is no contest — the finding proceeds on the verified side, counterclaim noted.
- `resolved` contradictions never block `confirmed` but stay on record.

## Tier does not auto-win

A higher-tier source does not erase lower-tier verified evidence. Genuine independent disagreement stays `contested`, and the qualifier states both positions. Evidence disappears only by failing verification, never by losing a tier comparison.

## Enforced by validate_run.py

`c_id` unique · referenced evidence exists · `checks_done` complete for open contradictions · `affects_findings` ↔ finding `contradictions` two-way consistency · findings referencing a C-id have non-empty `qualifier` · `contested` status matches "verified on both sides" recomputation · evidence-overlap-without-declared-link surfaces as a warning.
