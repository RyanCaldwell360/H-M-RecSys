# Similarity v2 research — conservative guard challenger

V1 blinded comparison was locked before unblinding. One independent agent rated descriptions (not images) on 24 top-item disagreements. Hybrid won 17, baseline won 4, tie 2, neither 1. Active: 7/3/1/1; archive: 10/1/1/0. Reasonable/close (score >=2): hybrid 19/24 vs baseline 13/24; active 8/12 vs 7/12. Ordinal score sums 58 vs 31. This is not human validation or representative customer relevance. Wrong function, source-type inconsistencies, device compatibility, warmth, garment coverage and costume/use differences surfaced.

V2 freeze: same exact v12 snapshot and article CSV as V1. Before any V2 rankings, freeze_holdout.py created 100 distinct new seed families disjoint from V1, 50 recent/50 archival, each scope 30 root-balanced plus 20 challenging function-category seeds. SHA256 29ad7d9a46af3b6f8ae235db4b294dedc24abcc564189322f57d070ab5eba7a8. V2 retains V1 scores but adds affirmative functional evidence for broad categories with explicit object patterns, compatible device models, path consistency for outfit/swim/sleep categories, coverage and thermal checks and higher confidence for source-type disagreements. Missing or ambiguous function evidence is currently a hard abstention in broad categories. It is deliberately a conservative challenger, not production. No forced shelf fill.
 
Run from hm-roadmap-release:
```
python similarity-pilot-v2/freeze_holdout.py baseline/v12/public/data/shop-bits
python similarity-pilot-v2/v2.py baseline/v12/public/data/shop-bits source/articles.csv
python similarity-pilot-v2/blind_review.py baseline/v12/public/data/shop-bits
```
Frozen evaluation on 1,200 requested slots:
| Metric | Category/popularity | V1 | V2 |
|---|---:|---:|---:|
| Total fill | 94.92% | 89.83% | 54.58% |
| Active fill | 92.17% | 85.00% | 48.00% |
| Active seed has ≥1 result | 98% | 90% | 66% |
| Active median count | 12 | 12 | 3 |
| Held-out section AND garment group / returned, overall | 68.39% | 73.75% | 74.05% |
| Held-out both / returned, active | 66.73% | 69.02% | 70.49% |
| Held-out both / requested, active | 61.50% | 58.67% | 33.83% |
| Type + section + garment / returned, overall | 48.29% | 73.65% | 69.77% |
| Feature-challenge fill | 93.96% | 83.33% | 39.79% |
| Integrity violations | 0 | 0 | 0 |

Source type directly influences scores, so type-based proxy is not independent. Held-out section/garment group is correlated with taxonomy/text and not a customer preference label. Precision conditional on returning items can rise when useful results are suppressed, thus must also report coverage and precision per requested slots. V2's broad filter sacrifices too much coverage, especially active. Do not ship. 27 seeds with some V1 output have no V2 output, including 13 active and 14 archive. Root distribution includes personal care 8, pet wear 4, costumes 4, uncategorized 3, tech 3, clothing care 3, toys 1, bags 1. Most likely cost is hard functional evidence gate on varied broad/sparse taxonomies; separate blind audit and gate attribution required.

The fresh v2 blind packet contains 26 cases (up to 3 A/B cards per method), including V2-only abstentions, top-result disagreements, unchanged tops, other empties. Reviewers should judge the actual alternatives and whether abstention is appropriate, not infer model identity. Use descriptions and source facts; photos have not been visually inspected unless independently accessible. Separate key stays unopened until judgments lock. This is not a representative sample and can't estimate real conversion.
