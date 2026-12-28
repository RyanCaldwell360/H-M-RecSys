# H&M historical 30-day assortment source-only overlay

Source base: already deployed owner-private v9, commit `3f485155185c8113ebc7fcd7a2244f9012071b70`. This overlay itself is NOT a deployment. It contains only six files (adapter, hook, shopper scope UI/model and tests) plus this note; it contains no private H&M transaction data, no downloaded photos, and no simulated row counts marketed as findings.

## Apply only actual authenticated data

1. Apply all overlay files to the verified base (coordinates with photo overlay: photo agent owns post-export image integration, bitset builder and actual-payload tests; recency modifies the exporter hook, model and shop page). Preserve any later legitimate root edits/merges.
2. Use the downloaded private notebook's actual `hm-recency.json`. This adapter strictly rejects noncompetition provenance string, wrong full row count/date bounds, missing window days, invalid integer counts, unknown article IDs, duplicate keys, unexpected fields, article/day sum mismatch. These verify aggregate consistency, not provenance cryptographically; root must authenticate notebook output from owner's signed-in session. All 105,542 reviewed article records are required. No raw customer IDs or data imported.
3. Optional exporter flag:
   ```sh
   python scripts/export-full-shop.py "$SCALE" "$FINAL" /tmp/hm-browse.json --recency-json /path/to/hm-recency.json
   ```
   Or use the standalone adapter on a pre-existing canonical full catalog JSON (e.g. after photo overlay):
   ```sh
   python scripts/recency_assortment.py /tmp/hm-browse.json /path/to/hm-recency.json /tmp/hm-browse.json
   ```
   Both produce the same validated recency status/metadata, with an aggregate SHA-256. Without actual file, retain the previous sample status. `observedPurchaseCount` and `recentPurchaseCount` represent *only the final 30-day historical window*, not all-time purchases. Old sample fields removed from records not in the actual window. Preserve all product paths, facets and images.
4. Apply actual photo-index overlay if available and rebuild the bitset assets/worker/site. Test Python validator and Node before deploy:
   ```sh
   python -B tests/test_recency_assortment.py
   node --test tests/recency-assortment.test.mjs tests/shop-search.test.mjs
   node scripts/build-bitset-shop.mjs /tmp/hm-browse.json
   node scripts/build-shop-worker.mjs
   # use supported sites build helper, then all tests/*.test.mjs
   ```
5. Validate actual metadata assortment `status:complete`, date window `2020-08-24` through `2020-09-22`, 30 observed days, and count equal true recent bit count. Empty query defaults recent, explicit `assortment=archive` includes all 105,542, and scope buttons preserve filters. `assortment=observed` old URL aliases active. Saved (`saved=1`) defaults to full historical archive so past bookmarked items are not hidden. Verify active counts, category counts, exact item details and archive access in the deployed signed-in site; owner-private only. No current stock claim. If photo integration delayed, this recency release can stand alone preserving all 20 original authentic photographs.

## Validation

Synthetic-only Python unit fixtures: 15/15 tests pass, including duplicate keys, provenance string, official row count, window gaps and bounds, daily sum, last date, ID mismatch, privacy field rejection and preserved taxonomy/photos. Node: 11/11 passing (3 new scope/URL tests + existing 8 shop regression tests on real pilot). No actual Kaggle output had arrived during overlay development. No full browser build or hosted QA here; root must run final after merging actual source and photo overlay.
