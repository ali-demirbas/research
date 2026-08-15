# Confidence Rules

Finding `status` is **computed, never chosen** (constitution §3). The synthesizer applies this ladder mechanically to fill the field; `scripts/validate_run.py` recomputes it offline and fails the run on any mismatch. Four statuses, defined by structure — no numeric scores, deliberately.

## Inputs (all offline)

- evidence.jsonl: `verification_status`, `provenance.root_id`, `quality.{tier,purpose,repro,engagement,freshness}`
- contradictions.jsonl: open/resolved, side evidence ids, `affects_findings`
- findings.jsonl: `claim_class`, `evidence_ids`, `derived_from`

Definitions:

- **verified set** = cited evidence with `verification_status: verified`. `rejected` never counts; `unreachable`/`pending` count as unverified.
- **counting set** = verified set, minus records excluded by freshness (`exclude_from_confirmed` per engine/freshness-rules.yaml), minus records whose `purpose` is incompatible with the finding's `claim_class`, minus records whose `quality.source_status` is `retracted`/`superseded`/`removed`.
- **independent roots** = number of distinct **canonical** `provenance.root_id` values in the counting set. Canonicalization collapses `event:<entity>:<slug>` into `org:<entity>` (engine/origin-tracing.md), so a press release and the outlets relaying it count once.
- **open contest** = an open contradiction listed by the finding whose **both** sides contain verified evidence.

## The ladder — findings with direct evidence

Evaluate top-down; first match wins:

1. **contested** — the finding has an open contest.
2. **confirmed** — no open contest, AND the counting set has **≥2 independent roots**, AND the claim-class bar below holds.
3. **probable** — no open contest, AND the verified set is non-empty, but roots = 1 or the bar is only partially met.
4. **insufficient** — the verified set is empty.

## The claim-class bar (constitution §4)

Keyed by the finding's declared `claim_class`, never by a majority vote among evidence purposes.

| `claim_class` | Bar for `confirmed` |
|---|---|
| **fact** | ≥1 record in the counting set at **tier ≤2** |
| **implementation** | ≥2 independent roots among **tier ≤3** records, and ≥1 record with `quality.repro.type == "actual-run"`. A `maintainer-confirmed` repro is real evidence but is not a reproduction — it does not satisfy this bar on its own. |
| **community-signal** | Tier is not decisive. Needs **spread** — ≥2 independent roots **and** ≥2 distinct `quality.engagement.community` values — **and volume**: summed `quality.engagement.primary` ≥ the configured minimum (default 100). Two threads in one subreddit are not spread. |
| **opinion** | **No `confirmed` exists.** An opinion claim caps at `probable` and is rendered as a consensus statement ("k of n sampled sources with standing hold X"), never as an established fact. |

**Self-interest cap (all classes):** the counting set must contain ≥1 record with `self_referential: false`. A vendor's own claim about its own product, however tier-1 the page, cannot reach `confirmed` alone.

**On the community-signal volume threshold:** 100 total engagement is a starting default, not a discovered truth. It is a constant in `scripts/validate_run.py` precisely so it is visible and tunable — a threshold that makes sense for a niche technical subreddit is wrong for a mass-market product, and the right number should be set per research context rather than inherited silently.

## Derived findings (`interpretation`, `recommendation`)

- **Basis** = direct evidence (per the ladder) plus every finding in `derived_from`.
- Status = **minimum** across the basis, ordered `confirmed > probable > contested > insufficient`.
- **recommendation gate (constitution §7):** the transitive `derived_from` closure must contain ≥1 `fact` finding with status `confirmed` or `probable`. Recommendations carry no direct evidence (engine/synthesis-contract.md).

The minimum rule is deliberately conservative: a recommendation resting on one contested input reports as contested even if the contested part is peripheral to the advice. Understating confidence is a safe failure here; overstating is the failure this engine exists to prevent. Finer-grained dependency roles (marking *which part* of a statement rests on which finding) would relax this — deliberately deferred, not overlooked.

## Edge rules

| Situation | Ruling |
|---|---|
| Contradiction where only one side ever verifies | Not a contest. Proceeds on the verified side; counterclaim noted in qualifier/limitations. |
| Contradiction resolved (supersession/scope/derivation) | Does not block `confirmed`; stays on record. |
| All verified evidence is stale (`exclude_from_confirmed`) | Cap at `probable`, staleness noted in `limitations`. |
| Two verified records, same `root_id` | Roots = 1 → `probable`. |
| Cited evidence was narrowed by shrink | Status computes normally, but the finding must carry a current `acknowledged_revisions` entry or validation fails outright (engine/synthesis-contract.md). |
| Zero evidence, non-empty `derived_from` | Legal for derived types; status from basis minimum. |

## Worked examples

1. **F (claim_class: implementation): "Library X v3 dropped Python 3.8 support."** Verified: official changelog + a maintainer's comment in the project's own repo. Both are the project speaking, so both take `root_id: github:libx/libx` — 1 root → **probable**, whatever the repro evidence says.

   *(This is where the collector's judgment matters and the validator cannot second-guess it: had the maintainer comment been assigned `person:maintainer`, it would have counted as a second root. origin-tracing.md's rule is that the deciding question is *who is speaking*, not where — and when in doubt, collapse.)*

2. Same finding, plus a verified CI failure report from an unaffiliated user (`root_id: person:jsmith`, `repro.type: actual-run`), no contradictions → 3 roots, tier ≤3 satisfied, actual-run present, non-self-referential record present → **confirmed**.

3. **F (claim_class: fact): "Company X's FY2026 revenue was $10B."** Verified: SEC filing (tier 1, `purpose: fact`) + two Reddit threads (`purpose: community-signal`). The Reddit records are **purpose-incompatible with a fact claim** and drop out of the counting set. Roots = 1 → **probable**. *(Before `claim_class` existed, the majority-purpose heuristic graded this against the community-signal bar and wrongly returned `confirmed` — the exact inflation this field prevents.)*

4. **R: "Pin the CLI to 2.2.x until 2.3.2 lands."** `derived_from` → {a contested finding, a confirmed fact}. Closure contains a confirmed fact → gate passes; status = min(contested, confirmed) = **contested**; carries the qualifier.

## Enforced by validate_run.py

Status recomputed per finding and compared · claim-class bar applied from the declared `claim_class` · purpose compatibility filtering · eligibility (`source_status`) exclusions · independence counted over canonical `root_id` · repro type and structure checked · engagement volume + community spread · recommendation gate · opinion ban · freshness exclusions · contest recomputation. All offline (constitution §8).

## What this validator cannot prove

Stated plainly, because a guarantee nobody wrote down is a guarantee someone will assume:

`validate_run.py` proves **structural** provenance and eligibility — that cited evidence exists and verified, that independence was counted correctly, that a claim class met its bar, that narrowings were acknowledged. It cannot prove that a finding's **sentence** stays inside the scope of the evidence it cites. A synthesizer that writes "revenue grew 40% globally" while citing evidence whose claim reads "enterprise revenue grew 40%" produces a run that passes every check here.

Evidence-level semantics are guarded by skills/source-verify (quote-in-context against the claim). Finding-level semantics remain a synthesis-time responsibility. That is the one link in the chain the machine does not close, and it is deliberate rather than overlooked: closing it needs a semantic judge, which belongs in a later version, not smuggled into an offline deterministic validator.
