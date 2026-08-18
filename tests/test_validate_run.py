"""Unit tests for scripts/validate_run.py.

Builds synthetic runs in tmp dirs and asserts each validator check fires
exactly when it should. Uses the repo's real engine/freshness-rules.yaml.
Run with: python3 -m pytest tests/test_validate_run.py -q
"""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
ENGINE = REPO / "engine"

import validate_run as vr  # noqa: E402

TYPE_BY_PREFIX = {v: k for k, v in vr.SOURCE_PREFIX.items()}
KIND_BY_TYPE = {"github": "github-artifact", "reddit": "community-thread",
                "social": "social-post", "academic": "academic-paper",
                "official": "web-page", "news": "web-page", "blog": "web-page",
                "web": "web-page"}


def ev(eid, *, root_id, tier=1, purpose="fact", status="verified",
       claim="acme corp raised its base price to 30 USD in july 2026",
       quote="Acme announced its base plan now costs $30.",
       published="2026-08-01", modified=None, effective=None,
       retrieved="2026-08-15T00:00:00Z",
       fclass="org-facts", fstate="fresh", self_ref=False,
       url=None, root_origin=None, archive=None, paraphrase="announcement context",
       limitations="", repro=None, engagement=None, primary=None, revision=1,
       origin_kind=None, relation=None, relation_entity="acme",
       source_status="current", mechanical=None, semantic=None,
       checked_via="live"):
    prefix = eid.split("-")[0]
    stype = TYPE_BY_PREFIX[prefix]
    url = url or f"https://example.com/{eid}"
    root_origin = root_origin if root_origin is not None else url
    record = {
        "evidence_id": eid,
        "claim": claim,
        "claim_revision": revision,
        "source": {
            "type": stype,
            "title": f"title {eid}",
            "url": url,
            "archive_url": archive or f"https://web.archive.org/web/20260815000000/{url}",
            "author": "someone",
            "published_at": published,
            "modified_at": modified,
            "effective_at": effective,
            "retrieved_at": retrieved,
            "method": "WebFetch",
        },
        "evidence": {"quote": quote, "paraphrase": paraphrase},
        "provenance": {
            "root_id": root_id,
            "root_origin": root_origin,
            "origin_kind": origin_kind or KIND_BY_TYPE[stype],
            "primary_source": (url == root_origin) if primary is None else primary,
            "self_referential": self_ref,
            "subject_relation": {
                "relation": relation or ("owner" if self_ref else "independent"),
                "entity": relation_entity,
            },
        },
        "verification": {
            "mechanical": mechanical or ("found" if status == "verified"
                                         else "unreachable" if status == "unreachable"
                                         else "not-found"),
            "semantic": semantic or ("supports" if status == "verified"
                                     else "not-checked"),
            "checked_via": ("none" if status == "unreachable" else checked_via),
            "checked_at": "2026-08-15T01:00:00Z",
        },
        "quality": {
            "tier": tier,
            "purpose": purpose,
            "source_status": source_status,
            "freshness": {"class": fclass, "state": fstate},
            "relevance": "high",
        },
        "verification_status": status,
        "limitations": limitations,
    }
    if purpose == "implementation":
        record["quality"]["repro"] = repro or {
            "type": "actual-run", "command": "npm test",
            "result": "3 passed", "executed_at": "2026-08-14T10:00:00Z"}
    if purpose == "community-signal":
        record["quality"]["engagement"] = (engagement if engagement is not None
                                           else {"primary": 200,
                                                 "primary_type": "upvotes",
                                                 "community": f"c/{eid}"})
    return record


def fd(fid, *, ftype="fact", cclass="fact", statement="statement", ev_ids=(),
       derived=(), status="probable", contradictions=(), qualifier="",
       acks=None):
    return {
        "finding_id": fid, "type": ftype, "claim_class": cclass,
        "statement": statement,
        "evidence_ids": list(ev_ids), "derived_from": list(derived),
        "acknowledged_revisions": acks or {},
        "status": status, "contradictions": list(contradictions),
        "qualifier": qualifier,
    }


def cx(cid, a_ids, b_ids, *, resolution="open", affects=(),
       checks=("scope", "supersession", "derivation"), note=""):
    return {
        "c_id": cid, "subject": "subject",
        "side_a": {"evidence_ids": list(a_ids), "summary": "a"},
        "side_b": {"evidence_ids": list(b_ids), "summary": "b"},
        "checks_done": list(checks),
        "affects_findings": list(affects),
        "resolution": resolution, "resolution_note": note,
    }


def manifest(summary_ids=()):
    return {
        "run_id": "test-run", "workflow": "quick-research",
        "started_at": "2026-08-15T00:00:00Z",
        "completed_at": "2026-08-15T02:00:00Z",
        "architecture_version": 1, "engine_version": 2,
        "validator_version": "test", "source_skills": ["web-research"],
        "summary_finding_ids": list(summary_ids),
    }


