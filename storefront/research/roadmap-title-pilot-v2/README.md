# Shopper title guarded revision / fresh holdout — isolated R&D

**Not production.** Original v12 article-level catalog and prior title study remain unchanged. This candidate is a rule-policy refinement after the prior independent 80-case audit (55/60 supported, 5 ambiguous; 37 improved, 11 neutral, 12 worse). Rules are not an independently validated success. No model/API calls. No full-catalog generated title output or storefront changes.

## Fixed evaluation before generating candidates

We verified all 105,542 exact source article IDs, productCode and descriptions against the 3,299 exact v12 detail shards (prior ordered SHA chain `66e989966dcbe2d67e36e4d65258b96edf5b4dbef588b19180adba2151aa690c`; official source SHA `25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b`). v12 baseline in `../v12-baseline/public/data/shop-bits/`; prior first study captured concurrent M1-added swatchVersion metadata, while detail shards were exactly identical. True v12 metadata and earlier concurrent metadata hashes recorded separately in the fresh pin; all other metadata fields matched.

**Important limitation:** across all **47,224 productCode families**, no two articles within any family have different source description strings. There is no source-description heterogeneity to oversample. Rather than invent it, we oversample the closest measured variant risk: a non-color disagreement in raw catalog product type, product group, graphical appearance, learned category path, or facet assignment. This is actual article-level metadata disagreement, not proof a garment physically differs. Raw title spelling/color alone do not qualify. The pin stores the exact differing article pair and field values.

From 46,924 eligible families after excluding all 300 prior families, 13,678 have this metadata-disagreement proxy. The fresh SHA-ranked root × recent/archive-only, risk-stratified sample has exactly **200 disjoint families / 575 article records**, 135 multivariant, of which 110 metadata-different and 90 others. It includes 83 recent and 117 archive-only families. The fixed pin `fresh-holdout-pin.json` was written before revised candidate evaluation. Sample SHA-256 `c718037061d0bf40afc43a4c09a64236282fcfa944145c59effb3c41a76591db`. Rare strata and risky variant families are deliberately oversampled; unweighted proportions cannot be advertised as population estimates.

## Rule revision

- **Quantity and plurality.** A source-name pack marker (including 2p, 3pk, 5PACK, multipack) or explicit source-description piece/pair quantity triggers abstention rather than dropping count, inventing it, or applying a part's pattern/fabric to all pieces. Exact countable plural nouns in source (“necklaces”, “scarves”, “lip balms”) stay plural, with qualifier restriction when source suggests multiple items. No inferred pack sizes. Naturally plural garment categories (“jeans”, “shorts”) don't imply multipacks by themselves.
- **Specificity / utility.** A raw-title recognizable noun or meaningful style marker cannot silently disappear. Candidate only becomes eligible when a conservative lexical proxy detects a more informative explicit noun/modifier or clarifies an otherwise opaque title. Noun-only replacement of an already informative recognizable title abstains. Potential raw brand/collaboration/license identity markers trigger preservation without asserting brand claims. Raw source names and v12 display names survive separately; abstention has explicit display fallback.
- **Localized, precise noun evidence.** Explicit source “trainers” becomes sneakers, “pyjamas” becomes pajamas, “fancy dress costume” becomes costume; waistcoat no longer silently means gilet, localized to vest with its explicit construction when safe. Broaden lexical vocabulary across category roots (not just the reviewed examples) e.g. tube scarf, phone case, headphones, patches, water shoes, dog rain jacket, exact two-component set title. No inferred product type from code/title alone.
- **Meaningful descriptors first.** Add direct source lexical rules for explicitly supported constructions/textures such as puff sleeves, double-breasted, fine/rib knit, pleated, zip-front, balconette, push-up and velour. Guard local negation, trims, lining, multi-component fabric and incompatible roots. Prioritize substantive claim ahead of generic sleeve length. Keep at most two modifiers. All claims have literal same-article offsets; no composition percentages, unverified brand, prices, size, pack count or claims from images.
- **Family vs article.** Each exact article retains its own candidate and evidence. Family shared title requires every variant to support same noun, and modifier values intersection (never union). Check information-loss/identity guard on **every** raw variant. A family may abstain even when some variants have safe proposals. Existing display fallback remains exact v12 representative, and all article names/tags/facets/photos remain untouched. A lexical utility guard is a proxy; it is not a human assessment.

