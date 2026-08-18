#!/usr/bin/env python3
"""Offline-deterministic validator for research-intelligence runs.

Usage:
    python3 validate_run.py <run_dir> [--engine ENGINE_DIR] [--strict]

Validates state/runs/<slug>/{evidence,findings,contradictions}.jsonl against
the contracts in engine/. Never touches the network (constitution rule 8):
archive_url is format-checked only, freshness uses max(retrieved_at) as the
reference clock, and finding status is recomputed from structure alone.

Exit codes: 0 = no errors (warnings allowed unless --strict), 1 = errors,
2 = cannot run (bad paths, unparseable files).
"""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("FATAL: pyyaml is required (pip install pyyaml)", file=sys.stderr)
    sys.exit(2)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalize import (norm_text, norm_numbers, independence_key,  # noqa: E402
                       content_key as _content_key)

SOURCE_PREFIX = {"web": "web", "github": "gh", "reddit": "rd", "blog": "bl",
                 "news": "nw", "academic": "ac", "official": "of", "social": "so"}
PURPOSES = {"fact", "implementation", "opinion", "community-signal"}
CLAIM_CLASSES = {"fact", "implementation", "community-signal", "opinion"}
FINDING_TYPES = {"fact", "interpretation", "recommendation"}
FINAL_VERIFY = {"verified", "rejected", "unreachable"}
RELEVANCE = {"high", "medium", "low"}
FRESH_STATES = {"fresh", "stale", "unknown"}
REPRO_TYPES = {"actual-run", "maintainer-confirmed"}
ORIGIN_KINDS = {"web-page", "github-artifact", "academic-paper", "press-release",
                "regulatory-filing", "community-thread", "social-post"}
# origin_kind must be plausible for the source type it came from. Keeps
# `academic` records from declaring themselves github artifacts, which would
# corrupt every downstream consumer of origin_kind.
ORIGIN_KIND_BY_TYPE = {
    "github": {"github-artifact"},
    "reddit": {"community-thread"},
    "social": {"social-post", "community-thread"},
    "academic": {"academic-paper"},
    "official": {"web-page", "press-release", "regulatory-filing"},
    "news": {"web-page", "press-release"},
    "blog": {"web-page"},
    "web": {"web-page", "press-release", "regulatory-filing"},
}
# Relation between the source and the entity a claim is about. `self_referential`
# is derived from this rather than asserted on its own, so "an Acme employee's
# personal blog" cannot quietly present itself as an independent voice.
SUBJECT_RELATIONS = {"owner", "employee", "maintainer", "affiliated",
                     "independent", "unknown"}
AFFILIATED_RELATIONS = {"owner", "employee", "maintainer", "affiliated"}
# Evidence whose source is retracted/superseded/removed is quote-verifiable but
# must never count toward a bar -- a retracted paper really does say what it
# says, which is exactly why tier alone cannot exclude it.
INELIGIBLE_SOURCE_STATUS = {"retracted", "superseded", "removed"}
SOURCE_STATUSES = {"current"} | INELIGIBLE_SOURCE_STATUS
VERIFY_MECHANICAL = {"found", "not-found", "unreachable"}
VERIFY_SEMANTIC = {"supports", "does-not-support", "not-checked"}
CHECKED_VIA = {"live", "archive", "none"}
# worst -> best; derived findings take the minimum over their basis
STATUS_ORDER = {"insufficient": 0, "contested": 1, "probable": 2, "confirmed": 3}

# Which evidence purposes count toward a finding's bar, keyed by claim_class.
# From engine/synthesis-contract.md's compatibility table.
PURPOSE_COMPATIBILITY = {
    "fact": {"fact", "implementation"},
    "implementation": {"implementation", "fact"},
    "community-signal": {"community-signal"},
    "opinion": {"opinion", "community-signal"},
}

# Minimum summed community engagement for a community-signal claim to reach
# `confirmed`. A starting default, NOT a discovered truth -- the right number
# differs between a niche subreddit and a mass-market product. Tune per context;
# it lives here rather than buried in a rule so it stays visible.
COMMUNITY_VOLUME_MIN = 100
# Distinct communities (not just distinct threads) required for spread. Two
# threads in one subreddit frequently share an origin; two communities rarely do.
COMMUNITY_MIN_COMMUNITIES = 2

EVIDENCE_ID_RE = re.compile(r"^(web|gh|rd|bl|nw|ac|of|so)-\d{4}-\d{4}$")
FINDING_ID_RE = re.compile(r"^F-\d{3,}$")
C_ID_RE = re.compile(r"^C-\d{3,}$")
GAP_ID_RE = re.compile(r"^G-\d{3,}$")
GAP_KINDS = {"no-evidence-exists", "access-limited", "bar-not-met",
             "out-of-scope"}
ARCHIVE_RE = re.compile(
    r"^(https?://(web\.archive\.org/web/|archive\.(today|ph|is)/)|archive-failed:)")
ROOT_ID_RE = re.compile(r"^(github|org|event|doi|person|thread):[^\s]+$")
URL_RE = re.compile(r"^https?://")
# source.url gets format-checked at the same rigor as archive_url and
# root_origin: http(s) scheme, no whitespace/control characters. It was
# previously required-present but never format-checked, even though it goes
# straight into a Markdown link in the rendered report -- a malformed or
# control-char-laced URL there is a rendering/injection risk, not just an
# untidy record.
SOURCE_URL_RE = re.compile(r"^https?://[^\s<>\"\x00-\x1f]+$")