def run(tmp_path, evidence=(), findings=(), contradictions=None, gaps=(),
        run_json=None, omit_manifest=False):
    d = tmp_path / "run"
    d.mkdir(exist_ok=True)
    (d / "evidence.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in evidence))
    (d / "findings.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in findings))
    if contradictions is not None:
        (d / "contradictions.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in contradictions))
    (d / "gaps.jsonl").write_text("".join(json.dumps(g) + "\n" for g in gaps))
    mpath = d / "run.json"
    if omit_manifest:
        mpath.unlink(missing_ok=True)
    else:
        mpath.write_text(json.dumps(run_json if run_json is not None
                                    else manifest()))
    rep, *_ = vr.validate(d, ENGINE)
    return rep


def codes(rep):
    return [c for c, _ in rep.errors]


def warn_codes(rep):
    return [c for c, _ in rep.warnings]


# --- happy path -----------------------------------------------------------

def test_valid_confirmed_run_passes(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:acme"),
                        ev("nw-2026-0002", root_id="org:reuters", tier=2)],
              findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                           status="confirmed")])
    assert rep.errors == []


# --- evidence checks ------------------------------------------------------

def test_duplicate_evidence_id(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a"),
        ev("of-2026-0001", root_id="org:b", claim="another claim entirely",
           quote="different quote")])
    assert "E001" in codes(rep)

def test_missing_required_field(tmp_path):
    bad = ev("of-2026-0001", root_id="org:a")
    del bad["source"]["archive_url"]
    rep = run(tmp_path, evidence=[bad])
    assert "E002" in codes(rep)

def test_missing_date_key(tmp_path):
    bad = ev("of-2026-0001", root_id="org:a")
    del bad["source"]["modified_at"]
    rep = run(tmp_path, evidence=[bad])
    assert "E002" in codes(rep)

def test_id_prefix_must_match_source_type(tmp_path):
    bad = ev("of-2026-0001", root_id="org:a")
    bad["source"]["type"] = "reddit"
    rep = run(tmp_path, evidence=[bad])
    assert "E002" in codes(rep)

def test_bad_archive_url_format(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a",
           archive="https://example.com/not-an-archive")])
    assert "E003" in codes(rep)

def test_archive_failed_needs_limitation(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a",
           archive="archive-failed:timeout", limitations="")])
    assert "E003" in codes(rep)

def test_published_after_retrieved(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", published="2026-09-01")])
    assert "E004" in codes(rep)

def test_effective_at_may_be_in_the_future(tmp_path):
    # a scheduled regulation takes effect after we retrieved the page
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", fclass="regulatory",
           effective="2027-01-01")])
    assert "E004" not in codes(rep)

def test_pending_forbidden_in_finished_run(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", status="pending")])
    assert "E006" in codes(rep)

def test_bad_root_id_format(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="just-a-string-no-scheme")])
    assert "E009" in codes(rep)

def test_implementation_needs_repro_type(tmp_path):
    bad = ev("gh-2026-0001", root_id="github:a/b", purpose="implementation",
             fclass="version-specific-behavior")
    del bad["quality"]["repro"]
    rep = run(tmp_path, evidence=[bad])
    assert "E010" in codes(rep)

def test_community_signal_needs_engagement(tmp_path):
    bad = ev("rd-2026-0001", root_id="thread:reddit:1",
             purpose="community-signal", fclass="community-sentiment")
    del bad["quality"]["engagement"]
    rep = run(tmp_path, evidence=[bad])
    assert "E011" in codes(rep)

def test_dedup_same_content_key(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a"),
        ev("nw-2026-0002", root_id="org:a")])
    assert "E008" in codes(rep)


# --- primary_source / root identity --------------------------------------

def test_primary_source_consistency_for_url_roots(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a",
           root_origin="https://somewhere-else.com", primary=True)])
    assert "E007" in codes(rep)

def test_primary_source_allowed_for_scheme_prefixed_root(tmp_path):
    """A paper fetched at its DOI resolver IS primary, though the strings differ."""
    rep = run(tmp_path, evidence=[
        ev("ac-2026-0001", root_id="doi:10.1234/xyz",
           url="https://doi.org/10.1234/xyz",
           root_origin="doi:10.1234/xyz", primary=True,
           fclass="scientific-finding", published="2025-01-01")])
    assert "E007" not in codes(rep)

