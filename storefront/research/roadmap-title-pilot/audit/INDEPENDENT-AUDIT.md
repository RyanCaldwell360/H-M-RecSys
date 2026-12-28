# M4 title pilot: independent evidence and UX review

**Decision: do not publish the entire candidate-title set.** This is a separate model-reviewer's inspection, not human validation or an estimate of customer impact. The current production app is unchanged. The frozen 80-family stratified review contains 60 proposals and 20 abstentions, with 155 source article variants overall (125 within proposal families). All 33 multi-article reviewed families have only one unique source description, so identical variant descriptions do not stress-test contradictory family claims. The other 220 families received automated lexical/structure checks only, not manual semantic/UX review.

## Human-like reviewer judgment (not a human audit)

| Metric (denominator) | Count |
|---|---:|
| Supported proposals (60) | 55 (91.7%) |
| Semantically ambiguous (60) | 5 (8.3%) |
| Unequivocally unsupported/invented claim (60) | 0 |
| More useful than v12 raw/display name (60) | 37 (61.7%) |
| Neutral (60) | 11 (18.3%) |
| Worse (60) | 12 (20.0%) |
| Accept as candidate for a subsequent release experiment (60) | 37 |
| Hold for naming refinement (60) | 23 |
| Conservative/safe abstentions (20) | 20 |

These are ordinal judgments on a selected sample; no confidence interval or extrapolation to 47,224 families is warranted. A source-supported but generic name can be less useful than a source label. Accept means the proposed title is supported and judged useful, not that it has been released or shopper tested.

## Critical review examples

- **Plural/multipack meaning:** Lip balm from plural balms (2x2.8g), Necklace from plural necklaces and raw 4pk, Jersey scarf from plural tube scarves and raw 2-pack. The singular title can wrongly imply an individual item. Raw pack counts are flags for review, not permission to invent a confirmed count; plural titles and explicit supported set composition help.
- **Attribute scope:** Skinny-fit printed leggings from a pack description says three printed pairs. Do not imply all pairs printed. Raw 5PACK gives additional warning but is not itself sufficient for a verified pack count.
- **Noun/locale ambiguity:** Gilet for a tailored waistcoat is potentially misleading to a U.S. customer. Prefer source noun or properly controlled US synonym. Trainers, fancy dress costume and jumper are less serious locale issues.
- **Degradation despite semantic support:** Hat for BEANIE KNIT SLOUCHY; Jacket for a blazer-like double-breasted garment; Pyjamas for Velour pyjama; Soft toy for a mermaid-costumed toy; Embroidered dress for a sequin-embroidered dress. Noun-only and generic modifiers should not overwrite meaningful, supported differentiators.
- **Strong titles:** calf-length off-the-shoulder dress, high-waisted calf-length trousers, slim-fit ankle-length joggers, straight-leg denim jeans, water-repellent jacket. Preserve exact performance claim and never upgrade water-repellent to waterproof.
- **Abstention is safe but recoverable for many:** clear nouns after collection prefixes, or existing source descriptions with explicit smartphone case, denim shirt jacket, playsuit, on-ear headphones, waterproof hi-tops, iron-on patches, and multi-item set descriptions. Extend noun/synonym coverage only with tests on fresh data. Keep extra caution on the shirt-and-bralette pair or two-item costume/accessory sets, where collapsing to just one noun is misleading.

## Independent automated verification across the full 300 families

The companion `independent-audit-metrics.json` captures input hashes, sample counts, and deterministic results. Source spans matched the exact description strings, family shared components were present in each variant's components, and normalized emitted title tokens were supported by component value tokens. This verifies lexical consistency only: it cannot show that an extracted source phrase applies to the marketed product or quantify usefulness. The manual sample explicitly found qualifier and pack ambiguity despite exact span matches.

## Next gate for M4

1. Add **veto** for pack/quantity-marker cues, plural noun mismatches, multi-item nouns, scope/negation/usage ambiguity, potentially meaningful brand markers, and noun-only simplification absent measurable improvement. Keep original name fallback and original names searchable.
2. Prioritize the strongest source-backed differentiators (garment type, material *fabric construction as such*, fit, silhouette, neckline and length); avoid generic expected features displacing more useful facts. Preserve original and candidate side-by-side in review tooling. Do not claim composition from a fabric name.
3. Expand the noun dictionary and collection-prefix handling on disjoint training examples; freeze a separately selected holdout over product families. Oversample heterogeneous variant descriptions, short/blank descriptions, multi-packs, collaboration/brand markers, non-garment categories, and raw names that already read well.
4. On holdout, predefine an evidence/utility bar, review the intended *rendered customer title*, require no critical unsupported factual claim; pack/variant misstatement is critical. Report support, abstention, utility, and per-stratum errors separately. Consider only gated titles for a small staged release, with unchanged original title available as fallback.
5. Evaluate later with real user shopping tasks (accuracy identifying a target, time, wrong product/variant, comprehension). No CTR or conversion conclusions from a model review.

Artifacts: `independent-review-notes.tsv` is reviewer-entered row-level reasoning; `independent-family-judgments.csv` binds those judgments to exact product codes, display names and proposal titles; `verify_and_join.py` performs reproducible lexical validation and joins; `independent-audit-metrics.json` is computed output.

### Additional full-pilot risk screen (not full semantic review)

Across the 234 proposals, a case-insensitive raw-name cue screen flagged 29 names carrying a pack/count-like or set marker (23 had a pack/count-like cue, including 1p and other ambiguous shorthand). This is a review queue, not evidence of 29 incorrect titles or verified package sizes. Examples beyond the frozen review include plural hairbands reduced to Jersey hairband, plural scrunchies reduced to Satin scrunchie, plural tops reduced to a singular top, and plural strapless bras reduced to Bra. The raw-source caveat should block automatic replacements when package identity is uncertain. See `supplemental-pack-set-cue-screen.csv`.