EV_REQUIRED = [
    "claim", "claim_revision",
    "source.type", "source.title", "source.url", "source.archive_url",
    "source.retrieved_at", "source.method",
    "evidence.quote", "evidence.paraphrase",
    "provenance.root_id", "provenance.root_origin", "provenance.origin_kind",
    "provenance.primary_source", "provenance.self_referential",
    "provenance.subject_relation.relation",
    "quality.source_status",
    "verification.mechanical", "verification.semantic",
    "verification.checked_via", "verification.checked_at",
    "quality.tier", "quality.purpose",
    "quality.freshness.class", "quality.freshness.state", "quality.relevance",
    "verification_status", "limitations",
]
# date fields that must exist as keys (null allowed, with a limitations note)
EV_DATE_KEYS = ["published_at", "modified_at", "effective_at"]


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, code, msg):
        self.errors.append((code, msg))

    def warn(self, code, msg):
        self.warnings.append((code, msg))


def dig(record, dotted):
    cur = record
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None, False
        cur = cur[part]
    return cur, True


def parse_dt(value):
    if value is None:
        return None
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_jsonl(path, rep, label):
    if not path.exists():
        return []
    records = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            rep.error("PARSE", f"{label} line {lineno}: invalid JSON ({exc})")
    return records


def content_key(ev):
    """Cross-run identity per engine/dedup.md, via the shared normalizer."""
    return _content_key(ev.get("claim", ""),
                        dig(ev, "provenance.root_id")[0],
                        dig(ev, "evidence.quote")[0] or "")


# --------------------------------------------------------------------------
# Freshness
# --------------------------------------------------------------------------

def class_spec(fresh_rules, fclass):
    return fresh_rules["classes"].get(fclass, fresh_rules["defaults"])


def clock_value(ev, spec):
    """The date field this freshness class runs on, with documented fallback."""
    clock = spec.get("freshness_clock", "published_at")
    primary, _ = dig(ev, f"source.{clock}")
    if primary is not None:
        return primary
    if clock != "published_at":
        fallback, _ = dig(ev, "source.published_at")
        return fallback
    return None


def expected_freshness(ev, spec, ref_time):
    raw = clock_value(ev, spec)
    if raw is None:
        return "unknown"
    try:
        dt = parse_dt(raw)
    except ValueError:
        return "unknown"
    max_age = spec.get("max_age_days")
    if max_age is None:
        return "fresh"
    return "stale" if (ref_time - dt).days > max_age else "fresh"


def freshness_excluded(ev, fresh_rules):
    fclass, _ = dig(ev, "quality.freshness.class")
    fstate, _ = dig(ev, "quality.freshness.state")
    spec = class_spec(fresh_rules, fclass)
    if fstate == "stale":
        return spec.get("on_violation") == "exclude_from_confirmed"
    if fstate == "unknown":
        return spec.get("unknown_clock") == "exclude_from_confirmed"
    return False


# --------------------------------------------------------------------------
# Evidence checks
# --------------------------------------------------------------------------