def test_same_root_id_across_artifacts_is_one_origin(tmp_path):
    """README + commit + release from one repo = one root, not three."""
    impl = dict(purpose="implementation", tier=3,
                fclass="version-specific-behavior")
    rep = run(tmp_path,
              evidence=[ev("gh-2026-0001", root_id="github:acme/lib",
                           url="https://github.com/acme/lib/blob/sha/README.md",
                           claim="readme states feature x is supported",
                           quote="Feature X is supported.", **impl),
                        ev("gh-2026-0002", root_id="github:acme/lib",
                           url="https://github.com/acme/lib/releases/tag/v3",
                           claim="release notes state feature x shipped in v3",
                           quote="v3 ships Feature X.", **impl),
                        ev("gh-2026-0003", root_id="github:acme/lib",
                           url="https://github.com/acme/lib/commit/abc",
                           claim="commit implements feature x",
                           quote="implement feature X", **impl)],
              findings=[fd("F-001", cclass="implementation",
                           ev_ids=["gh-2026-0001", "gh-2026-0002",
                                   "gh-2026-0003"],
                           status="confirmed")])
    assert "F108" in codes(rep)  # 1 root, not 3 -> probable, not confirmed


# --- claim_class / purpose compatibility ----------------------------------

def test_claim_class_required(tmp_path):
    f = fd("F-001", ev_ids=[])
    del f["claim_class"]
    rep = run(tmp_path, findings=[f])
    assert "F112" in codes(rep)

def test_community_volume_cannot_confirm_a_fact_claim(tmp_path):
    """Regression: majority-purpose used to grade this against the wrong bar."""
    signal = dict(purpose="community-signal", tier=4,
                  fclass="community-sentiment")
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:sec", tier=1,
                           claim="company x reported 10B usd revenue for 2026",
                           quote="Total revenue for fiscal 2026 was $10.0 billion."),
                        ev("rd-2026-0002", root_id="thread:reddit:1",
                           claim="redditors discuss the revenue figure",
                           quote="Their 10B number looks inflated.", **signal),
                        ev("rd-2026-0003", root_id="thread:reddit:2",
                           claim="second thread discusses the revenue figure",
                           quote="Everyone is talking about the 10B figure.",
                           **signal)],
              findings=[fd("F-001", cclass="fact",
                           ev_ids=["of-2026-0001", "rd-2026-0002",
                                   "rd-2026-0003"],
                           status="confirmed")])
    # community-signal evidence is purpose-incompatible with a fact claim,
    # so it drops out of the counting set -> 1 root -> probable
    assert "F108" in codes(rep)
    assert "W112" in warn_codes(rep)

def test_opinion_evidence_never_cited_by_fact_claim(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("bl-2026-0001", root_id="person:x", tier=2,
                           purpose="opinion")],
              findings=[fd("F-001", cclass="fact", ev_ids=["bl-2026-0001"],
                           status="probable")])
    assert "F111" in codes(rep)

def test_opinion_claim_class_never_confirms(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("bl-2026-0001", root_id="person:a", tier=2,
                           purpose="opinion"),
                        ev("bl-2026-0002", root_id="person:b", tier=2,
                           purpose="opinion", claim="second expert prefers x",
                           quote="I prefer X.")],
              findings=[fd("F-001", cclass="opinion",
                           ev_ids=["bl-2026-0001", "bl-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)


# --- the ladder -----------------------------------------------------------

def test_single_root_caps_at_probable(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:a")],
              findings=[fd("F-001", ev_ids=["of-2026-0001"],
                           status="confirmed")])
    assert "F108" in codes(rep)

def test_stale_evidence_excluded_from_confirmed(tmp_path):
    stale = dict(fclass="pricing", modified="2025-01-01", published="2025-01-01",
                 fstate="stale", limitations="stale pricing data")
    evidence = [ev("of-2026-0001", root_id="org:a"),
                ev("nw-2026-0002", root_id="org:b", **stale)]
    rep = run(tmp_path, evidence=evidence,
              findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)
    rep2 = run(tmp_path, evidence=evidence,
               findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                            status="probable")])
    assert rep2.errors == []

def test_pricing_freshness_runs_on_modified_at(tmp_path):
    """Old publish date but recently revised -> fresh, on the modified_at clock."""
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", fclass="pricing",
           published="2020-01-01", modified="2026-08-01", fstate="fresh")])
    assert "E005" not in codes(rep)

def test_pricing_stale_when_never_revised(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", fclass="pricing",
           published="2020-01-01", modified=None, fstate="fresh")])
    assert "E005" in codes(rep)  # recomputes to stale via published_at fallback

def test_community_signal_bar_uses_measured_engagement(tmp_path):
    signal = dict(purpose="community-signal", tier=4,
                  fclass="community-sentiment")
    strong = [ev("rd-2026-0001", root_id="thread:reddit:1",
                 engagement={"primary": 1200, "primary_type": "upvotes",
                             "comments": 340, "community": "r/alpha"}, **signal),
              ev("rd-2026-0002", root_id="thread:reddit:2",
                 claim="users repeatedly ask for offline mode",
                 quote="Please add offline mode already.",
                 engagement={"primary": 480, "primary_type": "upvotes",
                             "comments": 90, "community": "r/beta"}, **signal)]
    rep = run(tmp_path, evidence=strong,
              findings=[fd("F-001", cclass="community-signal",
                           ev_ids=["rd-2026-0001", "rd-2026-0002"],
                           status="confirmed")])
    assert rep.errors == []
    weak = [dict(r, quality=dict(r["quality"],
                                 engagement=dict(r["quality"]["engagement"],
                                                 primary=3)))
            for r in strong]
    rep2 = run(tmp_path, evidence=weak,
               findings=[fd("F-001", cclass="community-signal",
                            ev_ids=["rd-2026-0001", "rd-2026-0002"],
                            status="confirmed")])
    assert "F108" in codes(rep2)  # below the volume threshold


