# M6 scalable role/profile index pilot (isolated)
Engineering feasibility only, based on unapproved complementary styling V3. Separate from M5 substitute/similarity pipeline. Does not alter app/source V3 scoring or approve an outfit, claim buying affinity, user preference, fit or purchase lift.

## Architecture
Use exact frozen v12 archive of 105,542 article variants / 47,224 families. V3 candidate guard and exact packed WebP eligibility filter candidate universe; original embedded JPG photos are deliberately not added because that would change V3 tested behavior. Each eligible exact article goes into archive postings and into historical postings if recently purchased in Aug 24–Sep 22, 2020. For each department × complementary taxonomy role, group by explicit role, child, nominal color, department and boolean presence of every V3 profile cue checked by pair/slate guards and evidence/palette score. Preserve exact article ordinal and source evidence wording. A group representative supplies only equivalent guard inputs and scoring tier, never the article shown. Group counts prevent seed/selected family-only groups from passing. This is not a broad semantic embedding or learned fashion compatibility.

At query/precompute time:
1. Apply V3 seed guard; no results if unsupported, no backfill. Iterate allowed directed complementary roles in the same order as V3, distinct from similar-product categories.
2. Filter role postings by department, scope, group-level pair and existing slate guards. Select only highest (source evidence, nominal palette heuristic) tier. Exact mode then scans that tier to preserve original seed-specific SHA tie-break. Actual winning article rechecked by all V3 candidate, pair, scope and slate rules and exact-photo path.
3. Because exact hash tie requires looking at all top-tier articles, exact mode remains worst-case linear within a role. Bounded experimental alternative examines at most 512 article rows/role via deterministic circular group windows, round-robin across highest-tier groups, then runs identical article checks. This changes tie winners; cannot call it exact V3 output. If no safe row inside cap, abstain (no weak tier). Product choice change requires independent review; do not activate merely because score tier matches.
4. Precompute versioned static shards keyed by exact seed ordinal and scope, max 3 exact recommendation article ordinals. Use role postings only for offline generation. Demo emits only the 80 V3 frozen test shelves (not a full production precompute). Browser loads one selected article's shelf shard then exact displayed detail shards with existing worker. Missing/uncomputed, stale digest, unsupported scope, explicit empty row or validation failure hides Style with entirely. No canonical color variant substitution. Keep Similar products separate; never suggest "bought together." V3 source phrases can explain category/evidence, but nominal palette is heuristic only, no verified color harmony or actual visual fit. Existing scope active maps to historical; archive full historical, never current stock. 
5. Bind manifest schema, module, approved ranker and immutable catalog release digest. Validate exact ordinals, family distinction, role uniqueness, photo path and scope before publication; maintain product page keyboard and mobile accessibility. If ranker changes, reverify profile signature includes all features and exhaustive parity; grouping assumes scoring and guards depend only on signature except explicit family/scope/photo and seed/article tie.

## Benchmark
Frozen V3 80 tasks only, SHA256 96ef82c02f50fc0258175a223f9c80ee34f1982cbc3765ffb6c9eca9a45f629e. Original V3 output re-read for algorithmic replay, not blind reviewer packet. All 80 exhaustive results match original V3 saved result. Not independent recommendation accuracy.

Full source profile extraction 6.89 s, role index grouping 0.64 s; serialization separate. Archive 21 role files, 2,803 profiles, 53,975 eligible article members, 175,685 compressed bytes. Historical 21 role files, 1,802 profiles, 17,799 members, 68,346 bytes. Total 244,031 B gzip offline candidate postings (source scope includes excluded specialist/unsafe items; not every article is eligible).

| Same frozen 80 tasks | Exhaustive V3 | Grouped exact | Grouped bounded |
|---|---:|---:|---:|
| Nonempty / returned | 66 / 191 | 66 / 191 | 66 / 191 |
| Exact slate parity | 80/80 | 80/80 | 53/80 |
| Same evidence/palette tier slate | 80/80 | 80/80 | 80/80 |
| Exact article overlap | 100% | 100% | 74.87% |
| Total article visits | 864,449 | 175,944 | 57,901 |
| Total local ranking ms | 3,893 | 1,511 | 660 |
| Local p50 / p95 ms | 40.62 / 127.48 | 8.91 / 71.02 | 6.45 / 16.18 |
| Max article visits/seed | 23,653 | 21,731 | 1,536 |
| Max profile group visits/seed | N/A | 718 | 718 |

Grouped exact ~2.58x faster overall with complete parity. Bounded ~5.90x faster, same tiers and fill, but materially changes chosen articles due tie sampling; use exact as preferred if independently approved ranker passes QA and offline build time acceptable. Bounded choice is separate ranker-changing experiment, not authorized. Zero family/role/scope/department/photo/guard/replay parity failures; verified end-to-end ordinal decode for 80 prototype shelves. Three synthetic isolated JS tests passed for exact variant/scope lookup, unsupported/missing/abstention hide, wrong family/role/scope/ordinal and stale catalog release rejection.

Projection, NOT measured full build: 134,431 rows (archive full plus historical active seeds only) at observed 18.9ms/grouped query average ~42 minutes single-worker ranking; source eligibility means many unsupported roots abstain and real distribution differs from stratified holdout. Use bounded checkpointed batch tasks, publish only complete verified shards, parallelize by independent seed ordinal, validate dense output size and worker latency. No paid APIs and no raw customer records. V3 independent blind review pending. 
Demo result payload: 76 sparse shelf files plus release-bound manifest, 4,565 compressed bytes combined. Not a bound for production dense shards. Manifest explicitly marks unapproved ranker and isolated demo.
