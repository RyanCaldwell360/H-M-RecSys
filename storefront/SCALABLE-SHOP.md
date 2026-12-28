# Owner-private scalable storefront candidate: browser bitset revision (not deployed)

This is the **preferred no-extra-cost architecture**, based on live v8 source commit `287b4e4ad518d98469c8180eea9b9b20a2ed47aa`. Revision 0 of the separate private source checkpoint preserves the earlier server-query prototype. Revision 1 replaces it from clean v8 (do not overlay on revision 0 without removing its extra server API, generated shop-index and tests). No source push, publish, audience change, paid API or hosting upgrade has occurred. Local generated data uses immutable Wave64 corrected checkpoint: 100,517 category reviewed / 96,520 facets reviewed / 100,282 assigned / 235 appropriate empty paths / 20 authentic photographs. This is not the final catalog and is not the current live storefront.

## Reproduce from final immutable checkpoint

From the exact fresh v8 Site checkout, apply this source-only archive. All data outputs are intentionally excluded. Run:

```sh
SCALE=/workspace/scratch/cc87278c015f/hm-full-catalog-scale
FINAL="$SCALE/checkpoint-wave64-corrected" # change to final audited canonical checkpoint
python scripts/export-full-shop.py "$SCALE" "$FINAL" /tmp/hm-browse.json
node scripts/build-bitset-shop.mjs /tmp/hm-browse.json
npm_config_cache=/tmp/hm-shop-npm-cache node /home/agent/.codex/plugins/cache/openai-curated-remote/sites/1.1.7/scripts/install-dependencies.mjs
node scripts/build-shop-worker.mjs
node /home/agent/.codex/plugins/cache/openai-curated-remote/sites/1.1.7/scripts/build-site.mjs
node --max-old-space-size=2048 --test tests/*.test.mjs
```

The generated `public/data/shop-bits/` contains gzipped real historic catalog records, bitsets, and the compiled client worker. Keep only within the authorized owner-private Site and never in a public GitHub repository. Original sample research JSON remains intact; new browsing does not download it. Do not export unvalidated checkpoint records, infer current availability from purchase absence, or introduce unrelated photos. Only 20 original authentic photos and incomplete seven-day purchase sample aggregates exist; full active 30-day filter remains disabled. No customer records or credentials are exported. Site should stay private to Ryan; all requests use relative same-origin URLs (with same-origin credentials). Before using any production rollout, verify owner sign-in works and unauthenticated access to representative `/data/shop-bits/meta.json.gz`, core, detail and worker files is denied by private Site auth, including direct URL and API access. No server fallback or unauthenticated alternate location is used.

## Architecture: no dynamic search compute billed to host

- Existing shop filter sidebar, exact category hierarchy, full counts, faceted OR/AND, sorting, shareable query URLs, saved products, product deep links, 36-result incremental pagination. Actual result counts and order computed over all matching records, never the displayed page alone.
- Browser Worker loads one compressed bitset core containing category, facet, known-field and photo/activity flags; uses bitwise masks and popcounts. Search terms fetch only the hashed compressed posting shards needed. Results retrieve only relevant 32-row detail shards, with one dedicated 20-photo metadata file. Actual image downloads remain separate, lazy-loaded. Initial ordinal IDs list is not fetched until saved or direct item lookup. Warm caches capped at 16 token shards and 64 detail shards.
- 180ms debounce, stale request IDs canceled in worker and ignored by UI (in-flight shared asset reads may finish; no stale result replaces the latest query). User sees pending and error states. If native Worker is missing/fails, the same efficient static client engine runs locally rather than invoking server search. Native DecompressionStream gzip decoder falls back to bundled fflate 0.7.4 from previously installed lockfile, also tolerates HTTP auto-decoded gzip. Build declares existing dependencies explicitly; no paid model or external runtime service.
- No change to original Worker server entry, new search does not invoke server API. Thus expensive query CPU is moved to user's browser rather than assuming hosted free-tier execution. This does not establish zero marginal network/hosting costs under unknown Sites quotas. Avoid public or unsupported deployment.

## Measured locally at 100,517 reviewed products

| Metric | Revision 0 server prototype | Revision 1 browser bitset |
| --- | ---: | ---: |
| Generated data assets | 651 | 3,402 + 1 worker |
| Generated index/data bytes | 96,539,936 | 15,603,410 + ~12 KB worker |
| Biggest generated asset | 5,783,212 B | 636,517 B |
| Initial browser metadata/detail index traffic | ~265 KB but server processing | 688,338 compressed B, 4 GETs (excludes actual image media and app JS) |
| Initial local query wall time | 161 ms | 61 ms |
| Initial local query CPU | 274 ms on server simulator | 89 ms in browser-engine simulator |
| Initial heap delta | 46 MiB | 2 MiB JS heap + ~7.3 MB typed bitset ArrayBuffer |
| Warm identical initial query | server still loads core | 12 ms, 0 extra bytes |
| Black high-waist jeans, first vs repeated | 123ms / ~45MiB heap delta | 24ms / 9ms, 315,251 B / 0 B |
| Cotton shirts with facets, first | 117ms | 18ms, 209,968 B |
| Warm category query | server parses again | 5ms, 0 B |

These representative local Node measurements use actual compressed source bytes, not hosted RTT, mobile CPU, browser performance timings or peak process/isolate memory. Tests verify initial index payload below 1 MiB, individual compressed assets under 1 MiB. Browser worker code ~12KB. Completed build 3,520 files, ~43 MiB uncompressed; official local package helper succeeded, tar.gz 25,161,980 B. Generated archive is local-only and not a durable data transfer. Existing original photo assets and unchanged research datasets account for additional build bytes. Cold initial actual page traffic includes CSS/JS and image media, so not simply 688KB.

Official Sites capabilities disclose Cloudflare 128MB worker memory but no actual account CPU tier or archive byte cap. [Official Cloudflare limits](https://developers.cloudflare.com/workers/platform/limits/) list 25MiB individual static assets, 20k free/100k paid asset count, free CPU 10ms vs paid higher; browser static variant remains below published file count/size and avoids requesting server CPU for query semantics. Sites save/deploy schema does not advertise archive maximum; no actual hosted upload attempted. Runtime quotas or signed-in direct-asset access cannot be inferred from local packaging success.

## Verification

39 tests pass after build, including full 100k original evaluator parity for exact root/category/facet counts/known values/reviewed counts, relevance and name order; 36-record pagination, direct item, saved, synonyms, sample and photo scope; compiled browser module message protocol through explicit static compressed paths; gzip fallback and auto-decoded response; stale cancel IDs and no-native-Worker fallback. No physical mobile/browser signed-in test or hosted performance test performed. Final canonical checkpoint generation followed by full build/tests and owner-authenticated QA required. Ensure private asset access before release. Keep revision 0 as separate source-only engineering baseline, not deployed.
