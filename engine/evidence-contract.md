# Evidence Contract

One evidence record = **one claim, from one source, backed by one verbatim quote**.
Source skills write these records to `state/runs/<slug>/evidence.jsonl` (one JSON object per line).

**Layer rule (constitution §1):** source skills produce evidence, never conclusions.
A record states what a source says. It never states what is true, what it means, or what to do.

## Record schema

```yaml
evidence_id: gh-2026-0142        # {prefix}-{year}-{NNNN}, unique within the run
claim: "claude-code v2.3 crashes on startup when the config file contains a BOM."
claim_revision: 1                # bumped by source-verify on every shrink
source:
  type: github                   # web|github|reddit|blog|news|academic|official|social
  title: "anthropics/claude-code issue #4821"
  url: "https://github.com/anthropics/claude-code/issues/4821"
  archive_url: "https://web.archive.org/web/20260815.../issues/4821"
  author: "user:jsmith"
  published_at: "2026-07-02"     # first publication
  modified_at: null              # last substantive revision, if the source exposes one
  effective_at: null             # when the stated thing takes/took effect (policies, regs, pricing)
  retrieved_at: "2026-08-15T09:12:00Z"
  method: "gh api"
evidence:
  quote: "After upgrading to 2.3, the CLI exits immediately [...] removing the BOM fixes it."
  paraphrase: "Issue with 14 upvotes; maintainer reproduced it in a follow-up comment."
provenance:
  root_id: "github:anthropics/claude-code"   # INDEPENDENCE identity — see below
  root_origin: "https://github.com/anthropics/claude-code/issues/4821"  # locator
  origin_kind: github-artifact
  primary_source: true
  subject_relation:              # who is speaking, relative to the claim's subject
    entity: anthropic
    relation: independent        # owner|employee|maintainer|affiliated|independent|unknown
  self_referential: false        # derived from subject_relation, not asserted alone
quality:
  tier: 3
  purpose: implementation        # fact|implementation|opinion|community-signal
  source_status: current         # current|retracted|superseded|removed
  repro:                         # implementation purpose only
    type: actual-run             # actual-run | maintainer-confirmed
    command: "claude --version && claude"
    result: "Reproduced on 2.3.0; exits with code 1 before the config parse."
    executed_at: "2026-08-15T09:05:00Z"
  engagement:                    # community-signal purpose only
    primary: 14
    primary_type: upvotes        # the platform's headline metric
    comments: 6
    community: "github:anthropics/claude-code"
  freshness:
    class: version-specific-behavior
    state: fresh
  relevance: high
verification:                    # machine-readable form of source-verify's two checks
  mechanical: found              # found|not-found|unreachable
  semantic: supports             # supports|does-not-support|not-checked
  checked_via: live              # live|archive|none
  checked_at: "2026-08-15T09:20:00Z"
verification_status: pending     # pending -> verified|rejected|unreachable
limitations: ""
```

## Identity: `root_id` vs `root_origin`

These are two different things and conflating them inflates confidence:

- **`root_origin`** is a *locator*: where this specific assertion was found at its origin. A URL, or a scheme-prefixed identifier when no URL exists (`doi:10.1234/xyz`, `press-release:acme:2026-08-01`, `sec:10-K:acme:2026`).
- **`root_id`** is an *independence identity*: which originating entity-and-event this claim comes from. **Independence is counted over `root_id`, never over `root_origin`.**

Why it matters: a project's README, one of its commits, and its release notes have three different `root_origin` URLs but are all the same project speaking — one independent source, not three. Same for a company's blog post and its CEO's interview about the same announcement.

`root_id` format is `<scope>:<entity>[:<event>]`:

| Case | `root_id` |
|---|---|
| GitHub artifact (any file/issue/commit/release in a repo) | `github:<owner>/<repo>` |
| Organization speaking about itself | `org:<canonical-org-name>` |
| Announcement event covered by many outlets | `event:<org>:<slug-or-date>` |
| Academic paper | `doi:<doi>` (the paper is its own entity) |
| Independent individual (blogger, researcher, commenter) | `person:<canonical-handle-or-name>` |
| Community thread | `thread:<platform>:<thread-id>` — two comments in one thread are one root |

