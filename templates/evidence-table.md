# Evidence Table Template

Human-readable rendering of `evidence.jsonl` records, used inside templates/report.md's Sources section and standalone when someone wants to audit a run's raw evidence without reading JSONL directly.

```markdown
| ID | Claim | Source | Tier | Purpose | Status | Archive |
|---|---|---|---|---|---|---|
| gh-2026-0142 | claude-code v2.3 crashes on startup with a BOM-prefixed config file | [github.com/.../issues/4821](url) | 3 | implementation | verified | [archive](archive_url) |
| of-2026-0003 | Fixed in 2.3.1 per official changelog | [changelog](url) | 1 | fact | verified | [archive](archive_url) |
```

## Column rules

- **ID** links to nothing extra — it's the join key back to `evidence.jsonl` and `findings.jsonl`'s `evidence_ids` for anyone cross-referencing.
- **Claim** is the record's `claim` field verbatim — not the quote, not a summary of the quote.
- **Source** links `source.title` to `source.url` (the live URL, not the archive).
- **Archive** links separately to `source.archive_url` — kept distinct from Source so a reader can tell at a glance whether the archive link actually exists (an `archive-failed:` marker renders as plain text, no link, visually flagging the gap rather than hiding it).
- **Status** shows `verified` only — this table is the Sources section of a report, and `rejected`/`unreachable` records never appear here (per templates/report.md's rendering rules). A standalone full-audit table (all statuses, for reviewing a run rather than reading a report) uses the same columns plus a note distinguishing it as an audit view, not a citation list.
- Rows sorted by finding association where the table is embedded in a report section (grouped under the finding that cites them), or by `evidence_id` when it's a standalone full-run listing.

## Quote expansion (optional detail view)

When more than the claim/source summary is needed (debugging a verification dispute, reviewing a contested finding closely), expand a row into its full record:

```markdown
**gh-2026-0142** — claude-code v2.3 crashes on startup with a BOM-prefixed config file
> "After upgrading to 2.3, the CLI exits immediately [...] removing the BOM from settings.json fixes it."
— github.com/anthropics/claude-code/issues/4821#issuecomment-539473254, 2026-07-02 (retrieved 2026-08-15)
Tier 3 · implementation · repro: yes · root: same issue thread
```

Blockquote the verbatim quote — visually separates source content from the table's own prose, per references/citation-rules.md's untrusted-content handling.
