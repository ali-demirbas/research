# Tooling

Per-source tool chain and fallback, satisfying constitution rule 12 ("every source skill declares its fallback chain: what happens if the primary tool returns empty"). Concrete commands here; the skill files reference this instead of repeating it.

Every chain starts with a **capability probe** — cheap, one-shot checks that decide which tier of the chain is even reachable, run once at skill start, not per query.

---

## web-research

**Capability probe:** none needed — WebSearch/WebFetch are always available in the harness.

**Chain:**
1. **WebSearch** (harness-native) — primary. Use `allowed_domains`/`blocked_domains` parameters for domain filtering in preference to `site:` operators when the tool supports it; fall back to `site:`/`intitle:`/`before:`/`after:` operators when constructing raw query strings for engines without parameterized filtering.
2. **WebFetch** on the top candidate URLs to pull full content and extract the actual quote (search snippets are never sufficient as evidence — a snippet must be replaced with the real passage from the fetched page before it becomes a record).
3. If a URL 404s/blocks fetch: retry via `https://web.archive.org/web/2/<url>` (redirects to latest snapshot). If Wayback is also unreachable (it happens — confirmed 2026-08-15 against a real 403 from a news site whose Wayback snapshot was also down), try `https://archive.ph/newest/<url>` before giving up on that result. If neither works, the source is lost — log it as a gap (`kind: access-limited`) rather than silently dropping the candidate; a single-point-of-failure archive chain is exactly the case the gap mechanism exists for.

**Query strategy:** start broad, evaluate, narrow — never start with an over-specific long query (this is the most common failure mode agents left alone default to). 3-5 query variants per sub-question. See references/query-relaxation.md for the relaxation ladder when a variant returns nothing.

**Published-date extraction cascade** (apply in order, record which signal fired in `limitations` if non-obvious):
1. Structured metadata: OpenGraph `article:published_time`/`article:modified_time`, `<meta name="date">`, JSON-LD `datePublished`/`dateModified`.
2. Structural HTML: `<time datetime="...">` elements.
3. URL date pattern (`/2026/08/15/...`).
4. Body text (last resort; treat with low confidence).
Distinguish original vs. updated — prefer `datePublished` over `dateModified` unless the claim is specifically about a change.

**Archiving:** see references/citation-rules.md for the full Wayback SPN2 procedure (availability check → SPN2 submit → archive.today fallback → `archive-failed:` marker).

**Fallback when WebSearch returns nothing:** run the full query-relaxation ladder (references/query-relaxation.md), domain filter dropped first, then core terms, then single term. Log exhaustion as a gap if step 4 still returns nothing.

---

## github-research

**Capability probe:** `gh auth status` at skill start. Authenticated → full rate limits below; unauthenticated → degraded limits, code search unavailable.

**Chain (in order of preference):**
1. **`gh` CLI, authenticated** — primary. Covers repo/code/issue/PR search, releases, comments, commits.
2. **`gh` CLI, unauthenticated** — same commands, lower limits, code search unavailable (returns 401 with no auth — not a bug to work around, a hard platform limit).
3. **`curl api.github.com`** with `GITHUB_TOKEN` env var if set (equivalent to step 1 without `gh` installed).
4. **Anonymous `curl api.github.com`** (equivalent to step 2).
5. **Zero-quota fallbacks** for when even anonymous REST is exhausted: `raw.githubusercontent.com/<owner>/<repo>/<sha>/<path>` for file content (no API call at all), and Atom feeds (`github.com/<owner>/<repo>/releases.atom`, `.../commits/<branch>.atom`) for dated release/commit evidence.

**Rate limits (measured 2026-08-15, re-verify if this file gets old):** unauthenticated core REST 60/hr, search 10/min, code search 401 (no anonymous mode at all), GraphQL 0 (auth required). Authenticated: core 5,000/hr, search 30/min, code search 10/min.

**Commands:**
```bash
# Repo discovery
gh search repos --topic <topic> --stars ">100" --sort stars --limit 50 \
  --json fullName,description,stargazersCount,updatedAt,createdAt,url,pushedAt

# Code search (auth required)
gh search code "<query>" --language <lang> --limit 30 \
  --json path,repository,url,textMatches
# textMatches gives the verbatim matching fragment — this is the quote field, direct from the API.

# Issue/PR search
gh search issues "<query>" --repo <owner>/<repo> --sort reactions \
  --created ">2025-01-01" --json title,url,createdAt,author,body --limit 20

# Issue/PR comments (record BOTH created_at and updated_at — edited-quote trap)
gh api "repos/<owner>/<repo>/issues/<n>/comments" \
  --jq '.[] | {html_url, created_at, updated_at, body}'

# Releases (published_at comes free)
gh release list -R <owner>/<repo> --limit 20 --json tagName,publishedAt,url
gh release view <tag> -R <owner>/<repo> --json body,publishedAt

# Discussions (NOT in gh search — GraphQL only)
gh api graphql -f query='query($q:String!){ search(type:DISCUSSION, query:$q, first:20){
  nodes{ ... on Discussion { title url createdAt bodyText repository{nameWithOwner} } } } }' \
  -f q="repo:<owner>/<repo> <query>"

# Commit date for a code-search hit (code search itself returns no date)
gh api "repos/<owner>/<repo>/commits?path=<path>&per_page=1" \
  --jq '.[0].commit.committer.date'
```