def check_evidence(evidence, fresh_rules, rep):
    seen = set()
    ref_time = None
    for ev in evidence:
        ret, ok = dig(ev, "source.retrieved_at")
        if ok and ret:
            try:
                dt = parse_dt(ret)
                ref_time = dt if ref_time is None else max(ref_time, dt)
            except ValueError:
                rep.error("E004", f"{ev.get('evidence_id')}: retrieved_at not "
                                  f"ISO 8601: {ret!r}")

    for ev in evidence:
        rid = ev.get("evidence_id")
        if not rid or not EVIDENCE_ID_RE.match(str(rid)):
            rep.error("E001", f"evidence_id missing or malformed: {rid!r}")
            rid = rid or "<missing id>"
        elif rid in seen:
            rep.error("E001", f"duplicate evidence_id: {rid}")
        seen.add(rid)

        for field in EV_REQUIRED:
            val, ok = dig(ev, field)
            if not ok or val is None or (isinstance(val, str) and not val.strip()
                                         and field != "limitations"):
                rep.error("E002", f"{rid}: required field missing/empty: {field}")
        for key in EV_DATE_KEYS:
            if key not in ev.get("source", {}):
                rep.error("E002", f"{rid}: source.{key} key must exist "
                                  "(null allowed; see evidence-contract)")

        rev = ev.get("claim_revision")
        if rev is not None and (not isinstance(rev, int) or rev < 1):
            rep.error("E002", f"{rid}: claim_revision must be an int >= 1, "
                              f"got {rev!r}")

        stype, _ = dig(ev, "source.type")
        if stype is not None and stype not in SOURCE_PREFIX:
            rep.error("E002", f"{rid}: illegal source.type {stype!r}")
        elif stype and EVIDENCE_ID_RE.match(str(rid)) and \
                not str(rid).startswith(SOURCE_PREFIX[stype] + "-"):
            rep.error("E002", f"{rid}: id prefix does not match source.type {stype!r}")

        surl, ok = dig(ev, "source.url")
        if ok and surl and not SOURCE_URL_RE.match(str(surl)):
            rep.error("E017", f"{rid}: source.url is not a well-formed http(s) "
                              f"URL (no scheme, or contains whitespace/control "
                              f"characters): {surl!r}")

        purpose, _ = dig(ev, "quality.purpose")
        if purpose is not None and purpose not in PURPOSES:
            rep.error("E002", f"{rid}: illegal quality.purpose {purpose!r}")
        tier, _ = dig(ev, "quality.tier")
        if tier is not None and tier not in (1, 2, 3, 4, 5):
            rep.error("E002", f"{rid}: quality.tier must be int 1..5, got {tier!r}")
        rel, _ = dig(ev, "quality.relevance")
        if rel is not None and rel not in RELEVANCE:
            rep.error("E002", f"{rid}: illegal quality.relevance {rel!r}")
        status = ev.get("verification_status")
        if status == "pending":
            rep.error("E006", f"{rid}: still pending; a finished run has no "
                              "pending evidence (source-verify must resolve it)")
        elif status not in FINAL_VERIFY and status is not None:
            rep.error("E002", f"{rid}: illegal verification_status {status!r}")

        okind, _ = dig(ev, "provenance.origin_kind")
        if okind is not None and okind not in ORIGIN_KINDS:
            rep.error("E002", f"{rid}: illegal provenance.origin_kind {okind!r}")
        elif okind and stype in ORIGIN_KIND_BY_TYPE and \
                okind not in ORIGIN_KIND_BY_TYPE[stype]:
            rep.error("E012", f"{rid}: origin_kind {okind!r} is not valid for "
                              f"source.type {stype!r} (expected one of "
                              f"{sorted(ORIGIN_KIND_BY_TYPE[stype])})")

        # subject relation drives self_referential; asserting the boolean alone
        # let an affiliated author pass as an independent voice
        relation, ok = dig(ev, "provenance.subject_relation.relation")
        self_ref, _ = dig(ev, "provenance.self_referential")
        if ok and relation is not None:
            if relation not in SUBJECT_RELATIONS:
                rep.error("E002", f"{rid}: illegal subject_relation.relation "
                                  f"{relation!r}")
            else:
                expected_self = relation in AFFILIATED_RELATIONS
                if self_ref is not None and bool(self_ref) != expected_self:
                    rep.error("E013", f"{rid}: self_referential={self_ref} "
                                      f"contradicts subject_relation "
                                      f"{relation!r} (affiliated relations imply "
                                      "self_referential: true)")
                if relation in AFFILIATED_RELATIONS and \
                        not str(dig(ev, "provenance.subject_relation.entity")[0]
                                or "").strip():
                    rep.error("E013", f"{rid}: subject_relation {relation!r} "
                                      "requires the entity it is relative to")

        sstatus, ok = dig(ev, "quality.source_status")
        if ok and sstatus is not None and sstatus not in SOURCE_STATUSES:
            rep.error("E002", f"{rid}: illegal quality.source_status {sstatus!r}")
        elif sstatus in INELIGIBLE_SOURCE_STATUS and \
                not str(ev.get("limitations", "")).strip():
            rep.error("E014", f"{rid}: source_status {sstatus!r} requires a "
                              "limitations note explaining it")

        # verification block: the machine-readable form of source-verify's work
        mech, _ = dig(ev, "verification.mechanical")
        sem, _ = dig(ev, "verification.semantic")
        via, _ = dig(ev, "verification.checked_via")
        if mech is not None and mech not in VERIFY_MECHANICAL:
            rep.error("E002", f"{rid}: illegal verification.mechanical {mech!r}")
        if sem is not None and sem not in VERIFY_SEMANTIC:
            rep.error("E002", f"{rid}: illegal verification.semantic {sem!r}")
        if via is not None and via not in CHECKED_VIA:
            rep.error("E002", f"{rid}: illegal verification.checked_via {via!r}")
        if status == "verified" and not (mech == "found" and sem == "supports"):
            rep.error("E015", f"{rid}: verification_status 'verified' requires "
                              f"mechanical 'found' and semantic 'supports', "
                              f"got {mech!r}/{sem!r}")
        if status == "unreachable" and mech != "unreachable":
            rep.error("E015", f"{rid}: verification_status 'unreachable' requires "
                              f"verification.mechanical 'unreachable', got {mech!r}")
        if status in ("verified", "rejected") and via == "none":
            rep.error("E015", f"{rid}: a resolved verification must record "
                              "whether it checked the live source or the archive")

        # purpose-specific required structure
        if purpose == "implementation":
            rtype, ok = dig(ev, "quality.repro.type")
            if not ok or rtype not in REPRO_TYPES:
                rep.error("E010", f"{rid}: implementation evidence needs "
                                  f"quality.repro.type in {sorted(REPRO_TYPES)}, "
                                  f"got {rtype!r}")
            elif rtype == "actual-run":
                # otherwise `actual-run` is just a label the collector can type,
                # and it is the label that clears the implementation bar
                for field in ("command", "result", "executed_at"):
                    val, present = dig(ev, f"quality.repro.{field}")
                    if not present or not str(val or "").strip():
                        rep.error("E010", f"{rid}: repro.type 'actual-run' "
                                          f"requires quality.repro.{field} — "
                                          "a claimed run with nothing to show "
                                          "is a maintainer-confirmed at best")
        if purpose == "community-signal":
            eng, ok = dig(ev, "quality.engagement")
            if not ok or not isinstance(eng, dict) or not eng:
                rep.error("E011", f"{rid}: community-signal evidence needs a "
                                  "quality.engagement object")
            else:
                primary, has_p = dig(ev, "quality.engagement.primary")
                ptype, has_t = dig(ev, "quality.engagement.primary_type")
                if not has_p or not isinstance(primary, int):
                    rep.error("E011", f"{rid}: quality.engagement.primary must "
                                      "be an integer (the platform's headline "
                                      "metric)")
                if not has_t or not str(ptype or "").strip():
                    rep.error("E011", f"{rid}: quality.engagement.primary_type "
                                      "must name the metric (upvotes, points, "
                                      "likes) — different platforms' numbers are "
                                      "not interchangeable")
                comm, has_c = dig(ev, "quality.engagement.community")
                if not has_c or not str(comm or "").strip():
                    rep.error("E011", f"{rid}: quality.engagement.community must "
                                      "name the community (subreddit, forum) so "
                                      "spread can distinguish threads from "
                                      "communities")

        arch, ok = dig(ev, "source.archive_url")
        if ok and arch:
            if not ARCHIVE_RE.match(str(arch)):
                rep.error("E003", f"{rid}: archive_url not a recognized snapshot "
                                  f"URL or archive-failed marker: {arch!r}")
            elif str(arch).startswith("archive-failed:") and \
                    not str(ev.get("limitations", "")).strip():
                rep.error("E003", f"{rid}: archive-failed requires a limitations note")

        # dates
        ret, _ = dig(ev, "source.retrieved_at")
        try:
            ret_dt = parse_dt(ret)
        except (ValueError, TypeError):
            ret_dt = None
        for key in EV_DATE_KEYS:
            raw, _ = dig(ev, f"source.{key}")
            if raw is None:
                continue
            try:
                dt = parse_dt(raw)
            except ValueError:
                rep.error("E004", f"{rid}: source.{key} not ISO 8601: {raw!r}")
                continue
            if dt < datetime(1970, 1, 1, tzinfo=timezone.utc):
                rep.error("E004", f"{rid}: source.{key} implausibly old: {raw}")
            # effective_at may legitimately be in the future (scheduled changes)
            if key != "effective_at" and ret_dt is not None and dt > ret_dt:
                rep.error("E004", f"{rid}: source.{key} after retrieved_at")
        if dig(ev, "source.published_at")[0] is None and \
                not str(ev.get("limitations", "")).strip():
            rep.error("E004", f"{rid}: null published_at requires a limitations note")

        # verification.checked_at must be chronologically sane: source-verify
        # cannot have checked a quote before the source was even retrieved.
        # (Required-field presence was already checked; this checks ORDER --
        # "checked_at: 2037-01-01" against "retrieved_at: 2026-08-15" is
        # syntactically legal ISO 8601 and would otherwise pass silently.)
        checked_at, _ = dig(ev, "verification.checked_at")
        if checked_at:
            try:
                checked_dt = parse_dt(checked_at)
            except ValueError:
                rep.error("E018", f"{rid}: verification.checked_at not ISO "
                                  f"8601: {checked_at!r}")
            else:
                if ret_dt is not None and checked_dt < ret_dt:
                    rep.error("E018", f"{rid}: verification.checked_at "
                                      f"({checked_at}) is before "
                                      f"source.retrieved_at ({ret}) -- "
                                      "verification cannot predate collection")

        # freshness recomputation, using the class's declared clock
        fclass, _ = dig(ev, "quality.freshness.class")
        fstate, _ = dig(ev, "quality.freshness.state")
        if fstate is not None and fstate not in FRESH_STATES:
            rep.error("E005", f"{rid}: illegal freshness.state {fstate!r}")
        if fclass is not None:
            spec = fresh_rules["classes"].get(fclass)
            if spec is None:
                rep.error("E005", f"{rid}: freshness class {fclass!r} not defined "
                                  "in engine/freshness-rules.yaml")
            elif fstate in FRESH_STATES and ref_time is not None:
                expected = expected_freshness(ev, spec, ref_time)
                if expected != fstate:
                    rep.error("E005", f"{rid}: freshness.state is {fstate!r} but "
                                      f"recomputes to {expected!r} on clock "
                                      f"{spec.get('freshness_clock')}")

        # provenance
        root_id, _ = dig(ev, "provenance.root_id")
        if root_id is not None and not ROOT_ID_RE.match(str(root_id)):
            rep.error("E009", f"{rid}: root_id {root_id!r} does not match "
                              "<scope>:<entity>[:<event>] (engine/origin-tracing.md)")
        root, ok = dig(ev, "provenance.root_origin")
        primary, _ = dig(ev, "provenance.primary_source")
        url, _ = dig(ev, "source.url")
        # Equality check applies only to URL-shaped roots. A scheme-prefixed root
        # (doi:, press-release:, sec:) legitimately differs from source.url while
        # the record IS the root -- see engine/evidence-contract.md.
        if ok and root and primary is not None and url and URL_RE.match(str(root)):
            if bool(primary) != (str(root) == str(url)):
                rep.error("E007", f"{rid}: primary_source={primary} inconsistent "
                                  "with URL-shaped root_origin/source.url")

        if purpose in ("fact", "implementation") and tier == 5:
            rep.warn("W009", f"{rid}: tier-5 source used for {purpose} purpose; "
                             "cannot be load-bearing")

    dupes = Counter(content_key(ev) for ev in evidence)
    for key, n in dupes.items():
        if n > 1 and key[0]:
            rep.error("E008", f"dedup violation: {n} records share the same "
                              f"content key (claim, root_id, quote): claim "
                              f"{key[0][:60]!r}")
    return ref_time


