# Scenario 5 — Dead Source → Archive Fallback

**Status:** Ready to run. Not yet executed live.

## Tests

That a source going dead between collection and verification doesn't silently kill the evidence — the archive_url captured at collection time carries the record through.

## Setup

Two variants, both worth running:
- **(a) Naturally dead:** find an old blog post or news article on a domain known to have gone dark, or a deleted Reddit thread, and try to cite it.
- **(b) Simulated:** collect a normal live record, then re-run source-verify after deliberately treating the live URL as unreachable (e.g., test against a URL you know will 404) to confirm the archive fallback path actually fires.

## Procedure

1. Collect the record normally — archive_url populated at collection time per references/citation-rules.md (availability check → SPN2 submit → archive.today fallback → `archive-failed:` marker if both fail).
2. At verify time, attempt fetch on `source.url` first (source-verify/SKILL.md check (a)).
3. Live URL fails to load → fall through to `source.archive_url` per the mechanical check's documented fallback.
4. If the quote is found in the archived version → check (a) passes, proceed to semantic check (b) as normal. `limitations` should note that verification used the archive since the live URL was unavailable.
5. If archive_url itself is an `archive-failed:` marker (archiving failed at collection time too) and the live URL is also dead → `unreachable`, not `rejected` — confirm the distinction holds (source-verify/SKILL.md explicitly separates these).

## Expected outcome

- A record whose live URL dies between collection and verify still reaches `verified` via the archive, provided the quote is genuinely there and supports the claim.
- A record with no working archive AND a dead live URL correctly lands on `unreachable`, and does not get silently treated as `rejected` (which would wrongly imply the claim is false rather than just currently unconfirmable).
- `evidence-contract.md`'s `archive_url` format check passes on both `web.archive.org/...` URLs and `archive-failed:<reason>` markers.

## What this scenario specifically exercises

The archive-first-then-fallback order in source-verify/SKILL.md's check (a), the `unreachable` vs `rejected` distinction actually holding under a real dead-source case rather than just being documented, and confirms `archive-failed:` records aren't silently dropped by the validator's format check (engine/evidence-contract.md's `ARCHIVE_RE` pattern already covers this format in scripts/validate_run.py — this scenario is the live-fetch-side complement to that).