def test_two_threads_in_one_community_are_not_spread(tmp_path):
    """Two threads in the same subreddit can share one origin — not spread."""
    signal = dict(purpose="community-signal", tier=4,
                  fclass="community-sentiment")
    same_place = [ev("rd-2026-0001", root_id="thread:reddit:1",
                     engagement={"primary": 1200, "primary_type": "upvotes",
                                 "community": "r/alpha"}, **signal),
                  ev("rd-2026-0002", root_id="thread:reddit:2",
                     claim="second thread in the same subreddit",
                     quote="Same problem here.",
                     engagement={"primary": 900, "primary_type": "upvotes",
                                 "community": "r/alpha"}, **signal)]
    rep = run(tmp_path, evidence=same_place,
              findings=[fd("F-001", cclass="community-signal",
                           ev_ids=["rd-2026-0001", "rd-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)

def test_implementation_needs_actual_run_not_just_maintainer_word(tmp_path):
    impl = dict(purpose="implementation", tier=3,
                fclass="version-specific-behavior")
    records = [ev("gh-2026-0001", root_id="github:a/b",
                  repro={"type": "maintainer-confirmed", "result": "yes it works"},
                  **impl),
               ev("web-2026-0002", root_id="person:c",
                  claim="setting FOO=1 fixes the crash on v2.3",
                  quote="export FOO=1 fixed it, confirmed on 2.3",
                  repro={"type": "maintainer-confirmed", "result": "confirmed"},
                  **impl)]
    rep = run(tmp_path, evidence=records,
              findings=[fd("F-001", cclass="implementation",
                           ev_ids=["gh-2026-0001", "web-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)
    records[0]["quality"]["repro"] = {"type": "actual-run",
                                      "command": "./repro.sh",
                                      "result": "reproduced on 2.3.0",
                                      "executed_at": "2026-08-14T09:00:00Z"}
    rep2 = run(tmp_path, evidence=records,
               findings=[fd("F-001", cclass="implementation",
                            ev_ids=["gh-2026-0001", "web-2026-0002"],
                            status="confirmed")])
    assert rep2.errors == []

def test_self_interest_cap(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:acme", self_ref=True),
                        ev("of-2026-0002", root_id="org:acme-labs",
                           claim="acme says its product is fastest",
                           quote="Our product is the fastest.", self_ref=True)],
              findings=[fd("F-001", ev_ids=["of-2026-0001", "of-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)


# --- shrink acknowledgment ------------------------------------------------

def test_narrowed_evidence_requires_acknowledgment(tmp_path):
    narrowed = ev("web-2026-0001", root_id="org:a", revision=2,
                  claim="enterprise segment revenue grew 40 percent",
                  quote="enterprise segment revenue grew 40% year over year",
                  limitations="claim narrowed from: revenue grew 40% globally")
    rep = run(tmp_path, evidence=[narrowed],
              findings=[fd("F-001", ev_ids=["web-2026-0001"],
                           status="probable")])
    assert "F113" in codes(rep)

def test_narrowed_evidence_with_current_acknowledgment_passes(tmp_path):
    narrowed = ev("web-2026-0001", root_id="org:a", revision=2,
                  claim="enterprise segment revenue grew 40 percent",
                  quote="enterprise segment revenue grew 40% year over year",
                  limitations="claim narrowed from: revenue grew 40% globally")
    rep = run(tmp_path, evidence=[narrowed],
              findings=[fd("F-001", ev_ids=["web-2026-0001"], status="probable",
                           acks={"web-2026-0001": 2})])
    assert rep.errors == []

def test_stale_acknowledgment_still_fails(tmp_path):
    narrowed = ev("web-2026-0001", root_id="org:a", revision=3,
                  claim="enterprise segment revenue grew 40 percent in emea",
                  quote="EMEA enterprise revenue grew 40%",
                  limitations="claim narrowed from: ...")
    rep = run(tmp_path, evidence=[narrowed],
              findings=[fd("F-001", ev_ids=["web-2026-0001"], status="probable",
                           acks={"web-2026-0001": 2})])
    assert "F113" in codes(rep)


# --- finding structure ----------------------------------------------------

def test_fact_requires_evidence(tmp_path):
    rep = run(tmp_path, findings=[fd("F-001", status="insufficient")])
    assert "F104" in codes(rep)

def test_orphan_finding(tmp_path):
    rep = run(tmp_path, findings=[
        fd("F-001", ftype="interpretation", status="insufficient")])
    assert "F105" in codes(rep)

def test_cites_unknown_evidence(tmp_path):
    rep = run(tmp_path, findings=[
        fd("F-001", ev_ids=["gh-2026-9999"], status="insufficient")])
    assert "F102" in codes(rep)

def test_rejected_evidence_in_no_finding(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("bl-2026-0001", root_id="person:a",
                           status="rejected")],
              findings=[fd("F-001", ev_ids=["bl-2026-0001"],
                           status="insufficient")])
    assert "F103" in codes(rep)

def test_derived_from_cycle(tmp_path):
    rep = run(tmp_path, findings=[
        fd("F-001", ftype="interpretation", derived=["F-002"]),
        fd("F-002", ftype="interpretation", derived=["F-001"])])
    assert "F107" in codes(rep)

def test_recommendation_may_not_cite_evidence_directly(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:a")],
              findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable"),
                        fd("F-002", ftype="recommendation",
                           ev_ids=["of-2026-0001"], derived=["F-001"],
                           status="probable")])
    assert "F114" in codes(rep)

def test_recommendation_needs_fact_in_closure(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("web-2026-0001", root_id="org:a")],
              findings=[
                  fd("F-001", ftype="interpretation",
                     ev_ids=["web-2026-0001"], status="probable"),
                  fd("F-002", ftype="recommendation", derived=["F-001"],
                     status="probable")])
    assert "F110" in codes(rep)


# --- contradictions -------------------------------------------------------

def contested_fixture(tmp_path, *, qualifier="holds only below 2.3.1",
                      listed=True, status="contested", affects=("F-001",)):
    evidence = [ev("of-2026-0001", root_id="org:acme"),
                ev("rd-2026-0002", root_id="thread:reddit:9",
                   claim="the crash still happens on 2.3.1", tier=4,
                   purpose="community-signal", fclass="community-sentiment",
                   quote="Still crashing on 2.3.1 for me.")]
    c = cx("C-001", ["of-2026-0001"], ["rd-2026-0002"], affects=list(affects))
    f = fd("F-001", ev_ids=["of-2026-0001"], status=status,
           contradictions=["C-001"] if listed else (), qualifier=qualifier)
    return run(tmp_path, evidence=evidence, findings=[f], contradictions=[c])

def test_contested_status_computed(tmp_path):
    assert contested_fixture(tmp_path).errors == []

def test_contested_requires_qualifier(tmp_path):
    rep = contested_fixture(tmp_path, qualifier="")
    assert "F109" in codes(rep)

def test_undeclared_link_is_a_warning_not_an_error(tmp_path):
    """Shared evidence alone must not force `contested` — it's advisory."""
    rep = contested_fixture(tmp_path, listed=False, status="probable",
                            affects=())
    assert "W204" in warn_codes(rep)
    assert rep.errors == []

def test_two_way_link_mismatch_is_an_error(tmp_path):
    rep = contested_fixture(tmp_path, affects=())
    assert "C206" in codes(rep)

def test_open_contradiction_needs_all_checks(tmp_path):
    evidence = [ev("of-2026-0001", root_id="org:a"),
                ev("rd-2026-0002", root_id="thread:reddit:1",
                   purpose="community-signal", fclass="community-sentiment",
                   claim="other side claim", quote="other side quote")]
    c = cx("C-001", ["of-2026-0001"], ["rd-2026-0002"], checks=("scope",),
           affects=["F-001"])
    rep = run(tmp_path, evidence=evidence,
              findings=[fd("F-001", ev_ids=["of-2026-0001"], status="contested",
                           contradictions=["C-001"], qualifier="q")],
              contradictions=[c])
    assert "C203" in codes(rep)

def test_one_sided_contradiction_is_not_a_contest(tmp_path):
    evidence = [ev("of-2026-0001", root_id="org:a"),
                ev("rd-2026-0002", root_id="thread:reddit:1",
                   status="unreachable", purpose="community-signal",
                   fclass="community-sentiment",
                   claim="other side claim", quote="other side quote",
                   limitations="thread deleted, archive missing")]
    c = cx("C-001", ["of-2026-0001"], ["rd-2026-0002"], affects=["F-001"])
    rep = run(tmp_path, evidence=evidence,
              findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable",
                           contradictions=["C-001"],
                           qualifier="an unverifiable counterclaim exists")],
              contradictions=[c])
    assert rep.errors == []


# --- derived findings -----------------------------------------------------

def test_recommendation_min_propagation(tmp_path):
    evidence = [ev("of-2026-0001", root_id="org:acme"),
                ev("rd-2026-0002", root_id="thread:reddit:9", tier=4,
                   purpose="community-signal", fclass="community-sentiment",
                   claim="crash persists on 2.3.1",
                   quote="Still crashing on 2.3.1."),
                ev("of-2026-0003", root_id="org:acme-docs",
                   claim="v2.2 is unaffected by the bug",
                   quote="2.2 does not exhibit the issue."),
                ev("nw-2026-0004", root_id="org:reuters", tier=2,
                   claim="independent testing shows v2.2 unaffected",
                   quote="tests show 2.2 unaffected")]
    c = cx("C-001", ["of-2026-0001"], ["rd-2026-0002"], affects=["F-001"])
    findings = [
        fd("F-001", ev_ids=["of-2026-0001"], status="contested",
           contradictions=["C-001"], qualifier="disputed above 2.3.0"),
        fd("F-002", ev_ids=["of-2026-0003", "nw-2026-0004"],
           status="confirmed"),
        fd("F-003", ftype="recommendation", derived=["F-001", "F-002"],
           status="contested")]
    rep = run(tmp_path, evidence=evidence, findings=findings,
              contradictions=[c])
    assert rep.errors == []


# --- second-audit regressions ---------------------------------------------

def test_event_root_and_org_root_are_one_voice(tmp_path):
    """A company's own press release and outlets relaying it are ONE source.

    Regression: `org:acme` and `event:acme:launch` are different strings, so
    they counted as two independent roots — reintroducing the press-release
    fan-out that constitution rule 5 exists to prevent.
    """
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:acme",
                           claim="acme launched product x on august 1 2026",
                           quote="Acme today announced the launch of Product X."),
                        ev("nw-2026-0002", root_id="event:acme:launch-2026-08-01",
                           tier=2,
                           claim="acme launched product x on august 1 2026",
                           quote="Acme has launched Product X, the company said.")],
              findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)


def test_event_root_still_independent_from_a_different_org(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("nw-2026-0001", root_id="event:acme:launch", tier=2),
                        ev("nw-2026-0002", root_id="org:independent-lab", tier=2,
                           claim="lab measured the same result",
                           quote="Our own measurement confirms it.")],
              findings=[fd("F-001", ev_ids=["nw-2026-0001", "nw-2026-0002"],
                           status="confirmed")])
    assert rep.errors == []


def test_origin_kind_must_match_source_type(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("ac-2026-0001", root_id="doi:10.1/x", origin_kind="github-artifact",
           fclass="scientific-finding", published="2025-01-01")])
    assert "E012" in codes(rep)


def test_affiliated_author_cannot_claim_independence(tmp_path):
    """An Acme employee's personal blog is not an independent voice."""
    rep = run(tmp_path, evidence=[
        ev("bl-2026-0001", root_id="person:john", self_ref=False,
           relation="employee", relation_entity="acme")])
    assert "E013" in codes(rep)


def test_affiliation_needs_the_entity_named(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("bl-2026-0001", root_id="person:john", self_ref=True,
           relation="employee", relation_entity="")])
    assert "E013" in codes(rep)


