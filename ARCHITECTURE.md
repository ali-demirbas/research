# Architecture — Locked (2026-08-15)

The rules below were locked by Ali on 2026-08-15 and are referenced throughout this repo as "constitution rule N". **Architecture is locked — no redesign.** If a rule looks clearly wrong, stop and say so; do not silently change it.

This file exists so those references resolve to real text instead of a conversation nobody can re-read. It is a record of decisions already made, not a place to make new ones.

## What this is

A research infrastructure made of source-expert sub-skills + an evidence engine + auditable synthesis. Market context: generic "research" skills are saturated (the largest has 300K+ installs). The differentiator is a verifiable evidence chain — no competitor has one. Designed to be callable by other skills as a research backend; output must be both human-readable and machine-readable.

## The 13 locked rules

1. **Source skill produces evidence, never conclusions.**
2. Every synthesizer sentence is bound to an `evidence_id`/finding. Model knowledge is free during planning and interpretation; as unattributed evidence it is FORBIDDEN.
3. Status is never assigned by the model — the validator computes it from the ladder:
   - `confirmed` = verified + ≥2 independent ROOT origins + the quality bar matching the claim type + no unresolved material contradiction
   - `probable` = verified + a single root (or the bar partially met), no contradiction
   - `contested` = both sides carry verified evidence in an unresolved contradiction
   - `insufficient` = only unverified evidence exists
4. The quality bar depends on claim type: fact → at least one root at tier ≤2; implementation → tier ≤3 + repro evidence; community-signal → volume + spread (tier is not decisive); opinion → NEVER becomes a confirmed fact, it measures consensus.
5. Origin tracing: 10 news articles derived from the same press release = 1 source.
6. Verify has two checks: (a) does the passage exist verbatim at the URL/archive — mechanical; (b) does it, in context, support the claim — semantic. Partial → the claim is SHRUNK to what the evidence supports and re-verified (never discarded). If the passage itself relays another source, it goes back to origin-tracing.
7. A recommendation's `derived_from` closure requires ≥1 verified fact. A recommendation cannot be born from an evidence gap — that goes to the report's gaps section instead.
8. The validator is OFFLINE-deterministic: network checks (archive liveness) happen at collection/verify time, NEVER in the validator.
9. Contradiction auditing is structural: it checks whether the `qualifier` field is filled, not whether the sentence "was written conditionally" — that is NOT checked with NLP.
10. The report is not free text: `findings.jsonl` → renderer → report.
11. deep-research stopping condition: 2 consecutive rounds with no new evidence = saturated. Before synthesis, a red-team round: queries designed to REFUTE the main findings.
12. Every source skill declares its fallback chain (what happens if the primary tool returns empty).
13. TR/MENA is deliberately out of v1 — added later via a source file, without changing the architecture.

## Layer separation (why the file tree looks like this)

```
skills/                        → collect evidence only (rule 1); every SKILL.md here is
                                  independently plugin-discoverable — nothing outside this
                                  directory is (Claude Code's plugin scan is skills/-only)
  research-intelligence/       → the orchestrator (Planner → Router → Synthesizer);
                                  lives HERE, not at repo root, precisely so plugin install
                                  actually surfaces it — a repo-root SKILL.md is invisible
                                  to plugin discovery
  research-planner/            → decomposes the question, sets budget + stopping condition
  <source>-research/           → one skill per source type, each independently triggerable
  source-verify/                → mandatory station; the only place verification_status changes
engine/                        → contracts + rules the validator enforces (rules 2-9)
scripts/validate_run.py        → offline, deterministic, recomputes status and fails the run
                                  on mismatch; --write persists computed status back to disk
scripts/render_report.py       → the actual implementation of rule 10 — reads findings.jsonl
                                  + evidence.jsonl + contradictions.jsonl + gaps.jsonl +
                                  run.json, writes the report; nothing hand-written reaches it
scripts/normalize.py           → shared claim/quote/URL normalization, imported everywhere
templates/                     → report section rules that render_report.py implements
workflows/                     → parameterizations of the same pipeline (budget, verify depth, red-team on/off)
state/runs/<slug>/             → evidence.jsonl + findings.jsonl + contradictions.jsonl + gaps.jsonl
                                  + run.json — the actual audit trail
tests/                         → the 8 acceptance scenarios below
```

