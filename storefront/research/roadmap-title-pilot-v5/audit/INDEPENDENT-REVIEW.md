# Independent V5 shopper-title review — source-text only

Reviewed only `independent-review-ready.csv` prior to freezing judgments. All 141 proposals and 30 stratified abstentions. No builder file or ranking inspected. Source CSV SHA and frozen judgment TSV hashes are in `frozen.sha256`. Abstention sample was 15 consistent and 15 type-conflict, with deterministic hash ordering, frozen before judging. All variant descriptions were checked equal for proposed families; exact per-variant raw names retained and expansion source-span strings verified. Raw aliases preserved in packet; actual UI visibility and visuals not verified. One agent's assessment, no human/customer accuracy claim.

## Results

| Proposal group | N | Readable + supported | Rate |
|---|---:|---:|---:|
| Specific type+feature | 46 | 43 | 93.5% |
| Type only | 44 | 42 | 95.5% |
| Expansion only | 51 | 22 | 43.1% |
| Primary total | 90 | 85 | 94.4% |
| Overall | 141 | 107 | 75.9% |

Gate ≥95% fails both aggregate and primary subset. Semantic support 136/141 (96.5%) with 5 ambiguous, no adjudicated outright invented claims. Readability 112/141 (79.4%), primary descriptor assessed as the readable headline and preserved style as secondary; expansion-only names must stand alone. 29 expansion-only names still missing clear garment noun, contain opaque codes or exposed price-like tokens. Utility: 64 primary improvements, 21 recognizable sleeve-only improvements, one source-backed quantity expansion, 21 neutral (source label restates existing clear name), 34 hold. Opaque style-names are not magically customer-readable merely because LS becomes Long-sleeve. E.g. BOAZ Long-sleeve TP, Essential Yucca Long-sleeve, Cissi 2-pack Short-sleeve, Nasa Long-sleeve Tee 19.99:-. The literal expansion is accurate but the headline does not achieve the customer goal.

Five ambiguous primary cases (0898439 Bra tops; 0880118,0833856,0533022,0627684 bodysuits): singular title versus plural source, with raw pack markers. No invented pack count, but could imply single garment. Source alone doesn't establish pack count. Other pack cases used plural nouns and preserved raw quantity codes without validating them. 0156227 four-pair expansion is source-backed by Four pairs of knee highs. 0858568 shirt description also includes bow tie; shirt descriptor true but may underdescribe compound offer; conservatively hold as future gate rule. No inferred fit/material/brand claims identified in proposed primary descriptors. “MANGO” remains source identity, not an inferred brand.

## Abstentions

25/30 plausible missed value (13 of 15 type-conflict, 12 of 15 consistent), 2 uncertain, 3 no meaningful missed value. Stratified sample deliberately overrepresents conflict; not a population-rate estimate. Many opportunities are safe literal sleeve expansion or source noun with a broadly conflicting metadata category, while exact type replacement needs more evidence. Examples: Rode Loafer → Imitation leather loafers (not real leather); Sunglasses Elton → Round sunglasses; Stavanger set → Fleece jacket and trousers set; 10p Mixed Terry → Hair elastics without metal clips (quantity unverified). Preserve raw identity and guards when source type conflicts; don't blindly trust description when variant-specific claims/metadata conflict.

## Recommended next candidate guard (developmental, not independently validated)

Primary headline source noun with literal source-supported specific feature, raw style alias secondary and retained per variant. Suppress singular headline if source noun explicitly plural and quantity uncertain; don't imply one item in multi-part offer. Avoid substituting a generic noun for already more informative style as a sole headline. Sleeve-only option only if retained raw name has recognizable garment noun and no ambiguous price-like/coded shopper-facing content; otherwise no promotion to primary. No unsupported material, brand, fit, quantity, size, price, or variants. The retrospective removal of five plural issues gives 85/85 primary labels classified jointly readable/supported; this is a selected subset of the same reviewed data, not a valid fresh test. A separate disjoint sample must validate any guard changes.