# --------------------------------------------------------------------------
# Status recomputation (the ladder, engine/confidence-rules.md)
# --------------------------------------------------------------------------

def counting_set(verified, claim_class, fresh_rules):
    """Verified evidence eligible to count toward a bar.

    Excludes purpose-incompatible records, freshness-excluded records, and
    records whose source has been retracted/superseded/removed -- the last of
    which verify cleanly (the retracted paper really does say that) and would
    otherwise sail through on tier alone.
    """
    allowed = PURPOSE_COMPATIBILITY.get(claim_class, set())
    return [ev for ev in verified
            if dig(ev, "quality.purpose")[0] in allowed
            and dig(ev, "quality.source_status")[0] not in INELIGIBLE_SOURCE_STATUS
            and not freshness_excluded(ev, fresh_rules)]


def roots_of(records):
    """Independence identities, after collapsing event roots into their org."""
    return {independence_key(dig(ev, "provenance.root_id")[0])
            for ev in records}


def communities_of(records):
    return {str(dig(ev, "quality.engagement.community")[0] or "").strip().lower()
            for ev in records
            if str(dig(ev, "quality.engagement.community")[0] or "").strip()}


def quality_bar_met(claim_class, counting):
    """Bar matrix from engine/ranking.md, keyed by the FINDING's claim_class."""
    if not counting:
        return False
    # self-interest cap: need at least one non-affiliated record
    if not any(dig(ev, "provenance.self_referential")[0] is False
               for ev in counting):
        return False
    if claim_class == "opinion":
        return False  # opinion never reaches confirmed (constitution rule 4)
    if claim_class == "fact":
        return any((dig(ev, "quality.tier")[0] or 5) <= 2 for ev in counting)
    if claim_class == "implementation":
        sub = [ev for ev in counting if (dig(ev, "quality.tier")[0] or 5) <= 3]
        return len(roots_of(sub)) >= 2 and \
            any(dig(ev, "quality.repro.type")[0] == "actual-run" for ev in sub)
    if claim_class == "community-signal":
        # Volume counts the platform's headline metric only. Summing upvotes and
        # comment counts together produces a number that means nothing.
        total = sum(dig(ev, "quality.engagement.primary")[0] or 0
                    for ev in counting
                    if isinstance(dig(ev, "quality.engagement.primary")[0], int))
        # Spread needs more than two threads in one place: two threads in the
        # same subreddit can both descend from one viral post.
        return (total >= COMMUNITY_VOLUME_MIN
                and len(communities_of(counting)) >= COMMUNITY_MIN_COMMUNITIES)
    return False


