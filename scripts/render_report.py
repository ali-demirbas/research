#!/usr/bin/env python3
"""Render a research report from a validated run.

Usage:
    python3 render_report.py <run_dir> [--out FILE | --stdout]

This is the actual implementation of constitution rule 10 ("the report always
renders from findings.jsonl, never hand-written"). It reads evidence.jsonl,
findings.jsonl, contradictions.jsonl, gaps.jsonl and run.json, and writes a
Markdown report per templates/report.md's section rules -- a section with
nothing to show is omitted entirely, never printed empty.

This script does NOT recompute finding status. Run
`validate_run.py --strict --write <run_dir>` first -- that is the one place
status is computed (constitution rule 3); this script only reads what was
written there. A finding whose `status` is still null means --write hasn't
run yet, and this script refuses to guess: it errors out naming the fix.

**Validation is mandatory, not a convention.** render() independently re-runs
validate_run.validate() against the run directory before touching a single
section. If that re-check reports any structural error, rendering refuses
outright -- there is no flag to skip this. Without it, "validator -> pass ->
report" was a pipeline description the orchestrator happened to follow, not
something the CLI enforced: a run.json with fabricated-but-well-formed status
fields, or a findings.jsonl hand-edited after a real validate --write, could
otherwise still produce a report that reads as validated when it never was.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_run as vr  # noqa: E402

STATUS_HEADINGS = [
    ("confirmed", "Confirmed"),
    ("probable", "Probable"),
    ("contested", "Contested"),
    ("insufficient", "Insufficient"),
]


def load_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def dig(record, dotted):
    cur = record
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def extract_question(run_dir):
    """Best-effort pull of the original question from brief.md's own template
    (templates/brief.md). Never blocks rendering if the brief is missing or
    doesn't match the expected shape -- this is decoration, not a dependency.
    """
    brief = run_dir / "brief.md"
    if not brief.exists():
        return None
    m = re.search(r"\*\*Question:\*\*\s*(.+)", brief.read_text())
    return m.group(1).strip() if m else None


def cite(eid, ev_by_id):
    ev = ev_by_id.get(eid)
    if not ev:
        return f"[{eid}](#)"
    title = dig(ev, "source.title") or eid
    url = dig(ev, "source.url") or "#"
    return f"[{eid}]({url} \"{title}\")"


def render(run_dir):
    run_dir = Path(run_dir)

    # Mandatory gate: re-validate before rendering a single character. This is
    # what actually enforces "validator -> pass -> report" rather than trusting
    # whoever calls this script to have run validate_run.py first.
    engine_dir = Path(__file__).resolve().parent.parent / "engine"
    gate_rep, *_ = vr.validate(run_dir, engine_dir)
    if gate_rep.errors:
        preview = "; ".join(f"{c}: {m}" for c, m in gate_rep.errors[:3])
        more = f" (+{len(gate_rep.errors) - 3} more)" if len(gate_rep.errors) > 3 else ""
        sys.exit(f"FATAL: this run does not pass validate_run.py "
                 f"({len(gate_rep.errors)} errors) -- render_report.py refuses "
                 "to produce a report from a run that hasn't actually passed "
                 f"validation. Fix these and re-run `validate_run.py --strict "
                 f"--write` first:\n  {preview}{more}")

    evidence = load_jsonl(run_dir / "evidence.jsonl")
    findings = load_jsonl(run_dir / "findings.jsonl")
    contradictions = load_jsonl(run_dir / "contradictions.jsonl")
    gaps = load_jsonl(run_dir / "gaps.jsonl")
    manifest_path = run_dir / "run.json"
    if not manifest_path.exists():
        sys.exit(f"FATAL: {manifest_path} missing -- run.json is required "
                 "(state/ledger.md) and this renderer needs it for the header "
                 "and summary selection")
    manifest = json.loads(manifest_path.read_text())

    ev_by_id = {e["evidence_id"]: e for e in evidence}
    f_by_id = {f["finding_id"]: f for f in findings}
    c_by_id = {c["c_id"]: c for c in contradictions}

    unresolved_status = [f["finding_id"] for f in findings if f.get("status") is None]
    if unresolved_status:
        sys.exit("FATAL: these findings have no computed status: "
                 f"{unresolved_status} -- run "
                 "`python3 validate_run.py --strict --write <run_dir>` first; "
                 "this renderer reads status, it does not compute it "
                 "(constitution rule 3)")

    verified = [e for e in evidence if e.get("verification_status") == "verified"]
    n_by_status = {"verified": 0, "rejected": 0, "unreachable": 0}
    for e in evidence:
        n_by_status[e.get("verification_status", "unreachable")] = \
            n_by_status.get(e.get("verification_status"), 0) + 1

    out = []
    w = out.append

    # -- header --
    w(f"# Research Report — {manifest.get('run_id', run_dir.name)}\n")
    question = extract_question(run_dir)
    if question:
        w(f"**Question:** {question}\n")
    started = (manifest.get("started_at") or "")[:10]
    w(f"**Run date:** {started} · **Workflow:** {manifest.get('workflow', '?')}\n")
    w(f"**Evidence:** {len(evidence)} records, {n_by_status.get('verified', 0)} "
      f"verified, {n_by_status.get('rejected', 0)} rejected, "
      f"{n_by_status.get('unreachable', 0)} unreachable · "
      f"**Findings:** {len(findings)}\n")

    # -- summary (rule 10: composed from declared finding ids, never new prose) --
    summary_ids = manifest.get("summary_finding_ids") or []
    summary_findings = [f_by_id[fid] for fid in summary_ids if fid in f_by_id]
    if summary_findings:
        w("## Summary\n")
        for f in summary_findings:
            w(f"- {f['statement']}")
        w("")

    # -- findings, grouped by status; fact/interpretation only (recommendations
    #    get their own section below, per templates/report.md) --
    reportable = [f for f in findings if f.get("type") in ("fact", "interpretation")]
    by_status = {k: [] for k, _ in STATUS_HEADINGS}
    for f in reportable:
        by_status.setdefault(f.get("status"), []).append(f)

    any_findings_section = any(by_status.get(k) for k, _ in STATUS_HEADINGS)
    if any_findings_section:
        w("## Findings\n")
        for key, heading in STATUS_HEADINGS:
            group = by_status.get(key) or []
            if not group:
                continue
            w(f"### {heading}\n")
            for f in group:
                cites = ", ".join(cite(eid, ev_by_id) for eid in f.get("evidence_ids") or [])
                line = f"- {f['statement']}"
                if cites:
                    line += f" ({cites})"
                w(line)
                if f.get("status") == "contested" and f.get("qualifier"):
                    w(f"  - *{f['qualifier']}*")
            w("")

    # -- consensus: confirmed findings, pulled out for scanability --
    confirmed = by_status.get("confirmed") or []
    if confirmed:
        w("## Consensus\n")
        for f in confirmed:
            w(f"- {f['statement']}")
        w("")

    # -- contradictions: open ones only, with both sides + the qualifier --
    open_contradictions = [c for c in contradictions if c.get("resolution") == "open"]
    if open_contradictions:
        w("## Contradictions\n")
        for c in open_contradictions:
            w(f"**{c.get('subject', c['c_id'])}**")
            a = c.get("side_a") or {}
            b = c.get("side_b") or {}
            w(f"- Side A: {a.get('summary', '')} "
              f"({', '.join(cite(e, ev_by_id) for e in a.get('evidence_ids') or [])})")
            w(f"- Side B: {b.get('summary', '')} "
              f"({', '.join(cite(e, ev_by_id) for e in b.get('evidence_ids') or [])})")
            affected = [f_by_id[fid]["qualifier"] for fid in c.get("affects_findings") or []
                       if fid in f_by_id and f_by_id[fid].get("qualifier")]
            for q in affected:
                w(f"  - *{q}*")
            w("")

    # -- recommendations: with their derived_from chain shown --
    recommendations = [f for f in findings if f.get("type") == "recommendation"]
    if recommendations:
        w("## Recommendations\n")
        for f in recommendations:
            w(f"- **{f['statement']}** (status: {f.get('status')})")
            for dep_id in f.get("derived_from") or []:
                dep = f_by_id.get(dep_id)
                if dep:
                    w(f"  - based on: {dep['statement']} ({dep.get('status')})")
        w("")

    # -- gaps: from gaps.jsonl, data not prose --
    if gaps:
        w("## Gaps\n")
        for g in gaps:
            w(f"- **{g.get('sub_question', g.get('gap_id'))}** "
              f"({g.get('kind', 'unspecified')})")
            for a in g.get("attempts") or []:
                w(f"  - tried: {a}")
        w("")

    # -- sources: verified evidence only, never rejected/unreachable --
    if verified:
        w("## Sources\n")
        w("| ID | Claim | Source | Tier | Purpose | Archive |")
        w("|---|---|---|---|---|---|")
        for e in verified:
            title = dig(e, "source.title") or e["evidence_id"]
            url = dig(e, "source.url") or "#"
            archive = dig(e, "source.archive_url") or ""
            archive_cell = ("failed" if archive.startswith("archive-failed:")
                            else f"[archive]({archive})" if archive else "")
            w(f"| {e['evidence_id']} | {e.get('claim', '')} | "
              f"[{title}]({url}) | {dig(e, 'quality.tier')} | "
              f"{dig(e, 'quality.purpose')} | {archive_cell} |")
        w("")

    return "\n".join(out).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir")
    ap.add_argument("--out", help="output path (default: <run_dir>/report.md)")
    ap.add_argument("--stdout", action="store_true",
                    help="print to stdout instead of writing a file")
    args = ap.parse_args(argv)

    text = render(args.run_dir)
    if args.stdout:
        print(text)
        return 0
    out_path = Path(args.out) if args.out else Path(args.run_dir) / "report.md"
    out_path.write_text(text)
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
