# Deep Research

**Use when:** the question is open-ended, contested, or high-stakes enough to warrant loop-until-dry collection and an adversarial check before synthesis.

## Parameters

- **Rounds:** loop-until-dry — keep collecting until **2 consecutive rounds produce no new evidence across all still-active sub-questions** (constitution rule 11). Not a fixed round count; genuinely saturates. "New evidence" is defined in engine/dedup.md.
- **Sub-questions:** 3-5 (research-planner's complex tier), can grow if collection surfaces sub-questions the plan didn't anticipate — log any addition to the ledger as a plan revision, don't silently expand scope.
- **Sources:** whatever research-planner's source-matching calls for per sub-question — typically most of the 8 source skills touch a deep-research run at some point.
- **Budget:** research-planner sets it per sub-question at the complex tier; re-budget each round based on what the prior round found (more searches where signal is emerging, fewer where a sub-question already saturated).
- **Stopping condition:** the two rules from skills/research-planner/SKILL.md, which are not the same rule and must not be conflated:
  - *Global stop* — 2 consecutive rounds with zero new evidence across **all still-active** sub-questions. This ends the run.
  - *Per-sub-question saturation* — a sub-question that meets its claim-class bar, or goes 2 rounds without new evidence of its own, stops drawing budget. This ends nothing but its own collection; the run continues on the others.
- **Red-team pass:** **mandatory** before synthesis (constitution rule 11). After the run would otherwise stop, dispatch source skills once more with queries designed to refute the strongest emerging findings — not to confirm them. Any evidence this surfaces goes through source-verify like everything else; it can downgrade a finding's status as easily as it can leave it unchanged.

  **Collection satisfied is not research closed.** A sub-question that met its bar stops drawing *collection* budget, but the red-team pass may reopen it — that is the point of the pass. Terminate it deterministically so it cannot loop:

  1. Red-team round runs → no new verified evidence → synthesize.
  2. Red-team surfaces new verified evidence that does **not** change any finding's status or open a contradiction → synthesize.
  3. Red-team surfaces evidence that **does** change a status or open a contradiction → **one** corrective collection round on the affected sub-questions only, then synthesize regardless of what it finds.

  There is no second red-team pass. Without that ceiling, an adversarial round that keeps finding things keeps reopening the run forever.

## Output

Full report: findings grouped by status, consensus section, contradictions section (with qualifiers), recommendations (each with a verified-fact-anchored `derived_from` chain), and a gaps section listing every sub-question that never met its bar plus what was tried.