## Fresh holdout: proposal / proxy results, not semantic accuracy

| Metric (same 200-family holdout) | Prior rule | Revised rule |
|---|---:|---:|
| Family proposals | 160 (80.0%) | 105 (52.5%) |
| Family abstentions | 40 (20.0%) | 95 (47.5%) |
| Article proposals | 463/575 | 288/575 |
| Distinct proposed family title strings | 110 | 91 |
| Metadata-different stratum proposals | 92/110 | 63/110 |
| Other stratum proposals | 68/90 | 42/90 |
| Recent families proposals | 68/83 | 39/83 |
| Archive-only proposals | 92/117 | 66/117 |

Transitions: 104 both propose; 56 prior proposals now abstain; 1 prior abstention now proposes; 39 both abstain. Revised abstention reasons: 52 variant-level source/quantity/noun guard, 19 information-loss/identity guard, 24 no demonstrable lexical utility gain. **105 proposals** cleared the proxy gate: 78 share explicit modifiers (or more specific noun) and 27 opaque names converted to explicit noun; count/category not proof true usefulness. There are 14 duplicate-title excess among 105 proposals; one productCode remains one product family. Literal trace checks: **1,054** evidence spans, **658** family claim × variant checks. **14/14** synthetic regression tests pass.

**Semantic precision and actual usefulness on this fresh holdout remain unmeasured.** Neither 52.5% coverage nor the reduced collision number implies increased accuracy or customer lift. The candidate may omit legitimate detail, choose awkward syntax, or overgeneralize an exact lexical phrase; may also preserve an opaque old name or abstain on valuable improvements. Brand/identity detection is intentionally limited to strong signals, not exhaustive. A shared title can still replace an already adequate variant title if others gain and no machine-readable loss signal exists; reviewer should assess usefulness across all variants.

### Development audit regression examples (the earlier reviewed set only; not fresh holdout)

Four earlier ambiguous quantity/partial-pack cases now abstain, keeping original display:
- 0864372 “Lip balm” — exact source 2x2.8 g quantity preserved by fallback.
- 0921429 “Skinny-fit printed leggings”, 0829315 “Necklace”, 0757567 “Jersey scarf” — raw pack count markers are preserved, not generalized.
- 0815070 “Gilet” — new proposed “Button-front vest” with explicit waistcoat/fastening source, not independently re-reviewed.

These were known development failures; addressing them does not establish independent effectiveness.

## Independent review gate (next, no rollout)

`holdout-review-ready.csv` is fixed, all 200 rows, includes baseline/revised comparison, exact raw and v12 names, family and pre-guard titles, source description, scope, exact variant risk marker, source fields/tags/facets, selected literal spans and fallback. Reviewer should independently judge all **105** revised proposals (or freeze a deterministic subset before inspecting) and audit representative abstentions. Rate support (supported / partly supported / contradicted / unclear), shopper usefulness (improved / neutral / worse), and variant consistency; report denominators separately and compare to original source titles. No forced release on coverage. Parent previously proposed >=95% independent semantic support; actual usefulness should also materially improve, and title collision/identity concerns must be addressed. Preserve prior candidate, report uncertainty, source photos and data unaffected. Do not change rules based on this frozen holdout without treating it as development data and pinning a new one. No production edits before M4 independent review and product decision.

Reproduce: `python freeze_holdout.py` (verifies existing exact pin), `python evaluate_holdout.py`, `python test_v2.py`. The revision uses `baseline_rules.py` as a local frozen copy, imports preceding code separately for matched comparison, and writes only this research folder.
