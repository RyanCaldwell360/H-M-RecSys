# Owner-private H&M authentic-photo rollout overlay (local candidate, not deployed)

Base: exact v9 source commit `3f485155185c8113ebc7fcd7a2244f9012071b70`. The source-only archive contains implementation and tests, **no actual Kaggle images, generated catalog, customer records, credentials, or live release**. Root owns publication. Apply only named files to the fresh exact source. No public Git push, no paid API or hosting plan upgrade, no permission broadening.

## Why R2 bundles rather than 105k static assets

The current Site is already a Vinext Cloudflare Worker, not a static-only app. Sites `get_capabilities` explicitly supports R2 for uploads/generated files; set existing `.openai/hosting.json` `r2:null` to `"BUCKET"`. Existing `vite.config.ts` already declares this local bucket binding, and the local built `dist/server/wrangler.json` confirms it. Sites provisions the hosted bucket on deployment. The actual hosted storage/request quota and cost are not disclosed: use the supported existing Site provider only, do not upgrade or incur a charge if the provider prompts. A generic platform limit is not confirmed Site quota.

The official export is verified against the complete catalog's exact 105,542 IDs and expected 105,100 images. Duplicate/missing/unknown source IDs, wrong ZIP checksum, non-WebP/wrong dimensions, wrong image checksum, or nonmatching ZIP membership fail validation. Every converted image is <=300x400, exact product ID. The 20 original JPEG assets remain unchanged and take precedence. Nonexistent/failed images remain honest placeholders (no substitute). Actual counts come only after official outputs and upload receipt are verified.

Bounded bundles concatenate validated image records. Each entry has a fixed 90-byte header (8-byte magic, 10 ASCII article-ID digits, 8 decimal image-length digits, 64 hex SHA-256 digits) plus the WebP. Bundles are content-addressed and max 4 MiB (bounded Worker memory, no giant ZIP upload). Photo URLs are relative same-origin paths `/_hm/photo/<bundle sha>/<record offset>/<image length>/<article id>.webp`; Worker performs one bounded R2 read and validates exact record ID, length, WebP and SHA before returning it. Arbitrary offsets/IDs/lengths fail. The bucket itself is not public, no external image links or bulk-list/download endpoint. Responses are private/no-store, same-origin only. Browser uses existing lazy image loading; search index is independent of the R2 images.

The photo bitset covers every attached image. Only original 20 JPEG metadata records stay in `photos.json.gz` (3.2 KB baseline). Without that change the old warm shortcut would download almost every catalog record for a first query. New photo metadata is part of the ordinary existing 32-row product shards loaded for visible results only.

## Merge order and source files

Apply all ZIP entries except this readme as source overlays. No actual generated data included. Recency engineer owns `scripts/export-full-shop.py`, `app/shop/model.ts`, `app/shop/page.tsx` and separate recency tests. This overlay leaves all three untouched. It owns `tests/bitset-shop.test.mjs`, already updated to support verified complete recency default count. Verify merged tests after applying both. Home editorial copy now labels original 20 cards a curated preview of catalog photos, not the entire collection.

The generated empty allowlist initially does not accept uploads. Before staging, replace only `worker/photo-packs.generated.json` with the generated allowlist. Do not put bundle bytes, source ZIPs, full photo-index JSON, receipts, or tokens in Site Git. Keep them private in authorized scratch or private durable checkpoint. The generated allowlist is small (bundle SHA/size only). Retain canonical tagging and audit files untouched.

## Step 1: prepare official source files locally

Use actual authorized Kaggle saved-version outputs only: `hm-photo-manifest.json`, all listed `hm-photo-NNN.zip`, optional `hm-recency.json`. Verify notebook successful completion. Obtain files using supported authorized browser download and verify paths/bytes. Do not fetch unofficial sources. Ensure enough disk (original ZIP + output bundles; each file bounded independently). Python requires Pillow (verified installed in development cloud). Run in exact fresh v9 checkout with both source overlays applied:

```sh
python scripts/prepare-photo-packs.py \
  --manifest /authorized/kaggle/hm-photo-manifest.json \
  --catalog-ids public/data/shop-bits/ids.json.gz \
  --zip-dir /authorized/kaggle \
  --recency /authorized/kaggle/hm-recency.json \
  --out /authorized/photo-prepared
```

If the complete official recency file not yet available, omit `--recency`; validate recent/photo intersection separately when it is obtained. The prepare script writes:
- `photo-index.json` with exact article -> pack/offset/bytes/SHA mapping; validated counts and failure/missing IDs.
- `photo-packs.generated.json` with bundle SHA -> size and `allowUploads:true`.
- `bundles/<sha>.bin` for each immutable bounded bundle. Existing exact bundles can be reused; any discrepant existing content fails.

This operation checks all source ZIP hashes and individual WebP hashes and decodes every converted image. Keep originals until actual staged release passes; no need to re-download verified originals. Check actual bundle count/size, expected source totals and true photo failures. If any source ZIP missing, do not invent or silently substitute.

## Step 2: stage uploader in the same owner-private Site

Open latest supported Sites source helper, verify exactly Ryan alone has access (custom/one allowed owner, no groups/external). Copy only generated allowlist into `worker/photo-packs.generated.json`. Preserve existing v9 generated search index until media uploaded, including the 20 original photos and sample assortment. Use supported Sites build/publish owner-private flow. Run standard existing test suite + Python photo tests first. Verify live metadata for expected commit/audience and protected routes after deploy. Confirm unauthenticated GET + HEAD on a known generated photo path (using one index entry), HEAD on a known pack, and empty PUT on known pack are denied (401/403); no actual image payload unauthenticated. Also check prior /shop and representative /data/shop-bits assets still deny signed-out access. Stop/rollback if any privacy gate fails. No public or alternate access path.

