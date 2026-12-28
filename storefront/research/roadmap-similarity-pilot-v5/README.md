# V5 similarity research — define a narrower, ordinary-fashion launch scope

Not deployed. Previous broad specialist similarity failed independent strict compatibility audit. V5 explicitly abstains for specialist domains, including costumes, tech, toys, pets, care, bags, swimwear, sleepwear, technical sports and unclear specialty sizing. It is not a claim that catalog items have been removed: the full catalog remains available for search/browse; recommendation eligibility is separate. No specialist exact-function exception in this first V5 candidate. An empty or uncomputed recommendation shelf must be hidden, not replaced with generic suggestions.

Affirmative source eligibility uses ordinary apparel root, second-level learned category, source product type and a corresponding primary noun in the opening description. Exclude explicit size-range designations (e.g., plus or maternity markers), specialist branch/use/function, uncertain primary identity. Pair gates: exact department, category second level, source type, distinct family; no incompatible explicit sleeve, rise, leg shape, hem length, size range, materially different heel height or documented weather performance. Exact article, image and variant evidence retained. Same textual category is not size or fit assurance. Missing physical dimension evidence is not a match when explicitly stated by another item. Score uses V3/V4 category/facet/text overlap and modest appearance/color; no forced slots. Do not display claims about equivalent size, fit, stock, use or guaranteed weather properties.

Frozen before scoring: SHA256 ec4893cf07425a94792f22fbefe7d9b1e7f4e75148944c986af35781b783138e, 100 new families disjoint from previous 400, 35 ordinary-root active + 35 ordinary-root archival (seven per root tops, bottoms, dresses, jackets/coats, footwear), 15 specialist negatives per scope. A root is not eligibility; 51/70 ordinary seeds eligible. Frozen exact v12 full product catalog and source CSV, no behavioral data. Run:
```
python similarity-pilot-v5/freeze_holdout.py baseline/v12/public/data/shop-bits
python similarity-pilot-v5/v5.py baseline/v12/public/data/shop-bits source/articles.csv
python similarity-pilot-v5/blind_review.py baseline/v12/public/data/shop-bits
```

Full source eligibility: 60,071/105,542 (56.9%) exact articles across 26,081/47,224 families. Recent eligible 17,007/28,889 (58.9%) articles, 8,670/15,040 families. Ineligible reasons: outside ordinary scope 27,408; missing affirmative primary identity 11,937; source type not affirmative 2,529; specialist branch 2,435; specialist use 849; explicit special sizing 286; specialist function 27. Counts are algorithmic scope decisions, not accuracy or proof that a rejected product is unusual. No filter is applied to search.

| Fresh holdout metric | V4 | V5 |
|---|---:|---:|
| Ordinary roots, shelf coverage | 70/70 | 50/70 |
| Ordinary active | 35/35 | 27/35 |
| Ordinary archive | 35/35 | 23/35 |
| Eligible seeds, shelf coverage | 51/51 | 50/51 |
| Eligible seeds, top12 fill | 97.9% | 94.4% |
| Eligible seeds, heldout section+garment / returned | 50.6% | 48.1% |
| Ordinary active heldout group/section / returned | 53.7% | 49.0% |
| Specialist-negative shelves | 23/30 | 0/30 |
| Declared V5 guard violations | comparator not constrained | 0 |
| Duplicate/self family, scope, department, photo path violations | 0 | 0 |

Type is both ranking feature and constraint, so not a relevance label. Garment group and section independently withheld but are organizational proxies, not adjudicated substitutes. V5 deliberately sacrifices scope, while maintaining comparable candidate coverage among eligible articles; we have NOT proven that shelf is useful or semantically safe. V4 has potential incompatibility flags by V5 rules (e.g. 34 sleeve, 16 leg shape, 12 heel height conflicts) but these are deterministic rule checks, not independent incompatibility judgments. No fit or size assurance. Active eligible quality must be adjudicated independently.

Blind review packet: ordinary eligible seeds sampled across roots (10 recent, 6 archive), two ordinary abstentions per scope, three specialist negatives per scope, randomly deterministic SHA/prefix stratification, up to 3 exact candidates per arm. A/B key separately locked until judgments; ordinary-normal useful shelf coverage and incompatible article count, scoped abstentions and lost reasonable alternatives must be reported. Do not extrapolate sampled reviewer judgments to customer traffic. The strict gate requires no incompatible recommendations in independently reviewed customer-facing candidate set, with ordinary-eligible usefulness and shelf coverage acceptable; report limitations of specialist abstention and lack of human/visual review.

Scalable handoff: V5 class extends V4/V3; `eligible(aid)` and exact `rank(aid,scope,method='v5',k=12)` preserve static adapter contract. Candidate method hook can be bounded/offline as long as every retrieved candidate still passes V5 pair_gate and exact scope/family guards. Use full eligible source, not a handpicked test set. Validate approximate retrieval recall against exact pools and shard payload before launch. Missing/empty shelf both hide UI, distinguished for telemetry/offline completeness. No live changes.
