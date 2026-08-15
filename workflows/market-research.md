# Market Research

**Use when:** the question is about a market as a whole — size, trends, player landscape, demand signals — rather than one product or a head-to-head comparison.

## Parameters

- **Sub-questions:** research-planner's complex tier, typically covering: market sizing/growth claims, named players, demand/pain-point signals, regulatory or structural factors.
- **Sources:** heavy on official-source-research (regulatory filings, market reports from research firms) + news-research (trend coverage — expect real fan-out here, origin-tracing does real work) + reddit-research/social-research (organic demand signals, not vendor-commissioned surveys) + academic-research when the market touches a studied domain.
- **Freshness matters more than usual:** market-stats and pricing freshness classes in engine/freshness-rules.yaml have short `max_age_days` for a reason — a market-size claim from 3 years ago is not equivalent to one from 3 months ago even if both are `verified`. Don't let an old but well-cited number anchor the synthesis over a fresher, thinner one without noting the tension.
- **Budget:** wide rather than deep — more sub-questions at moderate depth beats fewer sub-questions exhausted completely, since market-level claims benefit from breadth of corroboration.
- **Stopping condition:** standard rule 11, which counts **novelty only** — a fresher restatement of an unchanged figure does not keep collection alive (engine/dedup.md). It is still recorded as a `freshness_update` and still matters to this workflow's output: a market figure reconfirmed this quarter reads very differently from the same figure last seen in 2024, even though neither is new information.

## Output

Report emphasizes the consensus section (where do independent sources agree) and explicitly surfaces any single-root claims that are doing a lot of narrative work — a market-size figure resting on one root is `probable` at best and the report should not read as more confident than that.