Two records are independent iff their `root_id` values differ. When in doubt, collapse rather than split: over-counting independence is the failure this whole engine exists to prevent.

## Field rules

| Field | Required | Rules |
|---|---|---|
| `evidence_id` | yes | `{prefix}-{year}-{NNNN}`. Prefixes: web→`web`, github→`gh`, reddit→`rd`, blog→`bl`, news→`nw`, academic→`ac`, official→`of`, social→`so`. Unique **within the run**. For cross-run identity (update-research), see engine/dedup.md — matching is by content key, not by this id. |
| `claim` | yes | **One sentence, one assertion.** Atomic, falsifiable, carrying its own scope (version, region, date). |
| `claim_revision` | yes | Integer, starts at `1`. **Incremented by source-verify every time the claim is shrunk.** Any finding citing a record with `claim_revision > 1` must acknowledge that revision (engine/synthesis-contract.md) — this is what stops a finding from silently outliving the narrowing of its own evidence. |
| `source.type` | yes | Enum above. |
| `source.title` / `source.url` | yes | Exact page/thread/paper, not the site root. |
| `source.archive_url` | **yes** | Snapshot URL or `archive-failed:<reason>`. Format-checked only, never liveness (constitution §8). Archiving *policy* is tiered by volatility — see references/citation-rules.md. |
| `source.author` | recommended | Empty string if genuinely anonymous. |
| `source.published_at` | yes* | ISO date of first publication. `null` only if genuinely undatable (then `limitations` must explain). Must not postdate `retrieved_at`. |
| `source.modified_at` | yes (may be `null`) | Last substantive revision, when the source exposes one (`article:modified_time`, `dateModified`, GitHub `updated_at`, Reddit `edited`). `null` when unknown or unmodified. |
| `source.effective_at` | yes (may be `null`) | When the stated thing takes/took effect — distinct from when it was published. Matters for regulations, policy changes, pricing changes, scheduled releases. `null` when not applicable. |
| `source.retrieved_at` | yes | ISO datetime of the fetch. |
| `source.method` | yes | Tool used (`WebFetch`, `gh api`, `firecrawl_scrape`, …) — enables replay per references/tooling.md. |
| `evidence.quote` | yes | Verbatim; whitespace-normalized match must exist at `url` or `archive_url`. `[...]` marks trimming. Must contain the assertion. **Verification runs against this field.** |
| `evidence.paraphrase` | yes | Context summary. Never substitutes for the quote. |
| `provenance.root_id` | yes | Independence identity, format above. |
| `provenance.root_origin` | yes | Locator: canonical URL, or scheme-prefixed identifier. |
| `provenance.origin_kind` | yes | What kind of thing the root is: `web-page`, `github-artifact`, `academic-paper`, `press-release`, `regulatory-filing`, `community-thread`, `social-post`. Tells the validator whether `root_origin` is expected to be a URL. |
| `provenance.primary_source` | yes | `true` iff **this record is the resolved root itself**. When `root_origin` is a URL, that means `source.url == root_origin`. When `root_origin` is a scheme-prefixed identifier (`doi:`, `press-release:`, `sec:`), the record may be primary while the strings differ — a paper fetched at `https://doi.org/10.1234/xyz` with `root_origin: doi:10.1234/xyz` **is** primary. The validator enforces the equality check only for URL-shaped roots. |
| `provenance.subject_relation` | yes | `{entity, relation}` — who the source is relative to the claim's subject. `relation` is one of `owner`, `employee`, `maintainer`, `affiliated`, `independent`, `unknown`; `entity` is required for any affiliated relation. Asserting `self_referential: false` on its own was too easy: an Acme employee's personal blog could present itself as an independent voice and quietly become the second root that carries a claim to `confirmed`. |
| `provenance.self_referential` | yes | **Derived from `subject_relation`**, not asserted independently: `true` for `owner`/`employee`/`maintainer`/`affiliated`, `false` otherwise. The validator checks the two agree. Drives the self-interest cap in engine/ranking.md. |
| `quality.source_status` | yes | `current` normally. `retracted` / `superseded` / `removed` mark evidence that still verifies (a retracted paper genuinely says what it says) but must never count toward a bar. Requires a `limitations` note. Eligibility is its own axis: tier cannot express "this was withdrawn". |
| `quality.tier` | yes | 1..5 per references/source-tiers.md. Rates the **source**, not the claim. |
| `quality.purpose` | yes | What this evidence is fit to support. Quality ≠ purpose; see engine/ranking.md. |
| `quality.repro` | implementation only | Object. `type` is `actual-run` or `maintainer-confirmed`. **`actual-run` additionally requires `command`, `result`, and `executed_at`** — otherwise it is a label anyone can type, and it is the label that clears the implementation bar. `maintainer-confirmed` means the author asserts it works without a shown run: strong evidence, not a reproduction, and nearly always `self_referential` besides. Only `actual-run` satisfies the implementation bar for `confirmed`. |
| `quality.engagement` | community-signal only | Object: `primary` (integer) and `primary_type` (what that number measures — upvotes, points, likes), plus `community` naming where it was posted. Secondary counts may be included but are not summed into volume: adding 1,000 upvotes to 1,000 comments produces a number that means nothing, and a Reddit upvote is not an HN point. `community` is what lets spread distinguish two threads in one subreddit from two genuinely separate communities. |
| `quality.freshness.class` | yes | A key in engine/freshness-rules.yaml. That file also declares **which date field** drives freshness for the class (`freshness_clock`: `published_at`, `modified_at`, or `effective_at`). |
| `quality.freshness.state` | yes | `fresh`/`stale`/`unknown`, computed deterministically from the class's declared clock field and `max_age_days`. Reference time = max `retrieved_at` in the run (keeps the validator offline). |
| `quality.relevance` | yes | `high`/`medium`/`low` relative to the research question. |
| `verification` | yes | The two checks of skills/source-verify, in machine-readable form: `mechanical` (`found`/`not-found`/`unreachable`), `semantic` (`supports`/`does-not-support`/`not-checked`), `checked_via` (`live`/`archive`/`none` — which copy the check actually ran against), `checked_at`. Previously this reasoning lived only in prose in the ledger, so nothing downstream could tell a live-verified record from an archive-verified one. |
| `verification_status` | yes | Collector writes `pending`; only skills/source-verify may set `verified`/`rejected`/`unreachable`. Must agree with the `verification` block: `verified` requires `found` + `supports`; `unreachable` requires `mechanical: unreachable`. A finished run contains no `pending`. |
| `limitations` | yes (may be `""`) | Non-empty when: stale/undated, self-interested source, root unreachable, claim narrowed, sampling concerns, archive failed. |

## Verification lifecycle

- `pending` → set by the collecting source skill.
- `verified` → both source-verify checks passed (mechanical quote match + semantic support in context).
- `rejected` → quote absent, fabricated, or context does not support the claim.
- `unreachable` → both `url` and `archive_url` unavailable at verify time.
- **`partial` is not a status** (constitution §6): source-verify narrows `claim` to what the quote supports, appends `"claim narrowed from: <old>"` to `limitations`, **increments `claim_revision`**, and re-verifies.
- If the quote attributes the assertion to another source, the record returns to origin tracing before it can be verified.

## Prohibitions

- No conclusions, judgments, or recommendations anywhere in the record.
- No aggregation across sources in one record.
- No model-knowledge records: every record has a real `url` and a real `quote` (constitution §2).
- No multi-claim records. Split.

## Enforced by validate_run.py

Unique `evidence_id` · required fields present · enum values legal · `archive_url` format · `primary_source` consistency for URL-shaped roots only · date plausibility · freshness recomputed from the class's declared clock · purpose/tier consistency · `repro.type` present on implementation records · `engagement` present on community-signal records · no `pending` in a finished run.
