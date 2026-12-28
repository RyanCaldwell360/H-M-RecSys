# M4 title V4 — dual-label and verified shorthand pilot, research only

This trial implements the V3 UX feedback: don't replace merchandising style identity with generic language. Keep original source style exactly visible and indexed, while adding a distinct, evidence-backed customer descriptor and optional readable style expansion. Proposed UI: descriptor as primary where useful; raw `Style: …` as secondary on card/detail (never hide a distinct style or count); source-only when redundant or insufficient evidence. An expanded rendering is supplementary, and must retain the exact original as visible/source-searchable style. Keep IDs, family boundaries, source names, exact variant links/photos unchanged. No production app edit.

## Fresh holdout
150 disjoint families / 515 articles: 100 recent, 50 archive-only; 45 sleeve shorthand, 45 pack shorthand, 10 both, 50 control. 17 source type conflicts intentionally oversampled. Excludes all 650 prior V1/V2/V3 assessed families. Sample SHA 67a0b9e6b84a1ed5dc51dd1b976d48a51573824709b73a3dfc173c49f7aadb43. Frozen before scoring. This is a risk-enriched cohort, not a representative catalog-wide utility estimate.

## Rules / evidence
- Only `LS/L/S`→Long-sleeve and `SS/S/S`→Short-sleeve when an exact, unambiguous primary garment sleeve phrase supports the same length and source garment type permits sleeves. If both lengths appear, sets/costumes are detected, or the phrase doesn't substantiate length, leave the code unchanged. Exact original string is preserved; all replacement offsets and description evidence spans recorded.
- Only quantity shorthand (2P, 3pk, etc.) with exact explicit initial source product quantity and matching unit. Distinguish pieces vs pack vs pairs, never guess based on a code, letter, grams or a secondary component count. Mixed/unknown quantity remains exactly as source. No family inferred count or claim about stock.
- Optional primary descriptor uses V3 source-opening grammar for a compatible, literal noun and selected main garment feature or conservative broader noun dictionary with bounded source prefix. All evidence exact source offsets; no output pattern or inferred composition/color/performance. A direct main sleeve feature can be used where source supports. Redundant descriptors suppressed when every expanded style contains those same words.
- If source type or description conflicts among any family variants, abstain on all derived labels/expansions; preserve raw style. No article-level or family identity rewrite. The same full source description is reused across family variants in this dataset; exact span checks are necessary but not proof every physical variant is identical.
- Candidate reads no fixture, review judgments, product IDs or benchmarking labels at ranking time. It imports frozen V3 lexical interpreter only; both code SHA hashes are pinned.

## Frozen results (eligibility, not human utility)
| Scope | Proposed dual/expanded | Descriptor | Sleeve-expansion families | Quantity expansion families |
|---|---:|---:|---:|---:|
| Total 150 | 72 | 46 | 41 | 0 |
| Recent 100 | 52 | 34 | 28 | 0 |
| Archive 50 | 20 | 12 | 13 | 0 |
| Sleeve stratum 45 | 38 | 14 | 36 | 0 |
| Both stratum 10 | 6 | 4 | 5 | 0 |
| Pack stratum 45 | 11 | 11 | 0 | 0 |
| Control 50 | 17 | 17 | 0 | 0 |

17/17 type conflict families abstained; 61 consistent families abstained for insufficient nonredundant evidence; 55 families with at least one unresolved token were left unexpanded for those tokens (type conflict families separately hard abstain). 148 individual article style renderings expanded, 461 literal evidence spans mechanically checked including descriptors against every variant. Reconstructed original style transformation exactly and verified all original style strings preserved. 15/15 synthetic tests (positive count/pair and set example, conflicting count, grams, sleeve mismatch, source-type conflict, false mask/necklace, source style trace). No quota filled by guessing. **0 quantity expansions** is a key useful result: raw merchandising count markers frequently lack exact source primary count evidence in this sample, so we cannot infer pack quantities merely from abbreviation. Synthetic positives prove logic branch, not observed count support prevalence.

Independent review remains required for all 72 proposals (including 41 style expansions; overlap with descriptor) and selected abstentions: support, meaningful utility dual vs raw-only, readability, visible style retention, type/sleeve scope, redundant and awkward phrasing. Proposal coverage alone is not success. A visible raw style plus descriptor may be more clutter than needed if descriptor simply repeats original title; independent UX should determine whether one or both are useful. An expanded token may match description but produce awkward raw rendering (e.g. proper-name + "Long-sleeve"), prefer no reformatting over loss of style identity. No user test or lift claim.

## Release gates
1. Review all proposal families on pinned packet. Reject questionable type/context, unsupported sleeve/quantity, redundancy, excessive UI text or lost style identity. Record joint supported + helpful + readable; no blanket approval of 72.
2. Treat shorthand expansion separately from descriptive title pilot. Preserve unsupported counts raw. If evidence is missing, present no inferred count until richer source data. Never advertise exact quantity from raw code alone.
3. For useful subset, use visible source style with concise descriptor only where distinct, layout/line clamp and mobile QA; search still indexes original raw source. Explicit photo/variant regression gates. Fresh independently authored sample if algorithm changes; holdout now consumed.
4. No production deployment until integrated tests and actual signed-in UX approval. Alternative: use descriptor as standalone subtitle/attribute only rather than replacing card title where shopper identity is valuable.

Artifacts: `pin.json`, `candidate_v4.py`, `evaluate.py`, `results.jsonl`, `metrics.json`, `independent-review-ready.csv`, `test_v4.py`, `tests.log`, `output-sha256.txt`. Reproduce `PYTHONDONTWRITEBYTECODE=1 python evaluate.py` and `python test_v4.py` from this directory. The pin script refuses overwrite.
