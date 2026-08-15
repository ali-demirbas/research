# Scenario 7 — Contested Status Assigned Correctly

**Status:** Validator-level portion VERIFIED (re-run 2026-08-15, see below). End-to-end live-pipeline portion not yet executed — that's scenario 2.

## Tests

That the validator's status ladder computes `contested` correctly and only when both sides of an open contradiction carry verified evidence — the structural computation, isolated from the rest of the pipeline (scenario 2 tests the same outcome reached through a real, live end-to-end run; this scenario tests the computation itself against constructed fixtures).

## What's already verified

`tests/test_validate_run.py` covers this directly with constructed fixtures, run against the real `scripts/validate_run.py`:

- `test_contested_status_computed` — a finding touching an open contradiction with verified evidence on both sides recomputes to `contested`.
- `test_contested_requires_qualifier` — the same finding with an empty `qualifier` fails validation (F109).
- `test_touching_open_contradiction_must_be_listed` — a finding whose evidence is one side of an open contradiction, but doesn't list the contradiction, fails validation (C204) even if its written status happens to be `confirmed`.
- `test_one_sided_contradiction_is_not_a_contest` — a contradiction where one side's evidence never verifies (`unreachable`) does NOT force `contested`; the finding proceeds on the verified side as `probable`.

Re-run 2026-08-15 to confirm current state:

```
tests/test_validate_run.py::test_contested_status_computed PASSED
tests/test_validate_run.py::test_contested_requires_qualifier PASSED
tests/test_validate_run.py::test_one_sided_contradiction_is_not_a_contest PASSED
3 passed, 28 deselected in 0.04s
```

## What's not yet verified

Whether a *real* contradiction, collected live through reddit-research/official-source-research, correctly produces a well-formed `contradictions.jsonl` entry with all three engine/conflict-resolution.md checks (scope/supersession/derivation) genuinely applied by an agent working the case rather than hand-constructed in a test fixture. That's scenario 2 — run that scenario to close this gap; this document only closes the "does the computation itself work" half.

## Procedure to close the gap (when run live)

Run scenario 2 end-to-end, then confirm the resulting run directory passes `python3 scripts/validate_run.py state/runs/<slug>/` with 0 errors, and manually inspect that the `contested` status matches human judgment of the case (the validator can only check structure, not whether the contradiction was a *good* one to record).