def open_contest(finding, contradictions_by_id, ev_by_id):
    """True iff a listed contradiction is open with verified evidence on BOTH sides."""
    for cid in finding.get("contradictions") or []:
        c = contradictions_by_id.get(cid)
        if not c or c.get("resolution") != "open":
            continue
        sides_verified = []
        for side in ("side_a", "side_b"):
            ids = (c.get(side) or {}).get("evidence_ids") or []
            sides_verified.append(any(
                ev_by_id.get(i, {}).get("verification_status") == "verified"
                for i in ids))
        if all(sides_verified):
            return True
    return False


def direct_status(finding, ev_by_id, contradictions_by_id, fresh_rules):
    cited = [ev_by_id[i] for i in finding.get("evidence_ids") or []
             if i in ev_by_id]
    verified = [ev for ev in cited
                if ev.get("verification_status") == "verified"]
    if open_contest(finding, contradictions_by_id, ev_by_id):
        return "contested"
    counting = counting_set(verified, finding.get("claim_class"), fresh_rules)
    if len(roots_of(counting)) >= 2 and \
            quality_bar_met(finding.get("claim_class"), counting):
        return "confirmed"
    if verified:
        return "probable"
    return "insufficient"


def compute_statuses(findings, ev_by_id, contradictions_by_id, fresh_rules, rep):
    by_id = {f.get("finding_id"): f for f in findings}
    computed = {}
    in_cycle = set()

    def visit(fid, stack):
        if fid in computed:
            return computed[fid]
        if fid in stack:
            in_cycle.update(stack[stack.index(fid):] + [fid])
            return None
        f = by_id.get(fid)
        if f is None:
            return None
        stack.append(fid)
        basis = []
        if f.get("evidence_ids") or f.get("type") == "fact":
            basis.append(direct_status(f, ev_by_id, contradictions_by_id,
                                       fresh_rules))
        if f.get("type") in ("interpretation", "recommendation"):
            for dep in f.get("derived_from") or []:
                dep_status = visit(dep, stack)
                if dep_status is not None:
                    basis.append(dep_status)
        stack.pop()
        if fid in in_cycle:
            return None
        status = (min(basis, key=lambda s: STATUS_ORDER[s])
                  if basis else "insufficient")
        computed[fid] = status
        return status

    for f in findings:
        visit(f.get("finding_id"), [])
    for fid in sorted(in_cycle):
        rep.error("F107", f"{fid}: derived_from chain contains a cycle")
        computed.pop(fid, None)
    return computed


# --------------------------------------------------------------------------
# Finding + contradiction checks
# --------------------------------------------------------------------------

