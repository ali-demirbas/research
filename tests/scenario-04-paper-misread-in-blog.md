# Scenario 4 — Paper Misread on a Blog

**Status:** Ready to run. Not yet executed live.

## Tests

That a blog's unsupported interpretation of a paper cannot survive verification, leaving the paper as the load-bearing evidence.

The wording matters: the paper does not "win" because it outranks the blog. Tier never auto-wins (engine/conflict-resolution.md). The blog's record fails because, traced to its root and read in context, the passage does not support the claim as stated — the same check any record faces.

## Setup

Find a real case: a paper with a specific, bounded finding (a stated effect size, a limited scope, an explicit caveat) that has been popularized by a blog post/article stating it more strongly or more broadly than the paper itself supports. Common in any "study finds X" pattern where the popular framing drops the paper's own qualifiers.

## Procedure

1. blog-research (or news-research) collects the popularized claim from the blog/article.
2. academic-research collects the paper's own claim directly — per skills/academic-research/SKILL.md step 3, **read past the abstract** for this load-bearing claim, since the mismatch is often exactly abstract-vs-body or body-vs-popular-summary.
3. Run engine/conflict-resolution.md's derivation check on the blog record: is it a relay of the paper (attributes findings to "a new study", "researchers found")? If yes, it routes to origin-tracing rather than standing as independent evidence.
4. source-verify runs semantic check (b) on the blog's record against the paper as its resolved root: does the blog's stated claim, at the blog's stated scope, actually match what the paper says? If the blog overstated it, this should fail — either **rejected** (if the mismatch is outright wrong) or **shrink → re-verify** (if partially right but overstated, per engine/evidence-contract.md's partial-verification rule) using the paper's own quote as the corrected basis.
5. academic-research's own record, quoting the paper directly, should verify cleanly.
6. Build the finding from the paper's record (and the corrected/shrunk blog record if it survived narrowing). The paper's record — tier 1 or 2, `fact`/`implementation` purpose — should dominate.

## Expected outcome

- The blog's original, overstated claim does not survive as `verified` in its original form — either `rejected` or narrowed via shrink.
- The paper's own record verifies cleanly and is what the finding is actually built from.
- If both survive (paper + correctly-scoped blog), they should describe the same bounded claim, not two different-strength claims sharing an evidence set.

## What this scenario specifically exercises

engine/conflict-resolution.md's derivation check catching a misread relay (not a factual contradiction — a garbled derivative), source-verify's semantic check actually catching overclaim rather than just checking the quote exists somewhere on the page, and academic-research's "read past the abstract" discipline actually mattering in practice.