## Implementation corrections (2026-08-15, post-audit)

An external audit found places where the *implementation* diverged from these rules. None of the 13 rules changed; the fixes below make the machinery actually enforce what was already locked. Recorded here so the reasoning survives.

| Finding | Why it mattered | Fix |
|---|---|---|
| Claim type was inferred from a majority vote among evidence `purpose` values | Rule 4 says the bar follows the **claim type**. A fact claim backed by one filing and two Reddit threads got graded on community volume and reached `confirmed`. Reproduced, then fixed. | `claim_class` is now declared on the finding; only purpose-compatible evidence counts toward its bar |
| Independence counted over `root_origin` (a URL) | Rule 5 says one press release = one source, but a repo's README, commit, and release notes had three URLs and counted as three independent roots | `root_id` added as a separate *independence identity* (`github:owner/repo`, `org:name`, `event:org:slug`, `thread:platform:id`, …); counting runs on it |
| `primary_source` required `source.url == root_origin` | Roots are legitimately non-URL (`doi:`, `press-release:`, `sec:`), so genuine primary sources were forced to declare themselves derivative | Equality check now applies only to URL-shaped roots |
| Shrink narrowed a claim, but findings citing it kept their old wording | Rule 6's whole point is that an overclaim gets cut down — the cut didn't propagate, so the finding silently outlived its evidence | `claim_revision` on evidence + `acknowledged_revisions` on findings; a stale acknowledgment fails validation |
| Community-signal volume was "does the paraphrase contain a digit" | "3 comments" cleared the same bar as 150,000 upvotes | `quality.engagement` integer counts, summed against a visible, tunable threshold |
| `repro: true` covered both a real run and "the maintainer says it works" | For an implementation claim the question is whether it runs, not whether someone believes it does | `repro.type`: only `actual-run` satisfies the bar; `maintainer-confirmed` is evidence but not reproduction |
| Freshness always ran on `published_at` | A pricing page's publish date says nothing about whether the price is current | `modified_at`/`effective_at` added; each freshness class declares its own `freshness_clock` |
| Contradictions were linked to findings by evidence overlap | Two findings sharing one record made an unrelated dispute force `contested` | Link is declared on both sides (`affects_findings` ↔ `contradictions`) and checked both ways; overlap is now only a warning |
| Recommendations could cite evidence directly | A recommendation is an inference; letting a source "recommend" on our behalf blurs rule 7's chain | Recommendations carry `derived_from` only |
| Report summary was free prose while rule 10 forbids it | The one section that quietly escaped the findings-only constraint | Summary is composed from declared `summary_finding_ids` |
| Stopping condition read differently in planner vs. deep-research | "2 dry rounds globally" and "2 dry rounds per sub-question" are different rules | Separated explicitly: global stop ends the run; per-sub-question saturation only stops that sub-question's budget |
| "New evidence" was undefined, though two mechanisms depended on it | Stopping condition and update-research delta both hinge on it | Defined in engine/dedup.md, with a content key for cross-run identity (ids are run-local) |

**Deliberately not adopted.** Per-dependency roles on `derived_from` (so a contested input only taints the part of a statement that rests on it) — the current minimum-status rule is blunt but errs toward understating confidence, which is the safe direction here. Richer academic metadata (study design, replication status) — real, but v2 scope. Validator parsing of the ledger for count consistency — the ledger is prose; parsing it would create fragile false failures.

## Second-audit corrections (2026-08-15)

A follow-up audit crossed the contracts against the validator code and the workflows against each other. Two findings were confidence bugs reproduced with working cases before being fixed; the rest close gaps between what a document promised and what the code did.

