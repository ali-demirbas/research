# Ranking: Tier × Purpose × Claim Class

Three things that are routinely confused and must not be:

- **Tier** — how reliable the *source* is (references/source-tiers.md).
- **Purpose** — what a piece of *evidence* is fit to support (`fact`/`implementation`/`opinion`/`community-signal`).
- **Claim class** — what kind of assertion a *finding* makes, and therefore which bar it must clear.

A tier-4 Reddit thread is weak for facts and excellent for community signal. A tier-1 vendor press release is strong for "the vendor announced X" and worthless for "X is the best." And a finding's bar comes from its own declared `claim_class`, never from a tally of its evidence's purposes.

## Axis 1 — Tier (source reliability)

| Tier | Meaning | Typical |
|---|---|---|
| 1 | Primary/authoritative | Official docs, filings, standards, peer-reviewed papers, the repo itself |
| 2 | Established institutions with editorial standards | Major press, established research orgs, an org's own engineering blog |
| 3 | Recognized experts; moderated quality communities | Known practitioners, conference talks, maintainer comments, accepted SO answers |
| 4 | General/unaccountable | Anonymous posts, content farms, SEO blogspam |
| 5 | Unverifiable or machine-generated | Scraped/spun content, dead attribution |

Tier attaches to the **record's own source**, after origin tracing. A tier-2 newspaper relaying a press release does not lend its tier to the claim — the root gets its own record and its own tier.

## Axis 2 — Purpose (what the evidence can support)

| Purpose | Supports | Never supports |
|---|---|---|
| `fact` | Checkable statements about the world | — |
| `implementation` | "This works / how to do it" claims | Market/size/popularity claims |
| `opinion` | Consensus and stance measurement | Confirmed facts (constitution §4, hard ban) |
| `community-signal` | Demand, sentiment, pain-point volume | Facts about the product itself ("many complaints about X" ≠ "X is broken") |

## Axis 3 — Claim class (the finding's bar)

Declared on the finding (engine/synthesis-contract.md). Only purpose-compatible evidence counts toward it:

| `claim_class` | Counts evidence with purpose | Bar for `confirmed` |
|---|---|---|
| fact | `fact`, `implementation` | ≥2 independent roots, **≥1 at tier ≤2** |
| implementation | `implementation`, `fact` | ≥2 independent roots among **tier ≤3** records, **≥1 with `repro.type: actual-run`** |
| community-signal | `community-signal` | **spread** (≥2 independent roots AND ≥2 distinct communities) + **volume** (summed `quality.engagement.primary` ≥ configured minimum) |
| opinion | `opinion`, `community-signal` | **No `confirmed` exists here.** Caps at `probable`, rendered as a consensus statement |

## Reproduction evidence, typed

`quality.repro.type` distinguishes two things previously treated as equal:

- **`actual-run`** — the record shows a real command/code and a reported result. This is reproduction.
- **`maintainer-confirmed`** — the author or maintainer asserts it works, without a shown run. Real evidence, often high-signal, but it is testimony rather than reproduction — and it is nearly always `self_referential` besides.

Only `actual-run` satisfies the implementation bar for `confirmed`. This is deliberately stricter than treating "the maintainer said yes" as reproduction, because for implementation claims the whole question is whether the thing actually runs, not whether someone with standing believes it does.

## Community signal, measured

Volume is `quality.engagement.primary` — the platform's headline metric, named by `primary_type`. Secondary counts are recorded but not added into it: summing 1,000 upvotes with 1,000 comments produces a number that means nothing, and a Reddit upvote is not an HN point.

Spread has two requirements, not one:

- **≥2 independent roots** — two comments in the same thread share `thread:<platform>:<id>` and count once.
- **≥2 distinct communities** (`quality.engagement.community`) — two threads in the *same* subreddit frequently descend from one viral post or one influencer's call to action. Thread separation is not community separation.

The volume threshold is a tunable constant, not a discovered truth (see engine/confidence-rules.md).

## Eligibility, separate from tier

`quality.source_status` marks evidence that verifies cleanly but must not count: `retracted`, `superseded`, `removed`. A retracted paper genuinely says what it says, so verification passes and tier stays 1 — eligibility has to be its own axis, or a withdrawn result carries a finding to `confirmed` on the strength of the journal it was withdrawn from.

## Modifiers

- **Self-interest cap:** for any claim, the counting set must contain ≥1 record with `self_referential: false`. A vendor benchmark alone caps at `probable`, however tier-1 the page.
- **Stale evidence:** freshness violations per engine/freshness-rules.yaml drop a record from the `confirmed` counting set (still usable for `probable`, with `limitations` noting staleness).
- **Relevance:** `low`-relevance records may inform planning but should not be load-bearing.

## Misuse table

| Misuse | Consequence |
|---|---|
| `opinion` evidence cited by a `claim_class: fact` finding | Excluded from counting; if it's the only evidence, validation error |
| Community-signal evidence backing a fact claim | Purpose-incompatible → excluded from the bar |
| Implementation `confirmed` on `maintainer-confirmed` repro alone | Bar unmet → recomputes to `probable` |
| Independence counted over `root_origin` instead of `root_id` | Three artifacts from one repo counted as three sources — the inflation `root_id` exists to stop |
| Two threads in one subreddit presented as spread | Spread needs distinct communities, not just distinct threads |
| A retracted paper still counting because its tier is 1 | `source_status` excludes it from the counting set; tier never expressed withdrawal |
| Tier assigned to the relay instead of the root | Caught by origin-tracing checks |
