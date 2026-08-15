# Report Template

The report is **rendered from `findings.jsonl`**, never hand-written (constitution rule 10). This file documents the sections the renderer produces and what feeds each one — it is not itself a document to fill in by hand.

```markdown
# Research Report — <slug>

**Question:** <original question>
**Run date:** <ISO date> · **Workflow:** <workflow used>
**Evidence:** <N records, N verified, N rejected, N unreachable> · **Findings:** <N total>

## Summary

<Composed from the findings named in `summary_finding_ids` (engine/synthesis-contract.md) — typically 2-4 of them. The renderer restates those findings' statements; it does not write new sentences here. This is what keeps the summary inside constitution rule 10 rather than being the one section that quietly reverts to free prose.>

## Findings

Grouped by status, most confident first.

### Confirmed
<Every `fact`/`interpretation` finding with status `confirmed`. Statement, then citations as [evidence_id] links.>

### Probable
<Same, status `probable`.>

### Contested
<Every finding with status `contested`. MUST show both sides and the finding's `qualifier` — pulled directly from the finding record, not summarized away.>

### Insufficient
<Findings that exist but never reached verified evidence. Usually short — most insufficient sub-questions surface in Gaps instead of as a finding at all.>

## Consensus

<Findings whose evidence spans ≥2 independent `root_id`s with no open contradiction — i.e. `confirmed` findings, pulled out here for scanability since these are the load-bearing agreed-upon points.>

## Contradictions

<One entry per open contradiction (contradictions.jsonl): subject, side A summary + evidence, side B summary + evidence, and which finding(s) carry the qualifier. Resolved contradictions are not shown here (they don't block anything and add noise) — mention in passing only if editorially useful.>

## Recommendations

<Every `recommendation` finding, with its derived_from chain shown (which facts/interpretations it rests on) so the reader can see the ≥1 verified-fact anchor required by constitution rule 7.>

## Gaps

<From `gaps.jsonl`: each gap's sub-question, its `kind` (no-evidence-exists / access-limited / bar-not-met / out-of-scope) and the `attempts` behind it. The kind matters editorially — "nobody has published this" and "it exists but sits behind a login" are different findings and must not read the same. A gap-born suggestion belongs here, never dressed up as a recommendation finding.>

## Sources

<Full evidence table — see templates/evidence-table.md — every verified evidence record with its archive link. Rejected/unreachable records are NOT listed here (they're in evidence.jsonl for audit but never surfaced as if citable).>
```

## Rendering rules

- Section order is fixed. A section with nothing to show is omitted entirely, not shown empty ("No contradictions found" clutters more than it informs — silence is the signal).
- Every statement in every section carries its evidence_id/finding_id reference inline — the renderer does not paraphrase away citations for readability.
- The renderer never adds a sentence that isn't in `findings.jsonl` — if the report needs a transition sentence, it's either already implied by structure (headers) or it doesn't get written.
