# V6 generated titles, isolated v17 overlay handoff

Base commit db500c1ae23b9c59371ce8500560d7482c12584c, from git archive (does not contain large untracked native photo packs). Do not use this copy as a full release. Merge only these files into root's current source after independent evidence/UX approval:
- app/shop/bitset-search.ts
- app/shop/title-overlay-data.ts
- app/shop/title-shards.ts (new)
- tests/title-overlay.test.mjs
- tests/bitset-shop.test.mjs (only strips optional label from source comparator; exact raw fields still asserted)
- public/data/shop-bits/reviewed-titles-v6-82efb9e577127d03-* (203 nonempty JSON gzip shards, 1 presence bitset, 1 shard-hash manifest, 205 total files)
- remove public/data/shop-bits/reviewed-titles-v4-bf6ec7523377.json.gz
- rebuild worker.js with merged code, not overwrite competing worker edits. Do not modify product cards, PDP, or Product model; existing title-label and style resolver already consumes compatible optional displayLabel.

Output generation and reviewer artifacts remain private in title-v6-full/ (not published). Exact article-keyed fields and source style/type/productCode validation. V6 broad output supersedes V4; all 57 ambiguous V4 labels removed, raw source name retained. Optional typed loader verifies SHA of presence and shard-hash manifest before fetching; fetch only requested eligible ordinal chunks, verify shard digest and exact header, ID and source raw identity. Wrong/missing/stale/corrupt assets fail closed to current raw display. No fallback generated values. Manifest fetched only when some selected ordinal eligible. No raw ID index fetch solely for titles, only existing details path; max 32 cached title shards, batches bounded 6. Root should compare base index source hashes and preserve owner-private site.

Evidence: all 105,542 exact articles verified in integration test. 22,386 candidate articles in 9,966 families, 22,074 descriptors /312 verified sleeve-only details. No quantity expansion. New generator uses independent V6 audited policy + generic repetitive phrase veto; independent full mechanical audit and semantic source sample separate. Added binary raw shard hash manifest is derived from immutable generator assets only. Existing v17 parser unchanged. Gzip browser data ~346,815 bytes total across assets incl 6,570-byte lazy manifest. Do not load that whole dataset.

30/30 integration/regression tests, tsc noEmit passed. Cold default including compressed index + actual rebuilt worker + required presence bytes 1,000,865 <1,048,576; default first 36 zero label-eligible so no manifest/shard request, warm zero extra bytes. Actual user search queries often baseline already >1MiB; labels only loaded on eligible ordinals; root must remeasure default after recommendation merge. Physical viewport/signed-in visual QA not established. Root full build/test/publish required only after independent semantic results.

Test logs title-shard-tests.log, typecheck.log; full generation receipt ../title-v6-full/full-receipt.json; exact untouched data source checks asserted by independent audit; withdrawal 57 IDs ../v17-title-withdrawal/receipt.json.