def test_retracted_source_cannot_count_toward_a_bar(tmp_path):
    """A retracted paper really does say what it says — verification passes.

    Tier alone never excluded it, so it could still carry a finding to
    `confirmed`. Eligibility has to be its own axis.
    """
    rep = run(tmp_path,
              evidence=[ev("ac-2026-0001", root_id="doi:10.1/a",
                           fclass="scientific-finding", published="2025-01-01"),
                        ev("ac-2026-0002", root_id="doi:10.1/b", tier=1,
                           fclass="scientific-finding", published="2025-01-01",
                           source_status="retracted",
                           limitations="retracted 2026-03; kept for audit trail",
                           claim="second paper reported the same effect",
                           quote="We observed the same effect.")],
              findings=[fd("F-001", ev_ids=["ac-2026-0001", "ac-2026-0002"],
                           status="confirmed")])
    assert "F108" in codes(rep)


def test_retracted_source_needs_a_limitations_note(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("ac-2026-0001", root_id="doi:10.1/a", fclass="scientific-finding",
           published="2025-01-01", source_status="retracted", limitations="")])
    assert "E014" in codes(rep)


def test_verified_requires_both_checks_to_have_passed(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", status="verified",
           semantic="does-not-support")])
    assert "E015" in codes(rep)


def test_actual_run_needs_something_to_show(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("gh-2026-0001", root_id="github:a/b", purpose="implementation",
           fclass="version-specific-behavior",
           repro={"type": "actual-run", "result": "works"})])
    assert "E010" in codes(rep)


