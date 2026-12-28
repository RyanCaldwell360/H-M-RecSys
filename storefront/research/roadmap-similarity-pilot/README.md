# M5 similar style pilot (research, not approved for publication)

## Objective and scope
A similar-style shelf should offer **substitutes for the exact selected article**: other styles the shopper might choose instead of that one, not matching accessories or a second color of the same style. A different color of this style belongs in its variant selector. A complementary "Style with" shelf has a separate objective and requires separate evaluation. No personalization, actual co-purchase claim, live stock, conversion, or fashion compatibility is established here.

This isolated pilot uses the exact frozen v12 catalog (commit a749b086bfdd532197b8b8c1ff44908451498cc7). There are 105,542 exact articles and 47,224 distinct product families. The 'active' scope uses only recent-purchase-positive articles from the verified historical last-30-day window; it does not establish current inventory. 'Archive' permits all articles. For evaluation, recent seeds use active scope, non-recent seeds use archive scope. Production must also test the cross-scope behavior explicitly (e.g. archived seed with active-only candidates). No raw customer data or paid API used.

## Frozen inputs and repeatability
- Python 3 standard library. No model service. All data loaded from gzip product shards and the raw article metadata CSV. No app files are edited.
- 100 deterministic unique-family seeds (50 per scope), round-robin across every available taxonomy root, including uncategorized. The selection uses SHA256 with a fixed salt, no ranking outcomes. It deliberately overrepresents rare roots relative to actual browsing; not random customer traffic. See seeds.json. SHA256: fe93f2e52c3495ff12df914bd11e57df1ff00bf7e547df47089322c93c5d3194.
- Pinned source/articles.csv SHA256 25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b.
- Run from hm-roadmap-release:
  ```
  python similarity-pilot/pilot.py --index baseline/v12/public/data/shop-bits --source source/articles.csv
  python similarity-pilot/review.py baseline/v12/public/data/shop-bits
  ```
  Timings vary by machine and load; rank lists are deterministic. Preserve seed and source hash when testing alternatives. Existing seed file is read, never regenerated silently.

## Candidate generator and ranker
Build article-level postings for (department, learned root) and (department, original product type). Restrict to same department, exact scope eligibility, non-seed family. This modest candidate strategy permits taxonomy fallback via original type when path is absent. It does not assume sibling article colors or tags are interchangeable. Rank exact articles and keep at most one winning representative of each other family. The same exact article ID must be used for displayed color, image, reasons and link.
- Baseline: deepest shared taxonomy prefix, historical recent purchase count, photo availability, then article ID. No evidence that higher historic count implies a better substitute.
- Hybrid: 30% exact known product type, 24% relative shared path depth, 25% IDF-weighted description cosine, 15% Jaccard of literal-evidence facet pairs, 4% appearance and 2% color. Facets without literal normalized source description/name evidence are excluded. Rare text tokens seen fewer than three times are excluded. Unknown type and absent features are not scored as matches. Candidates require same type OR shared path depth >=2 and score >=0.32. Weak same-type candidates can still need abstention refinement. No forced fill; if no meaningful evidence, hide shelf or offer a category browse link. Tie breaks: photograph, then historical recent purchase count, then article ID.
- Factual reason records include matching exact type, shared path depth, literal-supported common facet values, description cosine, same color and appearance. A similarity score is not a calibrated probability. Customer copy should use only corroborated positive facts on both exact articles. Do not call description overlap evidence of material/fit unless independently supported. Do not display raw cosine, taxonomy codes or numeric match percentages.

## Measured results
Each seed requests 12 distinct-family candidates. Proxies inspect original CSV product metadata, not ranking output as ground truth. Original garment_group_name and section_name are **not ranker inputs**, though correlated with taxonomy and text. The source type is explicitly a ranking feature; the strong composite including type is not independent of ranking. Source groups can be coarse, contradictory or organizational instead of shopper-relevant. No human judgments or purchases as relevance targets.

