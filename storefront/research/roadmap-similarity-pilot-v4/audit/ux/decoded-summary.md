# Independent UX V4 audit (decoded only after locking judgments)
Frozen blind judgments SHA256 c4ef76c31d2eac04854b7549c060fe54d49b2be58124da999bcb5991cd622289. Source descriptions/metadata only; not visual, human, representative, or purchase behavior validation. 20 deliberately selected stress cases; 11 active, 9 archive. A/B preferences were frozen before key access; tie=both similarly useful, neither=no suitable alternatives, including both empty.

| Scope | V3 preferred | V4 preferred | Tie | Neither |
|---|---:|---:|---:|---:|
| Active | 2 | 1 | 4 | 4 |
| Archive | 1 | 1 | 3 | 4 |
| All | 3 | 2 | 7 | 8 |

| Scope / method | candidate scores 3 close / 2 reasonable / 1 weak / 0 incompatible | empty shelves | shelves >=1 reasonable | shelves with >=1 incompatible |
|---|---|---:|---:|---:|
| Active V3 | 6 / 9 / 3 / 6 | 2 | 7 | 3 |
| Active V4 | 5 / 8 / 3 / 2 | 4 | 6 | 1 |
| Archive V3 | 5 / 5 / 3 / 4 | 2 | 4 | 2 |
| Archive V4 | 4 / 6 / 2 / 1 | 4 | 4 | 1 |
| All V3 | 11 / 14 / 6 / 10 | 4 | 11 | 5 |
| All V4 | 9 / 14 / 5 / 3 | 8 | 10 | 2 |

V4 cuts judged incompatible articles 10→3, incompatible shelves 5→2, while close-or-reasonable article count 25→23 and shelves with reasonable alternatives 11→10. This is better precision-oriented behavior but does not meet a no-incompatible gate. V4 remaining violations: case 04 butterfly wings kit returns bat-wing kit and a dance set lacking wings (wrong theme/type); case 14 Dracula dog cape returns hooded antenna/wings dog costume (wrong theme/form). A size-range concern remains in both case 07 DIV+ shacket, marked weak/conditional despite nearly identical description. Case 17 bag capacity is meaningful; V4 shelf is preferred due to nearer-capacity third option, though first two are materially smaller than seed (weak).

V4-specific empty shelves: 02 pirate dress and 13 vampire dress appropriately abstain because V3's clown/ordinary dress and black swan are not equivalent; 01 flamingo dress-up plush loses a reasonable general dress-up plush (different species, not exact), 12 wool comb loses a virtually verbatim exact functional match misclassified source Bag vs Other accessories. Both empty 10,11,19,20: no candidate evidence to judge catalog recall; cautious about device compatibility and comfort blanket specifically, but cannot prove useful results don't exist.

Recommendation: retain V4 precision direction, block/suppress suspect theme/form/size-compatibility combinations before any customer release, and repair exact functional-match recall such as wool comb; rerun frozen regressions and independent stress holdout without enforcing shelf size 12. Generic occasion, material or broad category equality isn't sufficient for "Similar alternatives." No label suggesting "complete the look," no claims of equivalent fit/size, thermal properties or compatibility. V4 not a human-validated outcome and no promotion just because audited score percentage improves.