def test_status_may_be_left_null_for_the_validator_to_compute(tmp_path):
    """Rule 3 says the model does not assign status; null is the honest input."""
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:acme"),
                        ev("nw-2026-0002", root_id="org:reuters", tier=2)],
              findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                           status=None)])
    assert rep.errors == []


def test_missing_run_manifest_fails(tmp_path):
    rep = run(tmp_path, evidence=[ev("of-2026-0001", root_id="org:a")],
              omit_manifest=True)
    assert "M301" in codes(rep)


def test_summary_cannot_name_an_unknown_finding(tmp_path):
    rep = run(tmp_path,
              evidence=[ev("of-2026-0001", root_id="org:a")],
              findings=[fd("F-001", ev_ids=["of-2026-0001"], status="probable")],
              run_json=manifest(summary_ids=["F-999"]))
    assert "M302" in codes(rep)


def test_gap_must_say_what_kind_and_what_was_tried(tmp_path):
    rep = run(tmp_path, gaps=[{"gap_id": "G-001",
                               "sub_question": "does X support Y?",
                               "kind": "made-up", "attempts": []}])
    assert "G401" in codes(rep) and "G402" in codes(rep)


def test_wellformed_gap_passes(tmp_path):
    rep = run(tmp_path, gaps=[{
        "gap_id": "G-001", "sub_question": "does X support Y?",
        "kind": "access-limited",
        "attempts": ["web-research: 4 query variants, relaxation exhausted",
                     "official-source-research: docs behind login"]}])
    assert rep.errors == []


