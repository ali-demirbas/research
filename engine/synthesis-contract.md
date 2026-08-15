# Synthesis Contract

One finding = **one sentence the final report is allowed to contain**.
The synthesizer writes findings to `state/runs/<slug>/findings.jsonl` (one JSON object per line).
The report is rendered from this file (constitution §10).

**Layer rule (constitution §2):** every finding is anchored to evidence or to other findings.

## Record schema

```yaml
finding_id: F-014
type: fact                       # fact|interpretation|recommendation — the sentence's ROLE
claim_class: implementation      # fact|implementation|community-signal|opinion — the EVIDENCE STANDARD
statement: "claude-code v2.3 has a startup crash triggered by BOM-prefixed config files."
evidence_ids: [gh-2026-0142, web-2026-0007]
acknowledged_revisions: {}       # {evidence_id: claim_revision} for any cited record revised by shrink
derived_from: []                 # finding ids this one builds on
status: null                     # computed, never chosen
contradictions: []               # open contradiction ids (C-###) that actually bear on this finding
qualifier: ""                    # REQUIRED non-empty when contradictions is non-empty
```

## `type` vs `claim_class` — two different axes

This distinction is load-bearing. Collapsing them lets a finding be graded against the wrong evidence standard.

- **`type`** is what the sentence *does* in the report: states a fact, interprets, or recommends.
- **`claim_class`** is what kind of assertion it makes, and therefore **which quality bar applies** (engine/ranking.md's bar matrix, constitution §4).

The claim class is a property of the **finding**, declared by the synthesizer. It is never inferred from a majority vote among the evidence's `purpose` values — a fact claim supported by one filing and two Reddit threads is still a fact claim held to the fact bar, not a community-signal claim held to a volume bar.

Legal combinations:

| `type` | `claim_class` | Example |
|---|---|---|
| fact | fact | "Revenue was $10B in FY2026." |
| fact | implementation | "Library X supports async batching as of v3.2." |
| fact | community-signal | "Offline mode is the most-requested feature across the community." |
| fact | opinion | "Most surveyed practitioners prefer X over Y." — a *fact about the sample*, rendered as a consensus statement, never as "X is better" |
| interpretation | any | Meaning drawn from facts |
| recommendation | any | Action proposal |

**Evidence-purpose compatibility.** Only evidence whose `purpose` is compatible with the finding's `claim_class` counts toward its bar:

| `claim_class` | counts `purpose` |
|---|---|
| fact | `fact`, `implementation` |
| implementation | `implementation`, `fact` |
| community-signal | `community-signal` |
| opinion | `opinion`, `community-signal` |

Incompatible evidence may still be cited for context, but it does not count toward reaching `confirmed`. And `purpose: opinion` evidence never counts toward a `claim_class: fact` finding at all (constitution §4, hard ban).

## Field rules

| Field | Rules |
|---|---|
| `finding_id` | `F-` + zero-padded number, unique within the run. |
| `type` | `fact`/`interpretation`/`recommendation`. |
| `claim_class` | `fact`/`implementation`/`community-signal`/`opinion`. Required on every finding. |
| `statement` | One sentence, self-contained, carrying its own scope. |
| `evidence_ids` | Every id must exist and be `verified`. `rejected` evidence may never be cited. **Forbidden on `recommendation` findings** — see below. |
| `acknowledged_revisions` | For every cited evidence record with `claim_revision > 1`, this map must contain that record's id with its current revision. This is how the synthesizer proves it re-examined a finding after its evidence was narrowed by shrink (constitution §6). A stale or missing acknowledgment fails validation. |
| `derived_from` | Finding ids only. Acyclic, fully resolvable. |
| `status` | **Computed by the ladder in engine/confidence-rules.md.** `scripts/validate_run.py` recomputes and fails the run on mismatch (constitution §3). |
| `contradictions` | Ids from `contradictions.jsonl`. Must match that contradiction's `affects_findings` list — the link is declared on both sides and checked both ways (engine/conflict-resolution.md). |
| `qualifier` | One sentence stating scope and what disputes it. Structurally required when `contradictions` is non-empty; presence only is checked, never phrasing (constitution §9). |

## Rules per type

| | `evidence_ids` | `derived_from` | Extra |
|---|---|---|---|
| `fact` | **≥1, all verified** | optional | Statement must not exceed the scope of its evidence. |
| `interpretation` | optional | ≥1 unless it cites evidence directly | Rendered as interpretation, never as fact. |
| `recommendation` | **forbidden** | required | A recommendation is an inference, never something a source states on our behalf. If a source recommends something, that is a `fact`/`opinion` finding about what they recommend; our recommendation then derives from it. The transitive `derived_from` closure must contain **≥1 `fact` finding** with `confirmed` or `probable` status (constitution §7). |

**Orphan rule:** `evidence_ids` and `derived_from` cannot both be empty.

**Gap rule (constitution §7):** a recommendation motivated by *missing* evidence goes to the report's **gaps** section — written as a record in `gaps.jsonl`, not as a finding. Gaps render into the report, so they are data like everything else the report renders (constitution §10); the ledger keeps the human-readable narrative alongside.

## Report summary

The report's summary section is not free prose (constitution §10). It is declared as a selection of existing findings, in the run manifest (`state/runs/<slug>/run.json`):

```yaml
summary_finding_ids: [F-001, F-003, F-008]
```

The renderer composes the summary from those findings' statements — it never writes a sentence that isn't already a finding. The validator checks every id resolves, so a summary cannot silently render empty.

## Report sections fed by this file

- **findings** — `fact` + `interpretation` records, grouped by status.
- **consensus** — findings whose evidence spans ≥2 independent `root_id`s with no open contradiction.
- **contradictions** — every `contested` finding with both sides and its qualifier.
- **recommendations** — `recommendation` records with their fact chain.
- **gaps** — from `gaps.jsonl`: each with a `kind` (`no-evidence-exists` / `access-limited` / `bar-not-met` / `out-of-scope`) and the `attempts` behind it. "Nobody has published this" and "it exists behind a login" are different findings and must not render identically.

## Enforced by validate_run.py

Unique `finding_id` · `claim_class` present and legal · cited evidence exists and is verified · purpose/claim_class compatibility · fact→≥1 evidence id · recommendation→no evidence_ids, ≥1 verified fact in closure · `acknowledged_revisions` complete and current · derived_from resolvable + acyclic · status recomputed and compared · orphan rule · contradictions↔qualifier pairing · contradictions↔affects_findings two-way consistency · opinion→confirmed-fact ban.