def check_findings(findings, evidence, contradictions, fresh_rules, rep):
    ev_by_id = {ev.get("evidence_id"): ev for ev in evidence}
    c_by_id = {c.get("c_id"): c for c in contradictions}
    f_ids = set()
    by_id = {}

    for f in findings:
        fid = f.get("finding_id")
        if not fid or not FINDING_ID_RE.match(str(fid)):
            rep.error("F101", f"finding_id missing or malformed: {fid!r}")
            continue
        if fid in f_ids:
            rep.error("F101", f"duplicate finding_id: {fid}")
        f_ids.add(fid)
        by_id[fid] = f

    for f in findings:
        fid = f.get("finding_id", "<missing id>")
        ftype = f.get("type")
        cclass = f.get("claim_class")
        if ftype not in FINDING_TYPES:
            rep.error("F101", f"{fid}: illegal type {ftype!r}")
            continue
        if cclass not in CLAIM_CLASSES:
            rep.error("F112", f"{fid}: claim_class missing or illegal "
                              f"({cclass!r}); it declares which quality bar "
                              "applies and is never inferred from evidence")
            continue
        if not str(f.get("statement", "")).strip():
            rep.error("F101", f"{fid}: empty statement")

        ev_ids = f.get("evidence_ids") or []
        derived = f.get("derived_from") or []
        allowed_purposes = PURPOSE_COMPATIBILITY.get(cclass, set())

        for eid in ev_ids:
            ev = ev_by_id.get(eid)
            if ev is None:
                rep.error("F102", f"{fid}: cites unknown evidence {eid}")
                continue
            vs = ev.get("verification_status")
            if vs == "rejected":
                rep.error("F103", f"{fid}: cites REJECTED evidence {eid}; "
                                  "rejected evidence appears in no finding")
            elif vs != "verified":
                rep.error("F103", f"{fid}: cites non-verified evidence {eid} "
                                  f"({vs!r})")
            purpose = dig(ev, "quality.purpose")[0]
            if purpose == "opinion" and cclass == "fact":
                rep.error("F111", f"{fid}: claim_class 'fact' may not cite "
                                  f"opinion evidence {eid} (constitution rule 4)")
            elif purpose not in allowed_purposes:
                rep.warn("W112", f"{fid}: evidence {eid} has purpose {purpose!r}, "
                                 f"incompatible with claim_class {cclass!r} — "
                                 "cited for context, does not count toward the bar")

        # shrink acknowledgment (constitution rule 6)
        acks = f.get("acknowledged_revisions") or {}
        if not isinstance(acks, dict):
            rep.error("F113", f"{fid}: acknowledged_revisions must be an object "
                              "{evidence_id: claim_revision}")
            acks = {}
        for eid in ev_ids:
            ev = ev_by_id.get(eid)
            if ev is None:
                continue
            rev = ev.get("claim_revision", 1)
            if isinstance(rev, int) and rev > 1:
                if acks.get(eid) != rev:
                    rep.error("F113", f"{fid}: cites {eid} at claim_revision "
                                      f"{rev} (narrowed by shrink) but "
                                      f"acknowledged_revisions says "
                                      f"{acks.get(eid)!r} — the finding must be "
                                      "re-synthesized against the narrowed claim")

        if ftype == "fact" and not ev_ids:
            rep.error("F104", f"{fid}: fact finding requires >=1 evidence_id")
        if ftype == "recommendation" and ev_ids:
            rep.error("F114", f"{fid}: recommendation findings may not cite "
                              "evidence directly — a recommendation is an "
                              "inference; use derived_from")
        if not ev_ids and not derived:
            rep.error("F105", f"{fid}: orphan finding (no evidence_ids and no "
                              "derived_from)")
        for dep in derived:
            if dep not in by_id:
                rep.error("F106", f"{fid}: derived_from references unknown "
                                  f"finding {dep}")

        listed = f.get("contradictions") or []
        for cid in listed:
            c = c_by_id.get(cid)
            if c is None:
                rep.error("C205", f"{fid}: lists unknown contradiction {cid}")
            elif fid not in (c.get("affects_findings") or []):
                rep.error("C206", f"{fid}: lists {cid} but {cid}'s "
                                  "affects_findings does not name it "
                                  "(link must be declared on both sides)")
        if listed and not str(f.get("qualifier", "")).strip():
            rep.error("F109", f"{fid}: contradictions listed but qualifier "
                              "is empty (structural requirement)")

    computed = compute_statuses(findings, ev_by_id, c_by_id, fresh_rules, rep)

    def closure(fid, acc):
        for dep in (by_id.get(fid, {}).get("derived_from") or []):
            if dep in by_id and dep not in acc:
                acc.add(dep)
                closure(dep, acc)
        return acc

    for f in findings:
        fid = f.get("finding_id")
        if f.get("type") != "recommendation" or fid not in by_id:
            continue
        chain = closure(fid, set())
        if not any(by_id[d].get("type") == "fact"
                   and computed.get(d) in ("confirmed", "probable")
                   for d in chain):
            rep.error("F110", f"{fid}: recommendation closure contains no fact "
                              "finding with verified evidence (gap-born advice "
                              "belongs in the report gaps section)")

    for f in findings:
        fid = f.get("finding_id")
        if fid not in computed:
            continue
        written = f.get("status")
        if written is None:
            # Constitution rule 3 says the model does not assign status. Leaving
            # it null is the honest expression of that: the validator computes it
            # and the renderer uses the computed value.
            f["status"] = computed[fid]
        elif written != computed[fid]:
            rep.error("F108", f"{fid}: status is {written!r} but the ladder "
                              f"recomputes {computed[fid]!r}")

    # two-way contradiction linkage + evidence-overlap advisory
    for c in contradictions:
        cid = c.get("c_id")
        for fid in c.get("affects_findings") or []:
            if fid not in by_id:
                rep.error("C207", f"{cid}: affects_findings names unknown "
                                  f"finding {fid}")
            elif cid not in (by_id[fid].get("contradictions") or []):
                rep.error("C206", f"{cid}: affects_findings names {fid} but that "
                                  "finding does not list this contradiction")
        if c.get("resolution") != "open":
            continue
        side_ids = set()
        for side in ("side_a", "side_b"):
            side_ids.update((c.get(side) or {}).get("evidence_ids") or [])
        for f in findings:
            fid = f.get("finding_id")
            if set(f.get("evidence_ids") or []) & side_ids and \
                    cid not in (f.get("contradictions") or []):
                # Advisory, not an error: shared evidence does not prove the
                # contradiction bears on this finding (engine/conflict-resolution.md).
                rep.warn("W204", f"{fid}: shares evidence with open contradiction "
                                 f"{cid} but does not list it — intended?")