def test_turkish_text_dedups_correctly(tmp_path):
    """Regression: ASCII-only normalization split 'İstanbul' from 'Istanbul'."""
    rep = run(tmp_path, evidence=[
        ev("nw-2026-0001", root_id="org:a",
           claim="şirket İstanbul ofisini kapattı",
           quote="Şirket İstanbul ofisini kapattı."),
        ev("nw-2026-0002", root_id="org:a",
           claim="Sirket Istanbul ofisini kapatti",
           quote="Sirket Istanbul ofisini kapatti.")])
    assert "E008" in codes(rep)


def test_number_variants_normalize_to_the_same_claim():
    """engine/dedup.md promises magnitude normalization; verify it exists.

    Not a dedup test: content_key includes the verbatim quote, and two outlets
    phrasing a figure differently are genuinely different records. What must
    hold is that the CLAIMS compare equal.
    """
    from normalize import norm_numbers, norm_text
    variants = ["pazar büyüklüğü 7,8 Mrd dolar",
                "pazar büyüklüğü 7.8 billion dolar",
                "pazar büyüklüğü 7,8 milyar dolar"]
    keys = {norm_text(norm_numbers(v)) for v in variants}
    assert len(keys) == 1, keys


def test_unicode_folding_covers_the_languages_we_collect_in():
    from normalize import norm_text
    for a, b in [("İstanbul", "Istanbul"), ("kapattı", "kapatti"),
                 ("café", "cafe"), ("München", "Munchen"),
                 ("Şirket", "Sirket"), ("Łódź", "Lodz")]:
        assert norm_text(a) == norm_text(b), (a, b, norm_text(a), norm_text(b))


# --- live-run feedback regressions (2026-08-16) ---------------------------

def test_cross_root_relay_warns_on_near_verbatim_quote(tmp_path):
    """Regression: a tier-3 blog relaying Apple's own guideline text, filed
    under a different root_id, produced zero warnings. Should now flag it as
    a likely-relay candidate for a human to re-check origin tracing on.
    """
    apple_quote = ("Apps may not use their own mechanisms to unlock content "
                  "or functionality, such as license keys, augmented reality "
                  "markers, QR codes, cryptocurrency wallets, and web-based "
                  "commerce systems.")
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:apple", claim="apple restricts external unlock mechanisms",
           quote=apple_quote),
        ev("bl-2026-0002", root_id="org:neonpay", tier=3,
           claim="neon summarizes apples external unlock restriction",
           quote=apple_quote + " (per Apple's App Store Review Guidelines.)")])
    assert "W020" in warn_codes(rep)

def test_cross_root_relay_silent_on_genuinely_different_quotes(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:apple",
           claim="apple restricts external unlock mechanisms",
           quote="Apps may not use their own mechanisms to unlock content."),
        ev("bl-2026-0002", root_id="org:neonpay", tier=3,
           claim="neon discusses a completely unrelated pricing topic",
           quote="Our subscription pricing changed in March for enterprise plans.")])
    assert "W020" not in warn_codes(rep)

def test_cross_root_relay_silent_on_short_quotes(tmp_path):
    """Guards against false positives on short common phrases."""
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a", claim="a states x",
           quote="This is not allowed."),
        ev("bl-2026-0002", root_id="org:b", tier=3, claim="b states y",
           quote="This is not allowed.")])
    assert "W020" not in warn_codes(rep)

def test_archive_coverage_warns_when_records_have_no_working_archive(tmp_path):
    rep = run(tmp_path, evidence=[
        ev("of-2026-0001", root_id="org:a",
           archive="archive-failed:wayback-unreachable",
           limitations="archive-failed: wayback unreachable at collection time")])
    assert "W021" in warn_codes(rep)