The only write operation exposed by stage is `PUT /_hm/photo-pack/<sha>` for an allowlisted exact length and SHA. Unknown hashes/keys and body mismatch denied. Existing valid immutable content can be confirmed, not overwritten. An inconsistent existing object fails closed. The Sites identity-and-secrets guidance explicitly allows shared updates on a confirmed owner-private Site relying on the Sites dispatch boundary, including native service access; native service token is consumed by dispatch. Do not widen sharing or bypass the boundary. No generic uploader UI, arbitrary put key, delete, list, cross-user flow, public URLs or third-party external storage.

## Step 3: private bundle uploads and receipt

Use native Sites `get_site` service credential only if returned for this owner-private project. Send `OAI-Sites-Authorization: Bearer <value>` **only to the exact Site origin**, never download or log credentials. Uploader hardcodes this origin, disables redirects, and refuses unauthenticated GET/HEAD/empty PUT that are not denied before the first transfer.

```sh
python scripts/upload-photo-packs.py \
  --photo-index /authorized/photo-prepared/photo-index.json \
  --allowlist /authorized/photo-prepared/photo-packs.generated.json \
  --directory /authorized/photo-prepared/bundles \
  --receipt /authorized/photo-prepared/upload-receipt.json \
  --max-new 25
```

Launch with tty, wait for hidden stdin token prompt (getpass), send native credential via hidden stdin in the tool. Never add token argument/env/log. `--max-new` is optional bounded progress; repeat after checking no concurrent uploader. Receipt is written atomically per verified bundle. On resume, authorized HEAD revalidates already-verified bundles. Every new bundle is locally hash-verified, content SHA validated by Worker, hosted HEAD size/hash matched, and first/last image GET body SHA/length checked. A final full run without `--max-new` confirms all expected bundle HEADs. Stop on HTTP denial, unsupported provider or explicit paid upgrade; inspect errors and preserve work, never evade limits or share publicly.

After actual supported successful upload, inspect receipt: exactly all allowlisted SHA keys and sizes, correct Site origin. Verify additional independently chosen authentic article IDs across categories and recent cohort, including detail cards, search and original 20 JPEGs. Keep staged data and receipt for recovery.

## Step 4: build/photo-index final and close uploads

Re-export storefront through recency agent's verified official adapter, or legacy original export if recency is not ready. Never claim recent complete unless actual official complete transaction validation and full recency adapter verify. Apply photo routes after catalog export, before bitset rebuild:

```sh
python scripts/apply-photo-index.py \
  --catalog /authorized/hm-browse-with-recency.json \
  --photo-index /authorized/photo-prepared/photo-index.json \
  --receipt /authorized/photo-prepared/upload-receipt.json \
  --allowlist /authorized/photo-prepared/photo-packs.generated.json \
  --legacy-dir public/products \
  --out /authorized/hm-browse-with-photos.json
node scripts/build-bitset-shop.mjs /authorized/hm-browse-with-photos.json
node scripts/build-shop-worker.mjs
python - <<'PY'
import json
from pathlib import Path
p=Path("worker/photo-packs.generated.json")
d=json.loads(p.read_text()); d["allowUploads"]=False; p.write_text(json.dumps(d,separators=(",",":"))+"\n")
PY
```

Recheck scope.photos is exactly union of validated converted IDs + original 20 exact JPEG IDs, no substitute; missing/failed records without legacy photo remain empty. Keep truthful wording: "Photos are available for [scope.photos] historical articles"; do not claim full source photos served if official conversion failed or partial uploads.

Run `python tests/test_photo_packs.py`, `node tests/local-r2.integration.mjs`, supported Sites build and `node --max-old-space-size=2048 --test tests/*.test.mjs`, ensure no actual bundles/ZIPs in source or deployment archive. Publish same owner-private Site unchanged audience via normal helper. On final published version verify signed-out app+assets+photo GET/HEAD+pack HEAD and empty PUT all denied; authorized PUT with **empty body** to known pack must return 405 even for owner (upload permanently closed in final release). Authorized GET actual image bytes hash-match selected independently chosen source items and normal cards, exact catalog/active scope/count, mobile UX if supported. Re-check R2 binding persists between stages. If hosted rollback goes to v9 with `r2:null`, it may detach binding; do not assume data survives rollback. Keep recoverable local verified bundle checkpoint. Never report completion until final actual photo count and deployed image-route bytes verified.

## Local verification (no actual official photo data or hosted writes)

- Isolated exact-v9 source with these changes, old 20 photo generated data: build successful, all 41 Node tests passed (39 original + 2 route tests); 3 Python tests passed. Real local Cloudflare Miniflare R2 emulator confirmed bounded range behavior, R2 metadata/put/HEAD, correct photo and wrong-ID denial (synthetic bytes only).
- Synthetic stress inserted 105,100 test-only photo URL pointers into exact v9 catalog records in isolated temp data (no media uploaded, never deploy test artifacts). Rebuilt bitset then all 6 search tests passed. Restored original genuine generated data afterward. 3,559 compressed index assets, 19,539,580 bytes total, largest 652,378 bytes (under original <1 MiB single and 25 MiB total budgets); cold local search 709,018 compressed bytes / 5 requests, 35ms; repeated local search 7ms / 0 extra bytes. Photo media network excluded; these are local Node timings, not mobile/hosted performance. Source archive adds only code, no binary bundles. Actual image bytes/routes not yet available for verification until notebook finishes.
- Hosted R2 provisioning, upload token path, actual total storage/network requests/cost allowance and real signed-in mobile navigation remain unverified. Do not claim deployment/hosting success from local tests.
