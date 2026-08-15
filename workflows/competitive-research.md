# Competitive Research

**Use when:** comparing a defined set of competitors/products/approaches against each other on named dimensions.

## Parameters

- **Sub-questions:** research-planner's comparative tier — one sub-question per compared entity per dimension that matters (features, pricing, positioning, technical approach), capped to keep the matrix readable rather than exhaustive.
- **Sources:** official-source-research (each competitor's own claims) + news-research (coverage/launches) + reddit-research/social-research (user sentiment per competitor) + github-research when comparing technical implementations.
- **Self-interest cap applies per entity** (engine/ranking.md): a competitor's own claim about itself needs a non-affiliated second root to reach `confirmed` — this matters more here than in most workflows, since every entity being compared has an obvious incentive on its own claims.
- **Budget:** scale with entity count × dimension count; re-budget if one entity turns out to have much thinner public evidence than the others — note that asymmetry rather than forcing equal coverage.
- **Stopping condition:** per constitution rule 11, applied per entity — one competitor saturating early doesn't hold up collection on the others.

## Output

A comparison table (entity × dimension) where each cell links to its backing finding(s) and status — not a cell of bare prose. Findings that are `contested` or `insufficient` show as such in the table rather than being smoothed into a confident-sounding sentence. Gaps section notes any entity/dimension pair where evidence never met the bar.