| Metric | Baseline | Hybrid |
|---|---:|---:|
| Filled requested slots (n=1200) | 1133 / 94.42% | 1113 / 92.75% |
| Source type match / returned | 75.11% | 98.02% |
| Held-out section AND garment-group match / requested | 64.42% | 66.92% |
| Held-out both / returned | 68.23% | 72.15% |
| Type AND section AND garment-group / requested | 49.25% | 65.17% |
| Active held-out both / requested | 63.83% | 61.83% |
| Archive held-out both / requested | 65.00% | 72.00% |
| Active type+section+garment / requested | 47.17% | 58.67% |
| Active fill | 90.83% | 87.50% |
| Scope, self-family, duplicate-family, cross-department violations | 0 | 0 |
| Empty seeds | 1 | 1 |
| Cached local rank p50 / p95 | 2.5 / 29.4 ms | 5.1 / 62.8 ms |

Max candidate pool 11,913 exact articles; ranker initialization ~10.1 s. Times exclude disk loading/network/browser. CPU, memory, and target-device latency not established. Proxy differences per requested slot count abstentions as zero. Paired seed resampling intervals (10,000 fixed-seed bootstrap draws) describe uncertainty within these constructed tasks, NOT statistical inference for customers: overall heldoutBoth +2.5 pp [−0.75,+5.75], active −2.0 [−6.17,+2.0], archive +7.0 [+2.67,+12.0]. Overall strong composite +15.92 [+11.33,+20.83] but partly circular by type. Category-root slices contain only 4–6 seeds, hence diagnostic: active result warrants scrutiny; combined heldoutBoth regressions include jackets/coats, personal care, pet wear, shoes, sleepwear, swimwear, and uncategorized. Some group matches are imperfect indicators of substitute quality.

**Decision:** retain as research contender; not cleared to ship (especially recent scope). A type-focused gain is encouraging, but more stringent independent shopper-style judging is needed. No claimed lift in engagement, conversion or recommendations quality.

## Independent review / next experiment
blind-review-packet.json has 24 disagreements between top-1 candidate (12 each scope, different roots where possible). A/B order is deterministic-blinded. Do not load blind-review-key.json until independent judgments are locked. Ask fashion reviewers to judge whether each article plausibly substitutes the seed for its intended use and audience: 0 unsuitable / 1 weak / 2 reasonable / 3 close. Record reasons (function, style, silhouette, season or fabric when supported), choose A/B/both/neither, and mark uncertain/insufficient evidence. Use original photo where accessible, never invent characteristics. Disagreement packet is diagnostic, not representative; supplement with randomly selected agreeing top items and top-12 review, balanced categories and a fresh held-out recent-heavy representative set. Model reviewers can triage but are not human gold. Do not tune and report improvement on the same frozen seed cohort. Add evaluation for color-specific variant evidence, high-frequency common items and out-of-domain cases. Require 0 self/duplicate/scope/department violations plus exact photo/variant/link and reason consistency; active independent substitution precision must not regress versus comparator, assess fill separately, and report root/sparse strata. Any threshold for acceptable precision should be chosen before fresh test results. Preferred outcome: hybrid improves independent substitution judgments without active regression or unsupported reason claims. If unclear, use simpler comparator or hold launch.

## Engineering handoff (proposed, not implemented)
Avoid moving the 105k article corpus or Python index into the browser. Precompute a versioned list of exact article IDs per seed and scope in an offline job using checkpointed batches, with source/tag/index hashes and deterministic tie breaks; validate all IDs/scope/families and reason assertions before activation. Use small article-prefix shards or per-article API once available; lazy-load a visible product page's first 6–12 IDs; fetch existing compact card/details only for that page's chosen candidates and exact selected variant. For an upper bound, 105,542 x two scopes x 12 = 2,533,008 slots; a compact 4-byte indexed candidate ID alone is ~9.7 MiB uncompressed, before offsets, reason codes, manifest or compression. Splitting into fetch-on-demand shards and compact reason codes avoids shipping that corpus on first page load. Actual bytes, shard distribution, offline run time, cache invalidation, mobile latency and performance must be measured before release; no static output for every seed generated in this pilot. Provide fallback to category browsing if stale/missing/insufficient candidates; never fall back to a different variant's image/reasons. Check actual listing scope when consuming cached candidates and update after catalog changes. No automatic rollout until earlier milestones are complete and independent active-scope gate is met.

Complementary recommendations are not interchangeable with this ranker: test department-compatible outfit pair rules separately, not high text or same-category overlap, and do not label them "frequently bought together" without suitable transactional evidence.