def test_archive_coverage_silent_when_all_archived(tmp_path):
    rep = run(tmp_path, evidence=[ev("of-2026-0001", root_id="org:a")])
    assert "W021" not in warn_codes(rep)

def test_regulatory_stale_flags_but_does_not_exclude(tmp_path):
    """Regression: a live, in-force regulation (no supersession) was excluded
    from `confirmed` for being 471 days past its effective date. Age alone is
    the wrong staleness signal for regulatory text -- supersession
    (quality.source_status) is the right one. Should now count toward the bar.
    """
    rep = run(tmp_path,
              evidence=[
                  ev("of-2026-0001", root_id="org:apple",
                     fclass="regulatory", published=None, modified=None,
                     effective="2025-05-01", fstate="stale",  # 471 days old, correctly stale
                     limitations="no visible published_at on this page"),
                  ev("nw-2026-0002", root_id="org:reuters", tier=2,
                     fclass="regulatory", published=None, modified=None,
                     effective="2025-05-01", fstate="stale",
                     claim="independent coverage confirms the same rule",
                     quote="Reuters independently confirms the same policy text.",
                     limitations="no visible published_at on this page")],
              findings=[fd("F-001", ev_ids=["of-2026-0001", "nw-2026-0002"],
                           status="confirmed")])
    # `flag`, not `exclude_from_confirmed`: correctly stale by age, but still
    # counts -- age since effective_at isn't the right staleness test for a
    # regulation that hasn't been superseded.
    assert rep.errors == []

def test_write_flag_persists_computed_status(tmp_path):
    d = tmp_path / "run"
    d.mkdir()
    evidence = [ev("of-2026-0001", root_id="org:acme")]
    findings = [fd("F-001", ev_ids=["of-2026-0001"], status=None)]
    (d / "evidence.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in evidence))
    (d / "findings.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in findings))
    (d / "gaps.jsonl").write_text("")
    (d / "run.json").write_text(json.dumps(manifest(summary_ids=["F-001"])))

    exit_code = vr.main([str(d), "--strict", "--write"])
    assert exit_code == 0
    written = json.loads((d / "findings.jsonl").read_text().strip())
    assert written["status"] == "probable"  # single root -> probable, and no longer null


# --- third-round audit regressions (2026-08-18) ----------------------------

def test_source_url_must_be_well_formed(tmp_path):
    bad = ev("of-2026-0001", root_id="org:a", url="not a url\nwith a newline")
    bad["provenance"]["root_origin"] = bad["source"]["url"]
    rep = run(tmp_path, evidence=[bad])
    assert "E017" in codes(rep)

def test_source_url_valid_https_passes(tmp_path):
    rep = run(tmp_path, evidence=[ev("of-2026-0001", root_id="org:a")])
    assert "E017" not in codes(rep)

def test_checked_at_cannot_predate_retrieved_at(tmp_path):
    bad = ev("of-2026-0001", root_id="org:a", retrieved="2026-08-15T00:00:00Z")
    bad["verification"]["checked_at"] = "2020-01-01T00:00:00Z"
    rep = run(tmp_path, evidence=[bad])
    assert "E018" in codes(rep)

def test_checked_at_after_retrieved_at_passes(tmp_path):
    good = ev("of-2026-0001", root_id="org:a", retrieved="2026-08-15T00:00:00Z")
    good["verification"]["checked_at"] = "2026-08-15T01:00:00Z"
    rep = run(tmp_path, evidence=[good])
    assert "E018" not in codes(rep)

def test_derived_provenance_matches_running_code(tmp_path):
    arch_v, engine_v, validator_v = vr.derived_provenance(ENGINE)
    assert arch_v == vr.ARCHITECTURE_VERSION
    assert engine_v == 2  # engine/freshness-rules.yaml's own `version:` field
    assert len(validator_v) == 12  # short content hash, not a free-typed string

def test_write_flag_corrects_manifest_provenance(tmp_path):
    """Regression: run.json's architecture/engine/validator version were
    self-declared with no way to catch a fabricated value
    (`architecture_version: 999, validator_version: "trust-me"` would pass
    silently). --write now stamps the validator-derived truth.
    """
    d = tmp_path / "run"
    d.mkdir()
    evidence = [ev("of-2026-0001", root_id="org:acme")]
    findings = [fd("F-001", ev_ids=["of-2026-0001"], status=None)]
    (d / "evidence.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in evidence))
    (d / "findings.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in findings))
    (d / "gaps.jsonl").write_text("")
    bogus = manifest(summary_ids=["F-001"])
    bogus["architecture_version"] = 999
    bogus["validator_version"] = "trust-me"
    (d / "run.json").write_text(json.dumps(bogus))

    vr.main([str(d), "--write"])
    written = json.loads((d / "run.json").read_text())
    assert written["architecture_version"] == vr.ARCHITECTURE_VERSION
    assert written["validator_version"] != "trust-me"
    assert len(written["validator_version"]) == 12