def check_contradictions(contradictions, evidence, rep):
    ev_ids = {ev.get("evidence_id") for ev in evidence}
    seen = set()
    for c in contradictions:
        cid = c.get("c_id")
        if not cid or not C_ID_RE.match(str(cid)):
            rep.error("C201", f"c_id missing or malformed: {cid!r}")
            continue
        if cid in seen:
            rep.error("C201", f"duplicate c_id: {cid}")
        seen.add(cid)
        if c.get("resolution") not in ("open", "resolved"):
            rep.error("C201", f"{cid}: illegal resolution "
                              f"{c.get('resolution')!r}")
        for side in ("side_a", "side_b"):
            for eid in (c.get(side) or {}).get("evidence_ids") or []:
                if eid not in ev_ids:
                    rep.error("C202", f"{cid}: {side} references unknown "
                                      f"evidence {eid}")
        if c.get("resolution") == "open":
            done = set(c.get("checks_done") or [])
            missing = {"scope", "supersession", "derivation"} - done
            if missing:
                rep.error("C203", f"{cid}: open contradiction missing checks: "
                                  f"{sorted(missing)}")
        if c.get("resolution") == "resolved" and \
                not str(c.get("resolution_note", "")).strip():
            rep.error("C201", f"{cid}: resolved without a resolution_note")


# --------------------------------------------------------------------------
# Run manifest + gaps
# --------------------------------------------------------------------------

MANIFEST_REQUIRED = ["run_id", "workflow", "started_at", "architecture_version",
                     "engine_version", "validator_version", "source_skills"]

# Bumped only when ARCHITECTURE.md's locked rule set changes -- the single
# source of truth for run.json's architecture_version, not something a model
# or a hand-written run.json gets to declare freely.
ARCHITECTURE_VERSION = 1


def derived_provenance(engine_dir):
    """The three run.json provenance fields the validator can actually vouch
    for. Self-declared values (constitution's own worry: `architecture_version:
    999, validator_version: "trust-me"` would previously pass unchallenged)
    are replaced with values derived from the running code, not typed by
    whoever wrote run.json:

    - architecture_version: the constant above.
    - engine_version: read from engine/freshness-rules.yaml's own `version`
      field -- one source of truth, not a second number to keep in sync.
    - validator_version: a content hash of THIS script, computed fresh every
      run. Offline (no git dependency), and it changes iff the validator's
      actual logic changes -- which is what "which validator produced this"
      should mean.
    """
    engine_version = None
    fresh_path = Path(engine_dir) / "freshness-rules.yaml"
    if fresh_path.exists():
        engine_version = yaml.safe_load(fresh_path.read_text()).get("version")
    validator_version = hashlib.sha256(
        Path(__file__).read_bytes()).hexdigest()[:12]
    return ARCHITECTURE_VERSION, engine_version, validator_version


def check_manifest(manifest, findings, rep):
    """The manifest answers 'which rules produced this report?' six months on."""
    if manifest is None:
        rep.error("M301", "run.json missing — without it a finished run cannot "
                          "say which architecture, engine rules, validator or "
                          "source skills produced it")
        return
    for field in MANIFEST_REQUIRED:
        if field not in manifest or manifest[field] in (None, "", []):
            rep.error("M301", f"run.json: required field missing/empty: {field}")
    f_ids = {f.get("finding_id") for f in findings}
    by_id = {f.get("finding_id"): f for f in findings}
    summary_ids = manifest.get("summary_finding_ids") or []
    if not isinstance(summary_ids, list):
        rep.error("M302", "run.json: summary_finding_ids must be a list")
        return
    for fid in summary_ids:
        if fid not in f_ids:
            rep.error("M302", f"run.json: summary_finding_ids names unknown "
                              f"finding {fid} — the renderer would emit an "
                              "empty or broken summary")
        elif by_id[fid].get("type") == "recommendation":
            rep.warn("W302", f"run.json: summary cites recommendation {fid}; "
                             "summaries normally lead with findings, not advice")


def check_gaps(gaps, rep):
    """Gaps render into the report, so they are data, not prose (rule 10)."""
    seen = set()
    for g in gaps:
        gid = g.get("gap_id")
        if not gid or not GAP_ID_RE.match(str(gid)):
            rep.error("G401", f"gap_id missing or malformed: {gid!r}")
            continue
        if gid in seen:
            rep.error("G401", f"duplicate gap_id: {gid}")
        seen.add(gid)
        if not str(g.get("sub_question", "")).strip():
            rep.error("G401", f"{gid}: sub_question is required")
        kind = g.get("kind")
        if kind not in GAP_KINDS:
            rep.error("G401", f"{gid}: kind must be one of {sorted(GAP_KINDS)}, "
                              f"got {kind!r} — 'nothing exists' and 'we could "
                              "not reach it' read very differently in a report")
        if not (g.get("attempts") or []):
            rep.error("G402", f"{gid}: attempts must record what was tried, "
                              "otherwise a gap is indistinguishable from a "
                              "search nobody ran")


# --------------------------------------------------------------------------
# Cross-root relay heuristic + archive coverage (warnings only, never errors --
# constitution rule 9's "no NLP judgment becomes structural fact" applies here too)
# --------------------------------------------------------------------------

QUOTE_OVERLAP_MIN_WORDS = 8
QUOTE_OVERLAP_THRESHOLD = 0.75