**Evidence-anchor rules (mandatory, not optional):**
- Code quotes pin to a **commit SHA**, never a branch name: `blob/<full-sha>/path#L10-L20`. A `blob/main/...` URL drifts as the branch moves; rewrite to the SHA at collection time.
- Record `updated_at` alongside `created_at` on every issue/PR comment — an edited comment quoted from `created_at`-era memory is a verification-time trap.

**Fallback when a search returns nothing:** references/query-relaxation.md, with the language filter as the first thing dropped (step 1→2), then core terms (step 3), then single term (step 4).

---

## reddit-research

**Capability probe, in order, run once at skill start:**
1. Check for `REDDIT_CLIENT_ID`/`REDDIT_CLIENT_SECRET` env vars → OAuth tier available.
2. One lightweight ping to Arctic Shift (`GET /api/posts/search?subreddit=test&limit=1`) → confirms the no-auth fallback is up.
3. Otherwise: `.json` opportunistic tier only, one probe per session, not per query.

**Reddit's 2026 state (measured 2026-08-15):** anonymous `old.reddit.com/*.json`, `www.reddit.com/*.json`, and `api.reddit.com` are broadly blocked (TLS fingerprinting + datacenter-IP reputation, not just rate limiting) since roughly May 2026. **Treat `.json` as opportunistic, never as the primary path.** One attempt; on 403/429, fall through immediately — do not retry the same endpoint.

**Chain:**
1. **OAuth (`oauth.reddit.com`), client_credentials grant** — primary when credentials are available. 100 QPM per client, works reliably.
   ```bash
   TOKEN=$(curl -s -X POST https://www.reddit.com/api/v1/access_token \
     -u "$REDDIT_CLIENT_ID:$REDDIT_CLIENT_SECRET" -d "grant_type=client_credentials" \
     -A "research-intelligence:reddit-research:v1 (by /u/<username>)" | jq -r .access_token)
   curl -s "https://oauth.reddit.com/r/<sub>/search?q=<query>&restrict_sr=1&sort=new&limit=100" \
     -H "Authorization: bearer $TOKEN" \
     -A "research-intelligence:reddit-research:v1 (by /u/<username>)"
   ```
   User-Agent must follow the format `<platform>:<app-id>:<version> (by /u/<username>)` — generic/default UAs are ban bait.
2. **Arctic Shift** (`https://arctic-shift.photon-reddit.com`) — no-auth default when OAuth isn't configured. No official uptime guarantee; treat gently.
   ```
   GET /api/posts/search?subreddit=<sub>&title=<query>&after=<date>&sort=desc&limit=100
   GET /api/comments/search?subreddit=<sub>&body=<query>&author=<user>&link_id=<id>&limit=100
   ```
   Sorted by date only (no relevance ranking) — re-rank locally against the query if needed. `limit` accepts up to 1000 with `limit=auto`.
3. **One opportunistic `.json` probe** — try exactly once (e.g. `old.reddit.com/r/<sub>/search.json?q=<query>&restrict_sr=1`); on any non-200, drop to the next tier immediately, no retry.
4. **PullPush** (`https://api.pullpush.io/reddit/search/{submission,comment}/`) — tertiary; historically flaky, Pushshift-compatible schema.
5. **Wayback** for deleted/removed threads: `GET https://archive.org/wayback/available?url=<permalink>`, or browse `web.archive.org/web/2025*/reddit.com/r/<sub>/comments/<id>/*`. The snapshot URL becomes the evidence `source.url` — an actual advantage, since it can't be edited after the fact.
6. **Google `site:reddit.com "<query>"`** — discovery only, never a citation source itself; feed any permalinks found back into step 2 (Arctic Shift `/api/posts/ids?ids=...`) for the structured record.

**Evidence-anchor rules:**
- `permalink` + `https://www.reddit.com` prefix = the evidence URL (works for a human reader even while `.json` is blocked).
- `created_utc` (epoch seconds, cast to int) = `published_at`.
- **Record `edited`** (false, or the edit epoch) alongside the quote — same edited-quote trap as GitHub's `updated_at`.
- Quote = `selftext` (post) or `body` (comment), verbatim, never truncated at a fixed character count — pull the full field even if the display layer would clip it.

**Fallback when a search returns nothing:** references/query-relaxation.md — drop subreddit restriction first (step 1→2), then reduce to core terms (step 3), then single term (step 4). If the whole ladder is exhausted, log the gap rather than silently reporting no community signal.
