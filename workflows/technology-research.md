# Technology Research

**Use when:** the question is about whether/how a technology, library, or technical approach actually works — implementation-type claims, not market or opinion claims.

## Parameters

- **Sub-questions:** research-planner's tier by complexity; typically split by capability claim ("does it support X"), maturity/adoption ("is it actually used in production"), and known limitations/gotchas.
- **Sources:** github-research is primary here — and should run the full depth ladder from its own SKILL.md (README → repo structure → actual implementing file → issues/PRs → releases), not stop at "the README claims it." Pair with web-research for official docs and blog-research for practitioner accounts. reddit-research/social-research for real-world gotchas and adoption friction that don't make it into docs.
- **`quality.repro` is the load-bearing field:** an implementation claim only reaches `confirmed` with tier ≤3 sources and at least one record carrying real repro evidence (an actual command/code with a reported result, or explicit maintainer confirmation) — see engine/ranking.md's bar matrix. Don't let a well-written blog post substitute for this if it never actually ran the thing.
- **Budget:** allocate extra to the "known limitations" sub-question specifically — technology research that only confirms the happy path misses the point; issues/PRs/reddit threads are where limitations surface, and they need real search budget, not an afterthought.
- **Stopping condition:** standard rule 11.

## Output

Report distinguishes what's confirmed-working, what's claimed-but-unverified, and what's a known limitation with its own evidence — three different sections, not blended into one "how it works" narrative.
