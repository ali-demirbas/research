# Source Tiers

Tier rates the **source's reliability**, independent of what the evidence is used for (purpose axis lives in engine/ranking.md). Assign tier to the record's actual `source.url` — after origin tracing, never to a relay.

## The 5 tiers

| Tier | Definition | 
|---|---|
| 1 | Primary/authoritative: the entity itself speaking, peer-reviewed publication, official record/filing, standards body |
| 2 | Established institutions with editorial standards: major press, recognized research orgs, an org's own engineering blog |
| 3 | Recognized experts; moderated quality communities: known practitioners, conference talks, high-signal maintainer comments, accepted StackOverflow answers |
| 4 | General/unaccountable: anonymous posts, content farms, unmoderated forum posts, SEO blogspam |
| 5 | Unverifiable or machine-generated: scraped/spun content, broken or absent attribution |

## Per source-type mapping

### web
| Tier | Examples |
|---|---|
| 1 | The subject's own official site/docs/pricing page; government/regulatory sites; standards bodies (W3C, IETF) |
| 2 | Major press (Reuters, Bloomberg, established trade press); recognized research firms (Gartner-class); an org's own blog when the claim is about that org |
| 3 | Individual expert blogs with a track record; conference talk transcripts/slides |
| 4 | Generic marketing sites, unmoderated aggregators, most SEO content |
| 5 | Sites with no identifiable author/org, content farms, AI-spun pages |

### github
| Tier | Examples |
|---|---|
| 1 | The repository's own source, README, official releases/changelog |
| 2 | — (rare; a GitHub org page acting as an org's official channel can qualify) |
| 3 | Maintainer comments/PR reviews on issues they own; well-reasoned community PRs merged by maintainers |
| 4 | Drive-by issue comments, unmerged PRs, forks with no adoption signal |
| 5 | Bot-generated content, spam issues |

### reddit / social
| Tier | Never above 3 |  reddit and social content tops out at tier 3 — even a maintainer's own Reddit comment about their product is tier 3 (the same claim on their official channel would be tier 1). Tier 3 requires an identifiable, credentialed account with track record (e.g., a maintainer's flaired/verified account). Everything else is tier 4. Tier 5 for deleted/unverifiable accounts or clear bot/vote-manipulation signal. |

### blog
| Tier | Examples |
|---|---|
| 2 | Blog is an organization's official channel and the claim is about that org |
| 3 | Individual with demonstrated expertise (bio, track record, cited elsewhere) |
| 4 | Anonymous or unverified authorship |
| 5 | Content-farm patterns (templated structure, no real author, ad-driven) |

### news
| Tier | Examples |
|---|---|
| 1 | Wire services reporting their own original reporting/filing coverage (rare — usually tier 2) |
| 2 | Established outlets with editorial standards and corrections policy |
| 3 | Trade/niche press without full editorial infrastructure but domain credibility |
| 4 | Aggregators, unedited press-release reprints (after origin tracing, the underlying press release is what gets a tier — the reprint itself is rarely load-bearing) |
| 5 | Fake-news patterns, unattributed content mills |

### academic
| Tier | Examples |
|---|---|
| 1 | Peer-reviewed journal articles, peer-reviewed conference proceedings |
| 2 | Preprints (arXiv, bioRxiv, medRxiv) before peer review — real research, not yet vetted |
| 3 | Theses/dissertations, workshop papers without full peer review |
| 4 | Non-peer-reviewed "research" reports from advocacy or vendor-funded sources |
| 5 | Predatory-journal publications, retracted papers (must be flagged and excluded, never cited as current) |

### official (government, regulatory, standards, filings)
| Tier | Examples |
|---|---|
| 1 | Always tier 1 by definition — this category exists specifically for primary institutional record |

### social (non-Reddit: X/Twitter, LinkedIn, forums, Discord, HN)
| Tier | Same ladder as reddit above — tops out at tier 3 for a credentialed, identifiable account; tier 4 default; tier 5 for bot/unverifiable. |

## Tier is not permanent

The same entity can produce tier-1 and tier-4 content depending on the record: a company's official docs page is tier 1; the same company's employee posting an informal opinion on their personal social account is tier 3-4. Tier attaches to the specific `source.url`, not to the org.
