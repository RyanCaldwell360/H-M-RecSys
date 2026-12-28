# Shopper-title R&D (candidate v2, isolated; not production)

## Research question

Can the historic H&M catalog's internal product names be replaced in the shopper UI with concise human-readable titles, while preserving the immutable article and product-family identity and avoiding invented characteristics?

This is a conservative deterministic candidate, not a rollout or proof of user experience/semantic accuracy. It is intentionally allowed to abstain. It does not call a model or paid API. It does not modify the live storefront, search assets, article tags, facets, productCode, photos, or raw source data.

## Inputs and pin

- Exact v12 source checkout: commit `a749b086bfdd532197b8b8c1ff44908451498cc7`.
- Official source catalog pinned file SHA-256 `25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b`.
- All 3,299 v12 detail shards: ordered filename+SHA chain `66e989966dcbe2d67e36e4d65258b96edf5b4dbef588b19180adba2151aa690c`; meta and ordered sample pin saved in `sample-pin.json`.
- Verified article ID/productCode, raw source description, and source catalog type agree for **all 105,542** rows. Source raw name preserved separately from v12 display name.
- Deterministic SHA-ranked root × recent/archive-only strata; at least 2 families per stratum (where possible), remainder proportionally assigned. Recent means purchased in final historical dataset window, not current real stock.
- Exactly **300 productCode families** (107 with recent articles; 193 archive-only), **636 article variants**, 141 multivariant families. Includes 5 families with unassigned root, and rare strata. Sample IDs never change during refinement. Sample SHA `5160e40abb1026e77ba1dff79d1267db78b5ce080a15085885d284f26385d722`.
- Strata intentionally oversample rare types. Do not interpret unweighted sample proposal coverage as a precise catalog-wide rate.

## Method

1. Identify each article's primary noun only when the original source description explicitly contains a compatible noun near its beginning. Root category routes noun candidates; broad catalog type guards common mismatches. Neither taxonomy label nor raw name alone is sufficient. No evidence means abstain.
2. Keep at most two sale-relevant modifiers on the title. Require both an existing evidence-bearing facet and a literal lexical pattern in the article's source description. No inference from name, image, or historical purchases. Avoid ambiguous attachment/trim terms, negative context, conflicting values, and terms duplicating the noun. We deliberately omit composition percentages, named brand, sizes, prices, pack counts, and color from title generation. Some may be explicitly known elsewhere; their omission trades descriptiveness for conservative claims and retains variant choice outside the shared family title.
3. A family title must have one compatible noun supported by **every historical variant**. Shared modifiers are the intersection of per-variant supported claims; representative selection only ranks common claims. Conflicting or missing noun evidence causes family abstention, not a forced replacement. Article-level title proposals and evidence remain separate. A family title never merges articles; use productCode for grouping and original article ID for detail/facets/images.

Examples from the pinned sample (each carries exact source evidence offsets in JSONL):

| Source internal title | Family candidate |
|---|---|
| Basquiat trousers | High-waisted tapered-leg trousers |
| Hedy Trousers | High-waisted ankle-length trousers |
| Queens | Skinny-leg denim jeans |
| Sandy Dress | V-neck embroidered dress |
| PUFF DADDY DRESS | Fitted jersey dress |

## Candidate v2 results — proposal coverage, not independently audited accuracy

| Metric | Result |
|---|---:|
| Family proposed | 234/300 (78.0%) |
| Family abstained | 66/300 (22.0%) |
| Article proposals | 533/636 (83.8%) |
| Article abstentions | 103/636 |
| Proposed titles with at least one **shared** modifier | 139/234 (59.4%) |
| Proposed noun-only titles | 95/234 (40.6%) |
| Distinct case-insensitive family title strings | 155/234 |
| Duplicate-title excess (not duplicate products) | 79 |
| Literal evidence spans validated with exact offsets | 993 |
| Shared family claims × variant consistency checks | 952 |
| Regression tests | 10/10 |
| Independently reviewed semantic accuracy | **Not measured yet** |
| Real shopper usability/search lift | **Not measured** |