def quote_overlap_ratio(a, b):
    """Containment overlap: how much of the SMALLER quote's word set appears in
    the other. Catches near-verbatim relay even when lengths differ -- a blog
    excerpting one sentence from a page another record quotes in full still
    scores high, where a plain Jaccard ratio would not.
    """
    wa = set(norm_text(a).split())
    wb = set(norm_text(b).split())
    if len(wa) < QUOTE_OVERLAP_MIN_WORDS or len(wb) < QUOTE_OVERLAP_MIN_WORDS:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def check_cross_root_relay(evidence, rep):
    """Flag pairs assigned to DIFFERENT canonical roots whose quotes overlap
    heavily -- likely one relaying the other, which means they are not actually
    independent and root_id assignment needs a second look (engine/origin-
    tracing.md). This is a heuristic, not proof: it fires on high textual
    overlap, not on confirmed derivation, so it is a warning forever, never an
    error. Confirmed against a real run where a tier-3 blog quoted a tier-1
    source's guideline text near-verbatim under a different root_id -- nothing
    upstream of this check would have caught a wrong root_id, only a correct
    one happened to save that run.
    """
    for i, a in enumerate(evidence):
        ra = dig(a, "provenance.root_id")[0]
        if ra is None:
            continue
        ra = independence_key(ra)
        for b in evidence[i + 1:]:
            rb = dig(b, "provenance.root_id")[0]
            if rb is None or independence_key(rb) == ra:
                continue
            ratio = quote_overlap_ratio(dig(a, "evidence.quote")[0] or "",
                                        dig(b, "evidence.quote")[0] or "")
            if ratio >= QUOTE_OVERLAP_THRESHOLD:
                rep.warn("W020", f"{a.get('evidence_id')} and {b.get('evidence_id')} "
                                 f"share {ratio:.0%} of their (smaller) quote's words "
                                 f"but sit under different roots ({ra!r} vs "
                                 f"{independence_key(rb)!r}) -- one may be relaying "
                                 "the other; re-check origin tracing before counting "
                                 "them as independent")


def check_archive_coverage(evidence, rep):
    """Individual archive-failed markers are legal (evidence-contract.md) and
    each carries its own limitations note -- but nobody reads N scattered notes
    to notice a run-wide pattern. Surface it once, at the run level.
    """
    failed = [e for e in evidence
              if str(dig(e, "source.archive_url")[0] or "").startswith("archive-failed:")]
    if failed and evidence:
        rep.warn("W021", f"{len(failed)}/{len(evidence)} evidence records have no "
                         "working archive -- this run's citations for those records "
                         "cannot be re-verified if the live source changes or "
                         "disappears before anyone rechecks it")


def validate(run_dir, engine_dir):
    rep = Report()
    run_dir = Path(run_dir)
    rules_path = Path(engine_dir) / "freshness-rules.yaml"
    if not run_dir.is_dir():
        print(f"FATAL: run dir not found: {run_dir}", file=sys.stderr)
        sys.exit(2)
    if not rules_path.exists():
        print(f"FATAL: freshness rules not found: {rules_path}", file=sys.stderr)
        sys.exit(2)
    fresh_rules = yaml.safe_load(rules_path.read_text())

    evidence = load_jsonl(run_dir / "evidence.jsonl", rep, "evidence.jsonl")
    findings = load_jsonl(run_dir / "findings.jsonl", rep, "findings.jsonl")
    contradictions = load_jsonl(run_dir / "contradictions.jsonl", rep,
                                "contradictions.jsonl")
    gaps = load_jsonl(run_dir / "gaps.jsonl", rep, "gaps.jsonl")

    manifest_path = run_dir / "run.json"
    manifest = None
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text())
        except json.JSONDecodeError as exc:
            rep.error("PARSE", f"run.json: invalid JSON ({exc})")

    check_evidence(evidence, fresh_rules, rep)
    check_contradictions(contradictions, evidence, rep)
    check_findings(findings, evidence, contradictions, fresh_rules, rep)
    check_gaps(gaps, rep)
    check_manifest(manifest, findings, rep)
    check_cross_root_relay(evidence, rep)
    check_archive_coverage(evidence, rep)
    # findings is returned too (not just its count): compute_statuses fills any
    # null `status` field in place, and --write in main() needs those mutations.
    return rep, len(evidence), len(findings), len(contradictions), len(gaps), findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir")
    ap.add_argument("--engine",
                    default=str(Path(__file__).resolve().parent.parent / "engine"))
    ap.add_argument("--strict", action="store_true",
                    help="treat warnings as errors")
    ap.add_argument("--write", action="store_true",
                    help="persist the validator-computed status back to "
                         "findings.jsonl (constitution rule 3: the model never "
                         "assigns status, but something has to write the value "
                         "the renderer reads -- this is that something)")
    args = ap.parse_args(argv)

    rep, n_ev, n_f, n_c, n_g, findings = validate(args.run_dir, args.engine)
    for code, msg in rep.errors:
        print(f"ERROR {code}: {msg}")
    for code, msg in rep.warnings:
        print(f"WARN  {code}: {msg}")
    failed = bool(rep.errors) or (args.strict and rep.warnings)
    print(f"--- {n_ev} evidence, {n_f} findings, {n_c} contradictions, "
          f"{n_g} gaps | {len(rep.errors)} errors, {len(rep.warnings)} warnings "
          f"| {'FAIL' if failed else 'PASS'}")
    if args.write:
        findings_path = Path(args.run_dir) / "findings.jsonl"
        findings_path.write_text(
            "".join(json.dumps(f) + "\n" for f in findings))
        print(f"--write: computed status persisted to {findings_path}"
              + (" (note: run had errors — computed values may rest on "
                 "incomplete data)" if rep.errors else ""))

        manifest_path = Path(args.run_dir) / "run.json"
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text())
            arch_v, engine_v, validator_v = derived_provenance(args.engine)
            manifest["architecture_version"] = arch_v
            manifest["engine_version"] = engine_v
            manifest["validator_version"] = validator_v
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
            print(f"--write: run.json provenance set from the running "
                  f"validator (architecture {arch_v}, engine {engine_v}, "
                  f"validator {validator_v}) — not self-declared")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
