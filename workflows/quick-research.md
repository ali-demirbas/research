# Quick Research

**Use when:** a fast, single-turn fact-finding question — not a report, not a comparison, just "what's the answer and where's it from."

## Parameters

- **Rounds:** 1. No red-team pass.
- **Sub-questions:** 1-2 (research-planner's simplest tier).
- **Sources:** 2-3, picked for direct relevance — usually official-source-research + web-research, or github-research + web-research for a technical question.
- **Budget:** 3-5 searches per sub-question.
- **Stopping condition:** the first round's evidence, verified. No second round even if the bar isn't fully met — a quick-research run that can't reach `confirmed`/`probable` in one pass reports `insufficient` or `probable` honestly rather than looping.
- **Verify depth:** full two-check verification still applies (constitution rule 6 is never skipped) — "quick" cuts collection rounds, not verification rigor.

## Expect `probable`, not `confirmed`

`confirmed` needs ≥2 independent roots plus the claim-class bar. One round against 2-3 sources frequently won't reach that, so **most quick-research findings land on `probable`, and that is the correct output, not a shortfall.** Say so plainly in the report rather than implying the answer is shakier than it is or, worse, inflating it. A user who needs `confirmed` needs deep-research, and the honest one-line version of that is worth saying when it applies.

## Output

A short report: the finding(s), their computed status, and citations. No consensus/contradictions/gaps sections unless something genuinely surfaced (e.g., verification rejected the only candidate evidence — that's still reported as `insufficient` with the reason, not hidden).