Proposals for 87/107 sampled recent families and 147/193 archive-only. Coverage varies: 41/43 bottoms, 60/68 tops, 31/38 dresses, 18/21 outerwear, 15/18 shoes, 16/17 underwear/socks, 21/30 accessories, and no proposals in some very sparse roots. Every abstained family has at least one variant whose opening description lacks a compatible explicit noun. Full strat counts are in `metrics.json`.

No title claim is accepted merely because the generated proposal has evidence text; lexical span checks prove traceability, not semantic correctness. A title can be supported yet too generic or awkward. Common collisions include “Jacket” (7), “Clothing set” (5), “Pyjamas” (5), and “Jersey tank top” (5). Average length of proposed family titles 15.05 chars vs representative source raw name 15.62 chars; shorter does not mean more useful. Removing internal title details sometimes loses meaningful style identity, pack or named design information. Source raw names and source type should remain searchable/inspectable even after later display-title rollout.

### Preliminary self-audit / refinement (not independent)

Inspected the primary descriptions for a deterministic 60-proposal representative audit on v1, recorded IDs in `manual-audit-plan.json`. Found concrete problems: “Short skirt” parsed as shorts; sweatshirt **fabric** treated as the primary garment; multi-piece pyjamas called jersey based on the jersey top although bottoms are flannel; contrasting stripes down sides represented as all-over stripes. Fixed these rules conservatively and regenerated the exact same 300-family sample. Specific corrections: 0742956 and 0832581 now skirt titles; 0708285 and 0762930 abstain; 0811107 now “Pyjamas”; 0510264 now “Swim shorts.” Also corrected long/short-sleeved lexical matches. Proposal count declined from 239 to 234. This is a development self-audit, not a blind accuracy estimate; no numeric semantic accuracy is claimed.

## Independent-review packet and next gate

1. `independent-review-pin.json`: independent seed SHA `86080fc61bd8f5f6d9dcdb0eb82080a80ce9d7b76006730ca162ae276de17911`; fixed 80 families (60 proposed + 20 abstained), minimum one per eligible root and only three overlap with preliminary self-audit where rare roots required it.
2. `independent-review-ready.csv`: columns `productCode`, `root`, `scope`, `representative_article_id`, `variant_count`, candidate status/abstention reason, original and v12 display names, proposed family/variant title, exact representative description, shared claims JSON, **all variants’ raw names, descriptions, article IDs, productCode, colors, appearances, paths, facet evidence, candidate titles, literal evidence spans and offsets in JSON**. Six blank review columns: semantic support, shopper usefulness, variant consistency, unsupported claims, suggested title, reviewer notes. 
3. `all-family-review-ready.csv` exposes the same structure for all 300 families. `variant-evidence.csv` is one row per 636 exact variants; `pilot-results.jsonl` is the authoritative detailed artifact. `pilot-review.csv` is an easier representative-only view.

Independent assessor should mark proposed family title semantic status **supported / partly supported / contradicted / unclear** across all listed variants; mark shopper usefulness **improved / neutral / worse** vs original (readability, specificity, awkwardness, lost meaningful detail); mark variant consistency **yes / no / unclear**. List any unsupported claim with quote, exact offending article ID, and proposed correction/abstention. For abstentions, judge if appropriate or if source supports a better bounded title. Keep denominators separate for 60 proposals and 20 abstentions. Acceptance should depend on both semantic and usefulness; don't use 78% coverage as release gate. Consider a human-rated or blind A/B task for user benefit later. A second model review is helpful but not human accuracy.

### Reproduction

From this directory: `python run_pilot.py` against exact v12 checkpoint and verified source, `python test_candidate_titles.py`, then `python prepare_independent_review.py`. Keep the pins stable for comparisons; do not rerun source or selection against a different production version unnoticed. No production edits, full-catalog title generation, or deployment before M4 and independent-review decision.
