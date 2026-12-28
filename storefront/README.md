# Storefront v22 — pre-ML checkpoint

This branch checkpoints the source of the published storefront at native source commit `4193167f3fd5f61f205f47d328de825b268c880b` (December 28, 2026). The parent repository's original Python app and data remain untouched. This is a public **code/research-methods checkpoint**, not a public copy of the owner-private deployment or generated data library.

## Restore and run

- Owner: obtain `HM-Storefront-v22-Private-Source-and-Generated-Data.zip` from your private project archive (SHA-256 `40cfcaffbb703e173cea8900444bced046049cead55d2101b7146ce12f4acaf4`). It contains the complete exact tracked v22 tree including the generated catalog/search, title and recommendation shards, and experimental receipts. It excludes Git credentials and the separately stored native photo packs.
- In `storefront/`, run `python scripts/restore-private-snapshot.py /path/to/HM-Storefront-v22-Private-Source-and-Generated-Data.zip` to restore generated data only. Use `--include-hosting` only if operating the original owner-private Site. Host-specific photo tooling requires an explicitly authorized `HM_PRIVATE_SITE_ORIGIN`. Do not re-upload private assets to GitHub.
- `npm ci`; `npm run dev` or `npm run build` (native Site deployment configuration and image packs remain separate). `npm run test` runs app tests; the frozen full-catalog validations require the restored generated assets. The signed-in live-site visual and real-device checks remain outstanding.

## Pre-ML baseline

- All 105,542 articles have reviewed category and facet annotations; 47,224 families (15,040 in the historical recent assortment). The learned hierarchy supports search, filters and navigation.
- 22,382 evidence-backed article-title labels; Similar alternatives V6: 77,175 nonempty article/scope shelves and 230,588 exact candidate cards. Style with V5: 62,871 nonempty article/scope shelves and 125,553 exact candidate cards. These are scoped heuristic/content-based methods, not a trained customer personalization model.
- Fixed 100-query source-relevance benchmark nDCG@10 0.742→0.836; 150 automated checks passed for the native v22 deployment. Independent model and structural checks are not evidence of customer behavior lift.
- Next research: chronological train/validation/test, popularity and collaborative-filtering baselines, then compare tags as additional features in the same holdout. No paid inference dependency is required for the initial offline study.

Published source hashes and intentional export exclusions: `SOURCE_CHECKPOINT.json`. Existing 20 public sample photographs are unchanged; the full photo archive and generated artifacts are not published here. The source exports four owner-specific photo-operation scripts with the private origin parameterized, not hard-coded.

---

## Historical source README

# Storefront

The active H&M recommendation storefront. It uses vinext/React, ships as a Cloudflare-compatible worker, and consumes the typed catalog plus baseline recommender in `app/data/catalog.ts`.

```bash
npm install
npm run dev
npm run build
```

The root project README documents the recommendation logic and TIGER roadmap.

## AgenticTagger (catalog representation)
Adapted from Xie et al., [AgenticTagger, arXiv:2602.05945v2](https://arxiv.org/abs/2602.05945), section 4. The catalog of 20 real sample items is the input; no customer histories are used to construct tags.
- `scripts/agentic-tagger.mjs` implements bounded breadth-first vocabulary construction, batched annotator callbacks, revision from uncovered-item reports, and a separate constrained assignment pass. Each item gets one best label per level, with early termination if no supported child exists.
- `scripts/agentic-tagger-catalog.mjs` captures catalog-specific ChatGPT-assisted offline architect and annotation decisions. Initial sample of eight products; full-catalog checks revealed two activewear items that did not fit. The next vocabulary pass adds the missing category. Large groups split with a threshold of four for this unusually small sample (not the paper's large-corpus thresholds).
- `app/data/agentic-tags.json` is the immutable generated vocabulary, refinement report and item assignments. Rebuild using `npm run tags:rebuild` (Node 22.13+ with native TS stripping). This replays recorded decisions; it does not call a model. Use fresh independent LLM callbacks for new corpora, representative sampling and feedback; the offline pass is not an independent multi-model reproduction of the paper. The pipeline rejects invented labels and invalid item IDs.
- The storefront defaults to an illustrative tag-path similarity scorer (45%), popularity (35%), colour (20%); original baseline is selectable in model notes. Filters and product details expose the learned path. This is not the paper's trained ranker or generative retrieval; no lift is claimed. Next: larger catalog, independent LLM role calls, time-split purchase-history holdout (Recall@K, NDCG@K and coverage/utilization), and a properly controlled online test if traffic is available.

For a new dataset, use `semanticAgentRoles(invoke)` and `diverseSample` from `scripts/agentic-tagger-roles.mjs` with `buildVocabulary`. The caller supplies a JSON-returning LLM invocation function, with distinct architect/annotator model choices if available. Those provider-neutral prompts are included, but no external model account is configured or called by this release.

## 1,000-article AgenticTagger research pilot

The live /tag-lab route is separate from the 20 photographed storefront items. It reports real batched ChatGPT-agent labeling, root refinement reports, child descriptor construction, constrained final assignment and an independent LLM audit. Read the downloaded JSON run trace for actual models, source commit, sample seed and measured counts. The sample can be reproduced from the source articles CSV via `python scripts/sample-agentic-pilot.py articles.csv sample.jsonl`. This is a metadata-only experiment; it does not establish recommendation lift or human-label accuracy.