| Finding | Why it mattered | Fix |
|---|---|---|
| `event:<org>:<slug>` and `org:<org>` counted as two independent roots | **The founding failure walked back in.** A company's own press release plus outlets relaying it reached `confirmed` — exactly the fan-out rule 5 exists to stop, now through two differently-shaped ids instead of two URLs. Reproduced, then fixed. | Independence counts a *canonical* root id: `event:<entity>:*` collapses into `org:<entity>` |
| Every GitHub artifact collapsed to `github:owner/repo` | The opposite error: two unaffiliated users independently reporting the same bug counted as one voice, erasing real corroboration | Root id follows *who is speaking* — the project gets `github:owner/repo`, a third-party commenter gets `person:<user>` |
| `self_referential` was asserted directly | Too easy to write `false`. An employee's personal blog could pass as the independent second root that carries a claim to `confirmed` | `provenance.subject_relation {entity, relation}`; `self_referential` is derived from it and the two are checked for agreement |
| Live page loads but the quote is gone → `rejected` | An edited page is normal, and the archive snapshot is what the evidence was collected against. Discarding true evidence and punishing sources that update | Archive is a fallback for *content drift*, not only for HTTP failure |
| `archive-failed:<reason>` treated as a fetchable URL | It is a marker, not an address | source-verify skips it explicitly |
| `repro.type: actual-run` needed nothing to show | It is the label that clears the implementation bar, and anyone could type it | `actual-run` requires `command`, `result`, `executed_at` |
| Retracted sources counted normally | A retracted paper verifies cleanly (it really says that) and stays tier 1, so nothing excluded it | `quality.source_status`; eligibility is its own axis, separate from tier |
| Community volume summed upvotes with comments | 1,000 upvotes + 1,000 comments = 2,000 of nothing, and a Reddit upvote is not an HN point | `engagement.primary` + `primary_type`; spread additionally needs ≥2 distinct communities, since two threads in one subreddit often share an origin |
| `origin_kind` accepted any value for any source type | An `academic` record could declare itself a GitHub artifact | Compatibility map, hard-failed |
| Verification reasoning lived only in prose | Nothing downstream could tell a live-verified record from an archive-verified one | `verification {mechanical, semantic, checked_via, checked_at}` |
| Schema showed `status: null` while the validator demanded a match | Internal contradiction, and rule 3 says the model does not assign status | `null` is now the honest input: the validator computes it |
| `summary_finding_ids` was never checked | A summary could name a finding that doesn't exist and render empty | Validated, and moved into the run manifest |
| Gaps rendered from the prose ledger | The one report section escaping rule 10's findings-only constraint | `gaps.jsonl`, with a `kind` distinguishing "nothing exists" from "behind a login" |
| No run manifest | A stored report could not say which architecture, engine or validator produced it | `run.json`, required and validated |
| Prior runs were mutable during updates | Rewriting last quarter's verification destroys "what did we know, and when" | update-research states immutability explicitly; updates write new runs |
| Novelty and freshness were conflated | dedup said a restated figure is not new; market-research said it is. Both were right about different things | Split into `novelty` and `freshness_update`; stopping counts novelty only, update/market count both |
| Query relaxation succeeded on result count alone | Relaxing to "authentication" returns ten million irrelevant results and reads as success | Usable requires count **and** plausible relevance |
| Red-team had no termination rule | An adversarial round that keeps finding things keeps reopening the run | At most one corrective round after red-team, then synthesis regardless |
| Normalization was ASCII-only | "İstanbul" ≠ "Istanbul", "kapattı" ≠ "kapatti" — dedup broke precisely on the multilingual runs this repo is built for | Shared `scripts/normalize.py`: Unicode folding, magnitude normalization, URL canonicalization, imported everywhere |

**Deliberately not adopted.** Per-dependency roles on `derived_from` (unchanged reasoning: the blunt minimum understates confidence, which is the safe direction). A `claim_mode` taxonomy separating "the company says X" from "X is true" — genuinely valuable, but `purpose` plus `subject_relation` already carry most of it; v2. Richer academic metadata (study design, replication, dataset lineage) — v2. Weighted collection budgets by tool cost — v2. Validator parsing the prose ledger — still fragile. Splitting `social-research` per platform — the audit itself advised against it.

**Stated limit, not an oversight.** `validate_run.py` proves structural provenance and eligibility. It cannot prove that a finding's sentence stays inside the scope of the evidence it cites — a synthesizer that writes "globally" while citing evidence that says "enterprise segment" passes every check. Evidence-level semantics are guarded by source-verify; finding-level semantics remain a synthesis-time responsibility. See engine/confidence-rules.md, "What this validator cannot prove."

