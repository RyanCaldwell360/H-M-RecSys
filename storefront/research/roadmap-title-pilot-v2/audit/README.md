# Independent title V2 holdout audit

Audit date: 2026-12-28. One independent agent judged all 105 proposed titles / 286 variant records and 31 of 95 abstentions, from the pinned 200-family holdout CSV. The abstention selection was deterministic SHA ordering with up to two examples per distinct reason, not a representative random sample. Original names, literal descriptions, metadata and source semantics were inspected; previous candidate judgments were not treated as ground truth. All 105 proposed families happened to have a single distinct shared description across their variants, so this cohort tests metadata heterogeneity more than text differences. Photos were not visually inspected. No human labels, conversion proof, or catalog-wide accuracy claimed.

| Proposal dimension | Count / 105 |
|---|---:|
| Literal/semantic source supported | 99 |
| Ambiguous source or variant consistency | 5 |
| Unsupported functional subtype | 1 |
| More useful than original name | 75 |
| Mixed or equivalent | 15 |
| Less useful | 15 |
| Awkward adjective order/readability | 17 |
| Source-description consistent across variant metadata review | 101 |
| Uncertain print/appearance claims | 4 |

Joint stricter qualitative gate (supported + more useful + acceptable readability) = 58/105, not a shipping list or extrapolation. Recent 39 proposals: 36 supported, 3 ambiguous; utility 25 better, 8 mixed, 6 worse; 19 satisfy stricter gate. Archive-only 66 proposals: 63 supported, 2 ambiguous, 1 unsupported; 50 better, 7 mixed, 9 worse; 39 satisfy gate.

### Specific failures
- 0880330: Pool shoes with foot strap / original Swim Slider → **Water shoes** misidentifies intended function; pool slides ≠ aquatic shoes. Block this noun mapping rather than assume suitability.
- 0633935: athletic headband → Hairband can imply a different object, losing functional context.
- Four family-level print claims (0814967, 0624828, 0616368, 0825997) rely on identical source descriptions but appearance metadata includes Solid, Stripe, or Application/3D for some variants. This is an unresolved discrepancy, not proof description or metadata is correct. Refrain from family printed label until exact variant evidence is reconciled.
- Unnecessary generic titles: bumbag→Bag, hobo→Bag, wedge→Sandals, triangle/one-shoulder→Bikini top, hipster/Brazilian→Briefs, aviator→Sunglasses, straw→Hat. Some source terms are shorthand, but underlying descriptions explicitly support many attributes. They are important shopping distinctions and often deserve preservation ahead of less useful modifiers.
- Strapless bra title omits strapless functionality, polo-neck top omits polo neck, smartphone case loses model context and selfie-light feature (do not guarantee fit beyond supported model text). No unsupported stock, price, medical, certification or explicit model-compatibility claims detected in proposed titles. No clear lost pack quantities among proposed families; explicitly preserve set constituents and quantities.
- Adjective sequence reads less naturally in e.g. Jersey fitted skirt, Jersey long-sleeve dress, Jersey short dress, Jersey printed T-shirt, Mesh embroidered dress. Prefer Fitted jersey skirt, Long-sleeve jersey dress, Short jersey dress, Printed jersey T-shirt, Embroidered mesh dress.

### Abstentions (31 assessed of 95; not random prevalence)
20 reasonable; 7 mixed; 4 clear missed opportunities. Examples: a pair of hooks/eyes describes closure components, not pack quantity; Capri is a style name on a coat, not cropped pants; short shorts and calf-length culottes are explicit even though noun guard abstained. Positive safeguards include 2-pack preservation, nursing/maternity use, set inclusion, lace details and padded/strapless semantics. One legitimate abstention may preserve a source label that remains opaque or low quality; this is not a reason to force an unsupported title.

### Recommendation
V2 is promising relative to opaque merchandising codes but not ready for broad catalog publication. Require source-supported primary subtype/use, preserve meaningful existing shopper terms when corroborated, choose natural phrase ordering, no quantity inflation or loss, and resolve variant metadata conflicts conservatively. Separate evidence for exact article title versus family-level listing title; abstain at family level when article attributes legitimately differ. Retain original names and source metadata traceability. Refine on development cases (not this holdout as success measure), freeze new disjoint family holdout and mark independently supported, meaningful, readable and variant-consistent titles before any rollout. No blanket replacement, unsupported claims, or human accuracy assertion.

Files: proposal-judgments.json (all 105 manual notes); abstention-judgments.json (31); summary.json; independent_audit.py reproduces frozen judgment mapping from CSV. CSV SHA256 6c3b862053211cc8348e09457849e98409e99eb978df535ae3959de3a1fe57e3.
