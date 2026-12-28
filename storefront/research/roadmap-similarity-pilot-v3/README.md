# Similarity v3 research — selective hard gates and soft evidence

V3 was formulated after V2's hard missing-function gate over-abstained. This is an isolated research candidate, not cleared to ship. Its third disjoint holdout was frozen before any V3 ranking, 100 unique families disjoint from both prior cohorts (all 200 previous seed families excluded), 50 recent/50 archive, 60 root-balanced + 40 function-challenge. SHA256 f1b79ea50f34ed92125ad70ae00f74b317c7b880f32ad82fe3b0bd1f6e860cf7.

Changes: hard affirmative known function disagreement and explicit device compatibility constraints; do not force matching absence/unknown. For broad/specialized categories with incomplete functional regex vocabulary, sufficient shared source text or two shared literal facets can support same-purpose candidates rather than mandatory recognized object function. Unknown function and missing category specificity incur modest penalties. Explicit incompatible swim/outfit/sleep categories and sleep coverage are blocked. Technical warmth/weather evidence missing triggers a penalty rather than assuming equivalence. Type conflict requires strong same-category/text evidence or shared explicit function; root conflict requires strong text or function. Weak evidence continues to abstain. Score is not a calibrated probability; no forced slots. Explicit compatibility patterns are deliberately incomplete and cannot guarantee fit; never infer compatibility beyond supported model text.

Run:
```
python similarity-pilot-v3/freeze_holdout.py baseline/v12/public/data/shop-bits
python similarity-pilot-v3/v3.py baseline/v12/public/data/shop-bits source/articles.csv
python similarity-pilot-v3/blind_review.py baseline/v12/public/data/shop-bits
```

Independent fresh holdout (all four models evaluated same frozen tasks):
| Metric | baseline | V1 | V2 | V3 |
|---|---:|---:|---:|---:|
| Overall slot fill | 96.5% | 92.2% | 52.8% | 70.9% |
| Active fill | 93.5% | 86.7% | 52.3% | 66.3% |
| Active seed at least 1 | 100% | 96% | 68% | 92% |
| Active median returned | 12 | 12 | 7 | 10 |
| Active heldout both / returned | 67.9% | 69.4% | 67.5% | 70.4% |
| Active heldout both / requested | 63.5% | 60.2% | 35.3% | 46.7% |
| Challenge fill | 94.6% | 87.9% | 38.8% | 54.8% |
| Challenge heldout both / returned | 73.1% | 74.4% | 79.0% | 79.1% |
| Integrity violations | 0 | 0 | 0 | 0 |

V3 restored coverage vs V2 without forcing low-evidence candidates and slightly improved held-out metadata agreement among returned active results, but falls considerably below baseline/V1 on active requested-slot proxy. The proxy is not actual substitute quality; section and garment group may reflect merchandising organization. Type is directly used in ranking and is not independent. Therefore cannot conclude V3 clears quality gate. Separate blinded human or independent agent review must examine both false-positive invalid substitutes and false-negative abstentions, especially for recent scope.

Mechanical development-cohort audit: of 13 active V2-empty seeds where V1 offered candidates, V3 now accepts at least one of the old V1 top12 for 12. Of those old V1 candidate rows across these 13 seeds, 58 pass, 60 remain weak broad evidence, 7 category function conflict, 5 technical function unconfirmed, 5 root conflict, and 3 affirmative function conflict. This is gate attribution, not human correctness. Separate V2 blind review packet diagnoses coverage loss. V3 blind review packet compares fresh top-three shelves for V1/V3, with abstentions and unchanged cases included. Keys stay separate until judgments lock.

Decision: preserve evidence for both challengers. No production launch until independent evidence supports active-scope substitute quality, coverage tradeoffs and explicit compatibility truthfulness. Ship neither an indiscriminate full shelf nor an excessively empty one.
