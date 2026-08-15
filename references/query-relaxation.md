# Query Relaxation

A shared, deterministic fallback ladder every source skill runs when a search returns zero or too-few results. The point: a skill that tries one query and gives up is reporting "nothing exists" when it may have just phrased the question wrong. This ladder turns "search failed" into "search strategy exhausted" — a real, loggable distinction (see the gap rule in engine/synthesis-contract.md: an exhausted search is a legitimate gap, not a silent miss).

## The ladder

Run in order. Stop at the first step that returns a **usable** result set. Usable means two things together, not just one:

- at least ~3 results, **and**
- at least one of them is plausibly about the original question.

Result count alone is a trap at the bottom of the ladder: relaxing "Claude Code MCP Windows authentication" down to "authentication" returns ten million results and none of them are the question. A relaxation step that returns volume without relevance has not succeeded — treat it as exhausted and continue, or stop and log the gap.

Each step is strictly broader than the last:

1. **Full keyword set + domain/language/type filter** — the most specific form: exact phrase(s), plus whatever narrowing filter the platform supports (language for GitHub, subreddit restriction for Reddit, site/date filters for web).
2. **Full keyword set, no filter** — drop the narrowing filter, keep the phrase intact.
3. **Core terms only** — cut to the 2-3 most information-bearing words (drop connectors, drop the least distinctive term first). For a domain-specific query, keep the domain qualifier ("Goertzel power" not just "Goertzel" — a bare technical term without its domain context returns off-topic results, per the audio/power-analysis ambiguity example that motivates this rule).
4. **Single term** — the single most distinctive word/phrase remaining.

If step 4 still returns nothing, that is a genuine exhaustion, not a failure to search hard enough. Log it as a gap: `state/runs/<slug>/` ledger entry noting the query, all four attempted forms, and zero results — this becomes visible in the report's gaps section (engine/synthesis-contract.md).

## Rules

- Never skip straight to step 4 to save time — each intermediate step can surface results step 1 missed due to over-specificity, which is the far more common failure mode than under-specificity.
- Never silently substitute a *different* question at any step — relaxation removes words from the same query, it does not pivot to a related-but-different question. A pivot is new planning, not relaxation.
- Domain-first construction (used to build step 1 in the first place): pattern is `<function> <domain> <tech>` — leading with the domain qualifier prevents the single-word ambiguity trap from ever reaching step 3/4 needing to rescue it.
- Each source skill adapts the *filter* dropped at step 1→2 to its own platform (language filter for GitHub code search, subreddit restriction for Reddit, domain allow-list for web search) but keeps the four-step shape identical — this is what makes it a shared reference rather than three duplicated ad-hoc procedures.

## Worked example

Query: "rate limit retry backoff implementation" on GitHub, language Python, zero results.

1. `"rate limit retry backoff" language:python` → 0 results
2. `"rate limit retry backoff"` → 0 results
3. `rate limit backoff` → 40 results
4. (not needed — step 3 succeeded)

Logged: relaxed from step 1 to step 3; step 3 result set used.
