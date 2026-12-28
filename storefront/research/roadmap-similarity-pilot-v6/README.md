# V6 ordinary-apparel content similarity — thermal/weather and identity evidence

Research only, not publication clearance. V5 blinded review failed strict zero-incompatible criterion because a warm-lined suede hi-top had a canvas-lined alternative; the comparator also offered a maternity jumpsuit to an ordinary jumpsuit seed. The V5 narrow ordinary-apparel scope and no-fit-guarantee policy remain. Recover legitimate conventional primary nouns (treggings/jeggings, parkas/anoraks/shackets/bombers/puffers, trench coats, hi-tops, romper suits) only when source type and learned ordinary root already corroborate. Raw type conflicts such as Top versus Jumpsuit remain conservative abstentions rather than inferring a canonical type.

General V6 pair gate: explicit warm-lining/thermal evidence compared across all eligible apparel including footwear, with faux fur/fleece/pile/wool lining, warm lining, down insulation, insulated footwear/garment phrases. General fabric lining or padded collar is not thermal evidence. Affirmative warm evidence must agree on both exact articles; explicit weather function evidence (waterproof vs water-resistant/repellent vs windproof) must agree, never imply performance equivalence. Negated weather terms excluded. Strengthen explicit maternity markers such as growing tummy fit/nursing use. No unsupported stock, sizing, fit, weather or material guarantees. Specialized domains still abstain. Source name types must agree exactly; only description/cat-supported ordinary identity. No forced slot fill.

Frozen before V6 coding and scoring: SHA256 b8ed01a684b78a7cbb181f50336ce573c256af3b1761397ecf2ac51afc4fa875, 100 fresh unique families excluding prior 500. Each scope 25 ordinary root-balanced, 10 thermal/weather source-cue stress, 5 special sizing source-cue stress, 10 specialist negatives. No reliance on earlier rankings for seed selection. Seven synthetic function controls passed before evaluation (one hyphenated phrase test led to regex correction before holdout scoring). Locked previous development example: thermal gate blocks ordinary fabric and canvas lining, keeps explicitly faux-fur-lined candidate. This is a regression check, not independent quality validation.

| Fresh holdout metric | V5 | V6 |
|---|---:|---:|
| Eligible seeds | 45 | 45 |
| Eligible seeds with shelf | 44/45 | 43/45 |
| Eligible top12 fill | 93.9% | 88.3% |
| Ordinary active coverage | 20/25 | 20/25 |
| Ordinary archive coverage | 19/25 | 18/25 |
| Thermal/weather stress shelf coverage | 5/20 | 5/20 |
| Thermal proxy section+garment match / returned | 85.2% | 100% |
| Active overall proxy section+garment match / returned | 48.5% | 46.7% |
| Declared thermal mismatch flags | 27 | 0 |
| Declared weather mismatch flags | 18 | 0 |
| 10 special-size + 20 specialist negatives | all abstain | all abstain |
| Integrity/path/scope/family/pair faults | 0 | 0 |

Full eligibility V5 60,071 → V6 60,539 exact articles; families 26,081→26,204. Recent eligible 17,007→17,026 articles, 8,670→8,645 families. Source metadata proxy is not a shopper relevance label and positive shelves are nonempty, NOT independently judged useful. Thermal proxy is based on only five positive stress seeds; no customer accuracy claim. The strict independent semantic gate still requires no incompatible cards, acceptable useful shelf coverage, and honest scope disclosure. Independent fresh blind packet compares A/B top-three shelves with explicit thermal, ordinary, sizing, and specialist strata; key opened only after reviewer lock.

Run from hm-roadmap-release:
```
python similarity-pilot-v6/freeze_holdout.py baseline/v12/public/data/shop-bits
python similarity-pilot-v6/v6.py baseline/v12/public/data/shop-bits source/articles.csv
python similarity-pilot-v6/blind_review.py baseline/v12/public/data/shop-bits
python m5-index-pilot/v5_adapter_pilot.py v6
```
Separate bounded adapter benchmark may assess engineering retention only. No full shelf generation or deployment.
