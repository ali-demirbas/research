"""Unit tests for scripts/render_report.py.

Reuses the evidence/finding/contradiction/manifest fixtures from
test_validate_run.py rather than redefining them.
Run with: python3 -m pytest tests/test_render_report.py -q
"""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import render_report as rr  # noqa: E402
from test_validate_run import ev, fd, cx, manifest  # noqa: E402


def write_run(d, evidence=(), findings=(), contradictions=(), gaps=(),
              run_json=None, brief=None):
    d.mkdir(exist_ok=True)
    (d / "evidence.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in evidence))
    (d / "findings.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in findings))
    (d / "contradictions.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in contradictions))
    (d / "gaps.jsonl").write_text("".join(json.dumps(g) + "\n" for g in gaps))
    (d / "run.json").write_text(json.dumps(run_json if run_json is not None
                                           else manifest()))
    if brief:
        (d / "brief.md").write_text(brief)
    return d


def test_render_requires_computed_status(tmp_path):
    d = write_run(tmp_path / "run",
                  evidence=[ev("of-2026-0001", root_id="org:a")],
                  findings=[fd("F-001", ev_ids=["of-2026-0001"], status=None)])
    try:
        rr.render(d)
        assert False, "should have exited"
    except SystemExit as e:
        assert "no computed status" in str(e)

def test_render_basic_report_has_expected_sections(tmp_path):
    d = write_run(
        tmp_path / "run",
        evidence=[ev("of-2026-0001", root_id="org:acme"),
                  ev("nw-2026-0002", root_id="org:reuters", tier=2)],
        findings=[fd("F-001", statement="Acme raised its price to $30.",
                     ev_ids=["of-2026-0001", "nw-2026-0002"], status="confirmed")],
        run_json=manifest(summary_ids=["F-001"]),
        brief="# Research Brief\n\n**Question:** Did Acme raise its price?\n")
    text = rr.render(d)
    assert "Did Acme raise its price?" in text
    assert "## Summary" in text
    assert "Acme raised its price to \\$30." in text or "Acme raised its price to $30." in text
    assert "## Findings" in text and "### Confirmed" in text
    assert "## Consensus" in text
    assert "## Sources" in text
    assert "of-2026-0001" in text
    # empty sections omitted
    assert "## Contradictions" not in text
    assert "## Gaps" not in text
    assert "## Recommendations" not in text

def test_render_omits_rejected_and_unreachable_from_sources(tmp_path):
    d = write_run(
        tmp_path / "run",
        evidence=[ev("of-2026-0001", root_id="org:a"),
                  ev("nw-2026-0002", root_id="org:b", status="rejected"),
                  ev("bl-2026-0003", root_id="org:c", status="unreachable")],
        findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable")])
    text = rr.render(d)
    assert "of-2026-0001" in text
    assert "nw-2026-0002" not in text
    assert "bl-2026-0003" not in text

def test_render_contested_shows_qualifier_and_both_sides(tmp_path):
    evidence = [ev("of-2026-0001", root_id="org:a"),
               ev("rd-2026-0002", root_id="thread:reddit:1",
                  purpose="community-signal", fclass="community-sentiment",
                  claim="other side claim", quote="other side quote")]
    c = cx("C-001", ["of-2026-0001"], ["rd-2026-0002"], affects=["F-001"])
    findings = [fd("F-001", ev_ids=["of-2026-0001"], status="contested",
                   contradictions=["C-001"], qualifier="disputed by users on X")]
    d = write_run(tmp_path / "run", evidence=evidence, findings=findings,
                 contradictions=[c])
    text = rr.render(d)
    assert "### Contested" in text
    assert "disputed by users on X" in text
    assert "## Contradictions" in text

def test_render_recommendation_shows_derived_chain(tmp_path):
    evidence = [ev("of-2026-0001", root_id="org:a")]
    findings = [
        fd("F-001", statement="X costs $10.", ev_ids=["of-2026-0001"],
           status="probable"),
        fd("F-002", ftype="recommendation", statement="Buy X.",
           derived=["F-001"], status="probable"),
    ]
    d = write_run(tmp_path / "run", evidence=evidence, findings=findings)
    text = rr.render(d)
    assert "## Recommendations" in text
    assert "Buy X." in text
    assert "X costs $10." in text

def test_render_gaps_section(tmp_path):
    d = write_run(tmp_path / "run", gaps=[{
        "gap_id": "G-001", "sub_question": "does X support Y?",
        "kind": "access-limited",
        "attempts": ["web-research: paywalled after 3 query variants"]}])
    text = rr.render(d)
    assert "## Gaps" in text
    assert "does X support Y?" in text
    assert "paywalled after 3 query variants" in text

def test_render_missing_manifest_fails_clearly(tmp_path):
    d = tmp_path / "run"
    d.mkdir()
    (d / "evidence.jsonl").write_text("")
    (d / "findings.jsonl").write_text("")
    try:
        rr.render(d)
        assert False, "should have exited"
    except SystemExit as e:
        assert "run.json" in str(e)

def test_cli_writes_report_file(tmp_path):
    d = write_run(
        tmp_path / "run",
        evidence=[ev("of-2026-0001", root_id="org:a")],
        findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable")])
    exit_code = rr.main([str(d)])
    assert exit_code == 0
    assert (d / "report.md").exists()
    assert "of-2026-0001" in (d / "report.md").read_text()


# --- mandatory validation gate (2026-08-18 audit) --------------------------

def test_render_refuses_a_run_with_wrong_status_even_if_non_null(tmp_path):
    """Regression: render() only checked `status is None`. A hand-tampered
    findings.jsonl with a plausible-but-WRONG status (never re-validated)
    could render a report that looks legitimate but never actually passed
    validate_run.py. render() must now independently re-validate and refuse.
    """
    d = write_run(
        tmp_path / "run",
        evidence=[ev("of-2026-0001", root_id="org:acme")],  # single root
        findings=[fd("F-001", ev_ids=["of-2026-0001"],
                     status="confirmed")])  # WRONG: 1 root -> should be probable
    try:
        rr.render(d)
        assert False, "should have refused to render an unvalidated run"
    except SystemExit as e:
        assert "does not pass validate_run.py" in str(e)

def test_render_proceeds_once_the_run_actually_validates(tmp_path):
    d = write_run(
        tmp_path / "run",
        evidence=[ev("of-2026-0001", root_id="org:acme")],
        findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable")])
    text = rr.render(d)  # correct status this time -- should not raise
    assert "of-2026-0001" in text
