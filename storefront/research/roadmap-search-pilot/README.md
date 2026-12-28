# M4 search discovery pilot — research only, no deployment

## Inputs and reproducibility

Frozen historical v12 catalog: 105,542 articles; 28,889 recent purchase-marked articles. Active is **historical recency proxy**, never current inventory. The M0 frozen diagnostic suite was already visible; a new 42-query hand-authored suite with article-level criteria was written before candidate code (holdout SHA256 `dc847a9638200cbda053f3b2a5c67d93faad0f137674af0d0842d5503f3d3b27`, distinct query strings from M0). Criteria are scored using independent original H&M CSV and snapshot only for active membership/ID linkage. The holdout was authored by the same reviewer, not independently blinded. It is now spent for future tuning. Four cases have no strict source support. Freeze a fresh evaluation set before the next experiment. Source labels are literal, binary proxies, not human relevance judgments.

- `freeze_holdout.py`: immutable fixture authoring (refuses overwriting existing file).
- `label_holdout.py`: checks source and holdout SHA; labels using independent source rows.
- `candidate.mjs`: pure parser, article predicate, ranking; no file I/O, task IDs, label lookups, or query-level exception tables. It uses snapshot fields, including original type and source text, which overlap conceptually with the label proxy. Manually chosen dictionaries informed by the diagnostic vocabulary, not machine-learned.
- `evaluate.mjs`: executes actual v12 bitset engine for holdout plus frozen M0 existing scores, candidate for both, and writes `results.json`. The candidate is deliberately brute-force/offline; not a suitable production implementation. The first-pass suggestions included duplicate/awkward aliases.
- `suggestions.mjs`: second-pass autocomplete dedupes semantically equivalent queries, requires complete product category context; separate from frozen candidate score. `check_suggestions.mjs` checks counts using exhaustive article predicate scan and explicit exact-filter cross-variant traps, writes `suggestion-results.json`.
- No paid API or network calls. No production app changes.

Re-run from this directory: `python label_holdout.py`, `node --experimental-strip-types evaluate.mjs`, `node check_suggestions.mjs`. Evaluator writes results **only** in this pilot directory. For holdout and M0, aggregate nDCG@10 and P@10 across source-positive queries; P@10 uses denominator 10 even for fewer results. Top article must be supported, not any family member.

## Results (literal source-support proxies; no customer or causal benefit measured)

| Set | n | positive | v12 nDCG@10 | candidate nDCG@10 | v12 P@10 | candidate P@10 | v12 zero with evidence | candidate zero with evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 diagnostic | 100 | 100 | .742 | .977 | .724 | .936 | 6 | 0 |
| New query holdout | 42 | 38 | .498 | .867 | .405 | .689 | 12 | 4 |

M0 successful source match in top 10: 91%→100%; holdout 68.4%→89.5% among 38 positive. Both baseline and candidate returned results on 1/4 unsupported-proxy cases (different cases are possible; no conclusion of irrelevance just because criteria miss evidence). Neither result should be interpreted as retail relevance accuracy or shopper lift. M0 direct category/type proxy in particular favors candidate; compare real browsing tasks and human relevance later.

| M0 query | Interpretation | v12 families | candidate families | source-supported families |
|---|---|---:|---:|---:|
| mens denim jacket | Men AND Jacket AND denim | 0 | 7 | 7 |
| mens white shirt | Men AND White AND Shirt | 0 | 62 | 62 |
| mens hoodie | Men AND Hoodie | 0 | 48 | 48 |
| mens slim trousers | Men AND Trousers AND slim evidence | 0 | 87 | 82 |
| swimming costume | Swimsuit synonym | 0 | 93 | 93 |
| summer linen shirt | Shirt AND Linen; summer suitability NOT verified, disclosed | 0 | 41 | 41 |
| padded bra | Bra AND padded cup evidence; reject un/nonpadded | 278 | 176 | 180 |
| black high waist jeans | Black AND Trousers AND jeans/denim AND high rise evidence | 80 | 82 | 79 |

All eight candidate queries score nDCG@10 1 on source proxy. This does not imply all returned items are relevant. In particular the source proxy's material term may occur in lining or mixed material; article 'padded' may describe another garment component; broad type may hide an exception. Require scoped evidence, show interpreted terms, and do not infer season/occasion, stock, color shade, actual composition, fit, or performance from absence of text.

