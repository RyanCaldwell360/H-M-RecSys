# M6 V2: selective taxonomy complement with cautious context preference
Preserved V1 in parent directory. New frozen test: 80 tasks, hash 23ae7f8e8dc773916d9e46268a2aa00ae9da25852a3f5d5e32c8d622cfca2a81. Verified zero seed-article and seed-family overlap with V1. Same stratification (70 supported adult-seed tasks, 10 unsupported controls). Rules were informed by observed V1 defects, then new holdout was frozen before scoring. No site changes.

V2 retains cross-root, same-department, scope and exact-photo-path eligibility. Adds literal maternity constraint, explicit sports/formal conflict restrictions, narrower safe categories and some category-pair checks. Shared explicit context cue is preferred; without cue the reason is candidly "Complementary category pairing; occasion unknown". Same/neutral colors rank second as a heuristic, no claim of visual/occasion fit. Seed-specific deterministic tie-break avoids exposing only historical popular products; not personalized ranking. One per complementary root, max three. Unsupported root stays blank.

| Measure (80 tasks each) | Baseline | V2 |
|---|---:|---:|
| Nonempty supported tasks (of 70) | 70 | 70 |
| Total suggested articles | 210 | 208 |
| Mean complement categories, nonempty slate | 3.00 | 2.97 |
| Distinct suggested product families | 17 | 196 |
| Lexical-context conflict flags | 4 | 0 |
| Unsafe-category flags | 9 | 0 |
| Pair-rule violation flags | 8 | 0 |
| Explicit context proxy support | 5 | 39 |
| Same/neutral color heuristic | 205 | 205 |
| Wrong scope/department/seed family/photo path | 0 | 0 |
| Unsupported control slates | 0 | 0 |

The metrics measure rule compliance, not independent quality. The extra diversity is mechanically influenced by tie-break and is not independently validated benefit. Most V2 suggestions (169/208) have only category pairing and no shared literal style/occasion cue. Lexical contexts can be misleading or insufficient; category classifications can be wrong. The nominal exact-color image paths are verified, not actual image rendering/pair visual compatibility. This is a feasibility result, not a production recommendation. Before integration, a reviewer should score the blinded packet on a separate task, apply the same standard to both slates, and report uncertainty. No purchase co-occurrence, personalization, causal lift, stock availability, or fashion-quality claims. Review packet contains private article-source records only; blind key separated. V2 can be reproduced by running `python pilot.py evaluate` from this directory.

Potential product shape only after independent quality gate: compact "Style with" on product detail, exact color variant photo, short category label and product title, no claim “bought together”; hide entire module if no candidates. Do not add automatically. Keep distinct from same-category “Similar products”.