## Third-round corrections (2026-08-18)

A third external audit crossed source-skill instructions against the second audit's own fixes, and checked whether documented guarantees ("rendered from a validated run", "immutable") were actually enforced by code. Six real gaps, closed; one flagged item deliberately deferred.

| Finding | Why it mattered | Fix |
|---|---|---|
| **P0.** github-research's own workflow still said "all artifacts from one repo share one `root_id`" — the second audit's own fix (origin-tracing.md's `person:<username>` rule for unaffiliated third parties) was never propagated to the skill that actually writes `root_id` | The skill a collector reads was teaching the rule the audit had already found wrong; a real run would keep producing the exact false-independence-or-erased-corroboration errors that fix was meant to prevent | github-research/SKILL.md step 3 rewritten: root follows *who is speaking*, not which repo the artifact sits in |
| README badge said "63 passing" while the file itself (and this document) said 78 | Public-facing self-contradiction — cheap to notice, cheap to lose trust over | Badge and body updated to 78 (70 validator + 8 renderer), test breakdown stated explicitly |
| `render_report.py` only checked `status is not None` — a hand-tampered or stale `findings.jsonl` with plausible-but-wrong status, never actually re-validated, could still render a clean-looking report | The architecture's own stated guarantee ("validator → pass → report") was a description of the intended pipeline order, not something the renderer itself enforced | `render()` now re-runs `validate_run.validate()` internally before rendering anything and refuses outright on any structural error — no flag to skip it |
| `run.json`'s `architecture_version` / `engine_version` / `validator_version` were free-typed values nobody checked against reality (`architecture_version: 999` would pass) | Self-declared provenance is not provenance | `--write` now stamps these from the running code itself: `engine_version` read from `freshness-rules.yaml`'s own `version` field, `validator_version` a content hash of `validate_run.py`, `architecture_version` a constant bumped only when this document's locked rules change |
| `source.url` was required-present but never format-checked, unlike `archive_url`/`root_origin` — and it renders straight into a Markdown link in the report | A malformed or control-character-laced URL was a silent rendering/injection risk, not just an untidy record | `SOURCE_URL_RE` format check added, same rigor as the other URL fields |
| `verification.checked_at` had no chronological check against `source.retrieved_at` — `checked_at: 2037-01-01` next to `retrieved_at: 2026-08-15` was syntactically legal ISO 8601 and passed silently | Verification cannot predate collection; an unchecked clock field is a provenance hole | Chronology check added: `checked_at` before `retrieved_at` is now an error |
| `state/ledger.md` and `update-research.md` stated "a finished run is immutable" as fact, with nothing hashing or checking a completed run for later edits | The project's own standard for itself is stating what's actually guaranteed vs. what's a followed convention (see "What this validator cannot prove" above) — this line didn't meet that bar | Reworded to "never mutated — a workflow invariant, not a technically enforced guarantee," with the real fix (a completion-time file-hash manifest) named as what true enforcement would need |

**Explicitly deferred, not silently dropped.** The audit's own closing point: the 8 acceptance scenarios remain documented protocols, not an automated integration harness running the full planner → source skill → verify → synthesis → validate → render chain end-to-end. Confirmed accurate. The audit's own reasoning for not building it now is adopted as-is: with `root_id` assignment, shrink propagation, source-status eligibility, contradiction linkage, and the render gate all closed, the highest-value next investment is adversarial end-to-end evidence-generation tests (do real source skills produce structurally-valid-but-semantically-wrong records the validator can't see?) — not more validator unit tests, and not a large harness-building effort undertaken opportunistically inside a bug-fix pass. Tracked here as the acknowledged next body of work, not scheduled by this pass.

## The 8 acceptance scenarios

1. GitHub+Web technical research
2. Reddit vs. official source contradiction → `contested` + qualifier
3. Same press release across N sites → origin tracing collapses to one root
4. A paper misread on a blog → the paper's own record must win
5. Dead source → archive fallback
6. Overclaim → shrink → re-verify
7. Contradiction → `contested` status assigned correctly
8. update-research → does it actually produce only the delta?