**Regression** puff-sleeve dress: v12 279 results, 254 source families, nDCG .915; candidate only 4, nDCG .454. Parser recognizes Dress but not puff sleeve; strict whole-word residual matching misses plural sleeves and compound morphological variants. Therefore retain safe v12 fallback for unrecognized terms rather than making typed improvements mandatory for all queries. Develop universal phrase/morphology handling and eval on new suite; do not add a benchmark-only exception.

Four holdout source-positive zero cases:
- navy men's chinos (12): oracle is full Blue master + chinos, not exact navy. Many source articles use Dark Blue color, not literal navy. Never silently substitute all blue; offer clearly labelled "Blue men's chinos" with counts.
- white lace camisole (34): oracle allows any white lace Vest top/Top, while candidate requires explicit camisole wording; can undercount, but proxy does not prove all 34 camisoles. Offer adjacent category as a distinct broadened option.
- warm winter coat (4): oracle uses padding, thermal, warm lining as imperfect warmth evidence; season unknown. Suggest separately supported padded/warm-lined coats; no guessed suitability.
- baby swimwear (2): incomplete synonym support for a parent category; explicit multi-type union and Baby department appropriate, distinguish babies from older children. Source proxy explicitly checks Baby in original section/index/department.

## Autocomplete & integrity

60 suggestions across 12 of 13 tested prefixes, 60/60 strictly nonzero counts and representative article matches independently re-scanned using same candidate predicate. No suggestions for unsupported `nonexist`. Examples:
- "men"→men trousers 222, men shirts 130, men sweaters 121.
- "black h"→black high waist jeans 82, black hoodies 97.
- "linen "→linen trousers 70, linen shirts 41, linen blouses 26.
- "swim"→swimsuits 93; "pad"→padded bras 176.
These counts are for candidate matching, not proof of exact human relevance or live stock. Some suggestions still need semantic applicability guards and nicer shopper grammar: e.g. padded dresses, high waist pyjamas; relevance scoring cannot be purely popularity/count. Use type compatibility constraints, generalized lexical synonyms, category/audience importance, exact counts, and max 4–6 options per context. Avoid near-duplicate aliases. Autocomplete should never silently change the user's submitted phrase. Distinguish suggested query from query rewrite or category link.

Separate explicit article-filter oracle passes all 24 frozen cross-variant traps with each constraint demonstrated individually on different variants. This is not a test of an integrated bitset implementation. Candidate ranks qualifying **articles**, then groups to product family, preserving representative exact article/photo. For production, keep existing article masks and OR within one filter dimension / AND across dimensions, exact category/type masks, recency scope, saved and pagination semantics, family-count after intersection, and correct matched variant. Any additional direct source-type and residual phrase masks should be bounded/sharded; never perform client full-catalog scans or join filters at family level. Keep current v12 token ranking fallback for unsupported/ambiguous parsing, and show interpreted facets. Preserve query-entry language, explicit chips, clear action to remove chips; never quietly drop a restriction. For soft context ("summer") show a suggested supported query rather than claiming evidence or auto-relaxing.

## Release gate / next steps

1. Product design: concise accessible autocomplete (keyboard, mobile, escape/focus, no fake counts), typed query interpretation chips with visible original query, transparent zero-result alternatives that never relax explicit user selections without action.
2. Extend existing index in a size-bounded build (native archive cap) with source product-type/evidence masks where needed. Validate exact article AND masks; same-field unions; no family join; query vs filter conflict should intersect or communicate, not overwrite. Article/photos/variants exact, owner-private. Index stores only authorized catalog source facts; raw source names remain searchable, title work separately gated.
3. Compare strict interpreted branch vs current token ranker, use current branch for unrecognized terms; implement controlled morphology. Test explicit negative attributes, user exclusions, sport vs garment text, precision shade, ambiguous gender/category combinations, material/lining scope and packs. Avoid "100% cotton" inferences from cotton mentions.
4. Fresh independently specified mixed query benchmark after tuning, alongside frozen M0 and 42 consumed holdout; require no new scope/variant/photo/pagination/filter-count errors, nonzero and correct autocomplete counts, no silent relaxation, no meaningful M0 regression for supported tasks, and evidence of improved independent source relevance. Test latency, compressed payload, desktop/mobile behavior, actual signed-in visual QA before broad release. No production launch with this offline pilot alone.
5. Later human task testing (find specified item; correct variant, filter discoverability, no-result recovery), search success, reformulation, time and abandonment; A/B if enough real traffic. Static proxy scores cannot establish any CTR/conversion lift.
