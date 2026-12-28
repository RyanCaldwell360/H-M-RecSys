# M5: V4 specialist function guard research
Isolated, not production. V3 ranking and candidate retrieval are unmodified; V4 applies extra specialist gates only. Same article source and index, no raw customer data, paid API, new labels or user-facing claims.

## Freeze and reproducibility
Fresh 100 unique seed families, 50 historical-active/50 archive seeds, 60 root-balanced + 40 function-challenge including bag roots. All 300 prior pilot seed families excluded. Frozen holdout SHA256 `ca3fd37cc7201da105496487ccba88b426ba032e1c20102c4470abc275ad279f`. Freeze preceded new scoring; source rules developed using prior model-audited failures and synthetic controls only. An initial pre-evaluation smoke run was interrupted after noticing targeted-pair selection omitted reverse bag and dance cases whose learned root was costumes; the corrected regression explicitly covers both.

```
python freeze_holdout.py ../v12-baseline/public/data/shop-bits
python v4.py ../v12-baseline/public/data/shop-bits ../source/articles.csv
python blind_review.py ../v12-baseline/public/data/shop-bits
```

V4 uses literal source description/name and taxonomy for explicit functional specialty: dancewear vs fancy-dress costume and known theme compatibility (Christmas/Santa, Halloween, animal, pirate, princess/fairy/mermaid and superhero groups); rattles/teethers/comfort blankets vs plush toys, prioritizing the infant object function over shape words; mini handbag vs gym/weekend/overnight bag and explicit carry-style conflict. Unknown matching function is not inferred where a specialist signal is present; abstention is acceptable. Mini/large is a lexical use/capacity proxy, not measured volume. No theme assignment to ordinary holiday clothing based purely on Christmas wording. Broad themes are incomplete, and some themes overlap; no guarantee of fit. V3 device compatibility and category/score gates remain.

## Targeted regression (development evidence)
19/19 cases pass (13 synthetic positive/negative controls, six actual prior blind-packet candidate comparisons). Both observed Santa-vs-dance incompatibilities and the historical mini handbag vs gym/weekend bag example blocked; rattle vs soft toy/comfort blanket blocked. These are previously known defects and deliberate tests, not independent accuracy evidence. Rules contain no checks on single article IDs.

## Independent holdout (automatic/mechanical, same seeds)
| Metric | V3 | V4 |
|---|---:|---:|
| Overall slots returned (of 1200) | 932 | 878 |
| Overall fill | 77.7% | 73.2% |
| Any result, overall | 93/100 | 89/100 |
| Historical-active slot fill | 73.2% | 68.0% |
| Historical-active any result | 45/50 | 43/50 |
| Historical-active median returned | 12 | 12 |
| Historical-active heldout section+garment / returned | 68.8% | 67.9% |
| Historical-active heldout section+garment / requested | 50.3% | 46.2% |
| Challenge slot fill | 70.0% | 64.4% |
| Challenge heldout section+garment / returned | 78.9% | 78.0% |
| Specialist rule flags | 80 | 0 |
| Other family/department/scope/photo-path violations | 0 | 0 |

Specialist flags identify rule-detected conflicts or unconfirmed function, not independently verified mistakes. V4 zero is expected by construction; V3 flags included bag-capacity 16, bag function 1, costume/dance 23, costume theme 23, theme unconfirmed 6, infant function 11. V4 sacrifices four overall nonempty shelves (two historical active) and 54 slots; retains 92.9% of V3 active slots. Its non-independent eligibility checks and independent but imperfect source-organization proxies do not establish close substitution, user preference or recommendation quality. No photo bytes rendered; exact image path checked if available. Current stock unknown; active means recent purchase in 2020 historical window.

20-case blinded independent review packet generated comparing V3/V4 top three shelves, including different/same rankings and abstention strata; 8 cases have at least one empty slate. Review directions and key separated. Review required before integration. Coverage tradeoff is modest but meaningful; do not launch solely on automatic metrics. 
