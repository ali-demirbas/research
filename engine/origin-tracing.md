# Origin Tracing

Ten news sites rewriting one press release look like ten sources but are **one** (constitution §5). Independence is counted over **`root_id`**, never over URLs.

Origin tracing runs at collection time (network allowed). Its output is three fields: `provenance.root_id`, `provenance.root_origin`, `provenance.primary_source`.

## Two different fields

- **`root_origin`** — a *locator*: where the assertion sits at its origin. A URL, or a scheme-prefixed identifier when no URL exists.
- **`root_id`** — an *independence identity*: which entity-and-event this comes from. This is what gets counted.

The distinction exists because the same voice speaks in many places. A project's README, a commit in it, and its release notes are three URLs and one voice. A company's blog post and its CEO's interview on a podcast are two URLs and one voice. Counting those as independent corroboration is the single easiest way to manufacture false confidence.

## Step 1 — Detect derivativeness

Signals that a source is relaying someone else's claim:

- Attribution phrases: "according to", "X announced", "as reported by", "in a blog post / press release / paper".
- Wire/agency credits: AP, Reuters, AFP, PRNewswire, Business Wire.
- Near-identical phrasing across outlets in a narrow time window.
- A link or citation pointing at an earlier statement of the same claim.
- Quotes of a person/org that plainly originated elsewhere (earnings call, keynote, filing).

No signal → the source is the origin: `root_origin = source.url`, `primary_source = true`.

## Step 2 — Follow the chain to the root

While the current source attributes the claim onward, fetch the attributed source and repeat. Stop at the **root**: the entity that first put the claim into the world.

- Prefer recording the root itself as an additional evidence record — usually higher tier and primary.
- Chain depth cap: 4 hops. Beyond that, keep the deepest reached point as root and note the cut in `limitations`.

## Step 3 — Assign `root_id`

Format: `<scope>:<entity>[:<event>]`.

| Case | `root_id` | Note |
|---|---|---|
| The **project** speaking in its own repo | `github:<owner>/<repo>` | README, docs, code, releases, commits, maintainer statements — **all one root.** The project is one voice regardless of which artifact you quote. |
| A **third party** speaking in someone else's repo | `person:<username>` | An outside user's issue or comment is that user's voice, not the project's. Two unaffiliated users independently reporting the same bug are two roots; collapsing them into `github:owner/repo` would erase real corroboration. Which one applies is decided by *who is speaking*, not by *where it was posted*. |
| An organization speaking about itself | `org:<canonical-name>` | Blog, docs, press release, exec interview — one root when the claim is about that org. |
| An announcement covered by many outlets | `event:<org>:<slug-or-date>` | Every relay of the same announcement shares this. |
| Academic paper | `doi:<doi>` | The paper is its own entity; preprint and published version of the same work share it. |
| Independent individual | `person:<canonical-handle>` | The same blogger's post and their conference talk are one root. |
| Community thread | `thread:<platform>:<thread-id>` | **Two comments in one thread are one root.** |

**When in doubt, collapse.** Over-counting independence is the failure this engine exists to prevent; under-counting only costs a status downgrade from `confirmed` to `probable`, which is the safe direction.

## Step 4 — Assign `root_origin`

| Root kind | Format |
|---|---|
| Reachable URL | Canonical URL (strip tracking params, prefer https, resolve redirects) |
| Academic paper | `doi:10.…`, else arXiv id |
| Press release w/o URL | `press-release:<org>:<YYYY-MM-DD>` |
| Regulatory/official filing | Registry id (`sec:10-K:<org>:<year>`) |
| GitHub artifact | Canonical artifact URL (pinned to a commit SHA for code) |
| Unreachable root | Best-known identifier + a `limitations` note |

`primary_source` is `true` when **this record is the resolved root itself**. For URL-shaped roots that means `source.url == root_origin`. For scheme-prefixed roots (`doi:`, `press-release:`, `sec:`) the strings differ by design and the record may still be primary — a paper fetched at its DOI resolver URL is primary for `doi:…`.

## Collapsing rules applied when counting

`root_id` is written by the collector; independence is counted over a canonical form of it, so two ids that name the same voice cannot be counted twice:

- **`event:<entity>:<slug>` collapses to `org:<entity>`.** An announcement event *is* that organization speaking. A company's own press release (`org:acme`) and five outlets relaying it (`event:acme:launch-2026`) are one source. Without this collapse the press-release fan-out — the exact problem constitution §5 names — walks straight back in through two differently-shaped ids.

## Independence counting rules

- Two records are independent iff their **canonical** `root_id` values differ.
- Two statements by the same entity about that entity are one root, regardless of platform.
- A derivative whose root is unreachable can never serve as the "second independent root" beside a sibling from the same root.
- Relays of a relay collapse to the same root regardless of path.

## Interaction with source-verify (constitution §6)

If the **quote itself** attributes the claim onward, source-verify sends the record back here before verification. A record can only be `verified` when its quote and its resolved root are consistent: what is verified is what *this* source asserts, at the correct point in the chain.

## Enforced by validate_run.py

`root_id` present and format-legal · `root_origin` present · `primary_source` consistency (equality check applied only to URL-shaped roots) · independence recounted over `root_id`, offline.
