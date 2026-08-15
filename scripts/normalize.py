#!/usr/bin/env python3
"""Shared normalization used by dedup, the validator, and update-research diffing.

One implementation, imported everywhere, so "same claim" means the same thing in
every stage. engine/dedup.md describes the rules; this file is their executable
form -- if the two ever disagree, this file is the bug.
"""

import re
import unicodedata

__all__ = ["norm_text", "norm_url", "norm_numbers", "content_key",
           "independence_key"]


# Letters that do NOT decompose into base + combining mark, so stripping marks
# alone leaves them unmatched. Turkish dotless i is the one that matters most
# here: "kapatti" typed on an ASCII keyboard must still match "kapatti".
ASCII_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "ß": "ss", "ø": "o", "Ø": "o", "đ": "d", "Đ": "d",
    "ł": "l", "Ł": "l", "æ": "ae", "Æ": "ae", "œ": "oe", "Œ": "oe",
    "þ": "th", "Þ": "th", "ð": "d", "Ð": "d", "ʼ": "", "’": "", "'": "",
})


def norm_text(text):
    """Case-, accent- and punctuation-insensitive form for claim/quote matching.

    Unicode-aware on purpose: the naive ASCII-only version silently mangles
    non-English content. "İstanbul"/"Istanbul", "café"/"cafe",
    "München"/"Munchen", "kapattı"/"kapatti" must all compare equal, or dedup
    fails exactly where a multilingual research run needs it most.
    """
    s = unicodedata.normalize("NFKC", str(text)).translate(ASCII_FOLD).casefold()
    # strip combining marks so accented variants collapse together
    s = "".join(ch for ch in unicodedata.normalize("NFD", s)
                if not unicodedata.combining(ch))
    s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


TRACKING_PARAMS = re.compile(
    r"^(utm_|fbclid|gclid|mc_cid|mc_eid|ref|ref_src|igshid|si|_ga)", re.I)


def norm_url(url):
    """Canonical URL form: https, no tracking params, no fragment, no trailing /."""
    from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
    try:
        parts = urlsplit(str(url).strip())
    except ValueError:
        return str(url).strip()
    if not parts.scheme:
        return str(url).strip()
    scheme = "https" if parts.scheme in ("http", "https") else parts.scheme
    netloc = parts.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query)
                       if not TRACKING_PARAMS.match(k)])
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((scheme, netloc, path, query, ""))


# Magnitude words seen in the languages this repo actually collects in.
# Deliberately narrow: a half-guessed multilingual parser that silently
# mis-scales a number is worse than one that leaves it alone.
MAGNITUDES = {
    "k": 1e3, "thousand": 1e3, "bin": 1e3, "tausend": 1e3, "mille": 1e3,
    "m": 1e6, "mn": 1e6, "million": 1e6, "millions": 1e6, "milyon": 1e6,
    "millionen": 1e6,
    "b": 1e9, "bn": 1e9, "billion": 1e9, "billions": 1e9, "milyar": 1e9,
    "mrd": 1e9, "milliarde": 1e9, "milliarden": 1e9, "milliard": 1e9,
    "t": 1e12, "trillion": 1e12, "trilyon": 1e12, "billionen": 1e12,
}

_NUM = re.compile(
    r"(?<![\w.])~?(\d{1,3}(?:[.,]\d{3})+|\d+)(?:[.,](\d+))?\s*"
    r"([a-zçğıöşü]+)?(?![\w])", re.I)


def _to_float(int_part, frac_part):
    """Resolve , and . as thousands vs decimal separators without guessing."""
    groups = re.split(r"[.,]", int_part)
    if len(groups) > 1 and all(len(g) == 3 for g in groups[1:]):
        whole = "".join(groups)            # 1.234.567 / 1,234,567 -> grouped
    else:
        whole = groups[0]
        if len(groups) > 1:                # 7,8 / 7.8 -> decimal
            frac_part = groups[1] if not frac_part else frac_part
    try:
        return float(f"{whole}.{frac_part or 0}")
    except ValueError:
        return None


def norm_numbers(text):
    """Rewrite magnitudes to a canonical scientific form for comparison.

    "7,8 Mrd" / "7.8 billion" / "~8B" all become comparable. Covers EN/TR/DE
    magnitude words and both separator conventions; anything outside that is
    left untouched rather than guessed at.
    """
    def repl(m):
        value = _to_float(m.group(1), m.group(2))
        if value is None:
            return m.group(0)
        word = (m.group(3) or "").lower()
        if word in MAGNITUDES:
            return f"{value * MAGNITUDES[word]:.6g}"
        if word:
            return f"{value:.6g} {word}"
        return f"{value:.6g}"
    return _NUM.sub(repl, str(text))


def content_key(claim, root_id, quote):
    """Cross-run identity (engine/dedup.md). Ids are run-local; this is not."""
    return (norm_text(norm_numbers(claim)),
            independence_key(root_id),
            norm_text(quote))


def independence_key(root_id):
    """Collapse root ids that are the same voice into one independence identity.

    `event:<entity>:<slug>` is an announcement BY `<entity>`. A company's own
    press release (`org:acme`) and five outlets relaying it
    (`event:acme:launch-2026`) are one source, not two -- counting them
    separately reintroduces exactly the press-release fan-out that constitution
    rule 5 exists to prevent.
    """
    s = str(root_id)
    if s.startswith("event:"):
        parts = s.split(":")
        if len(parts) >= 2 and parts[1]:
            return f"org:{parts[1]}"
    return s
