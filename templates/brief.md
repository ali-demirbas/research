# Research Brief Template

Filled out by research-planner at the start of a run, before any source skill is dispatched. Saved as `state/runs/<slug>/brief.md`. This is the plan artifact referenced throughout research-planner/SKILL.md — write it, don't skip it.

```markdown
# Research Brief — <slug>

**Question:** <the original question, verbatim>
**Workflow:** <quick-research | deep-research | competitive-research | market-research | technology-research | update-research>
**Date started:** <ISO date>
**Prior run (update-research only):** <slug of the run being updated, or "n/a">

## Sub-questions

| # | Sub-question | Source skills | Budget (searches) |
|---|---|---|---|
| 1 | <specific, answerable sub-question> | <e.g. official-source-research, web-research> | <e.g. 5> |
| 2 | ... | ... | ... |

## Stopping condition

<Default: 2 consecutive rounds with no new evidence, per constitution rule 11. Note any workflow-specific variant here — e.g. deep-research's loop-until-dry, or update-research's freshness-priority scope.>

## Red-team pass

<Yes/no, and if yes, when it runs — deep-research: mandatory before synthesis. quick-research: skipped.>

## Scope notes

<Anything explicitly out of scope, and why — prevents silent scope creep during collection.>

## Scope confirmation

<Required for anything beyond quick-research — see research-planner/SKILL.md step 6. What was shown to the user (sub-questions × source skills), and their response: "ran as drafted" / "narrowed to: <list>" / "n/a — quick-research or single named source, gate skipped".>
```

## Rules

- Written once, before dispatch. Amendments (a sub-question added mid-run because collection surfaced something unanticipated) are logged as dated addenda below the original brief, never edited in place — the original plan stays visible.
- The budget column is what "enough for this round" means operationally — a source skill checking whether it's done for the round checks against this number, not vibes.
- The scope confirmation section is what makes the narrowing step auditable after the fact — a run whose source-skill list looks narrower than the question would suggest should show why, right here, not leave it to be reconstructed from the ledger.
