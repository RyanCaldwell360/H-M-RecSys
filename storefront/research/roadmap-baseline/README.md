# M0: frozen search and integrity benchmark

**Frozen v12 commit:** `a749b086bfdd532197b8b8c1ff44908451498cc7` (H&M RecSys Lab). This is a local, offline benchmark—not a human experiment, browser timing measurement, or recommendation/purchase/conversion result.

## Contents and exact protocol

- `tasks.json` (SHA in `tasks.sha256`): 100 manually specified realistic search intents (agent-authored, not real traffic) across category (22), colour (20), material/fabric (17), detailed garment features (19), audience (12), and vernacular/spelling (10); 28 semantic smoke tests.
- `freeze_tasks.py`: original agent-authored fixture construction, no human subjects or engine results used in task selection.
- `label_source.py`: independent deterministic literal support labels from the original pinned H&M CSV SHA-256 `25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b`. Does **not** use learned taxonomy, facet assignments, query results, or model names to decide relevance. Uses original product type, perceived colour master, index group, description and original name. The index side supplies exact article IDs and observed eligibility only. `source-support.json` freezes those labels once. All 100 tasks have at least one source-supported recent family.
- `cross-variant-traps.json`: 24 deterministic real product-family counterexamples where one recent variant satisfies a colour, another satisfies an attribute, and no single recent variant satisfies both. Fixtures are frozen before evaluating these queries.
- `run_benchmark.mjs`: evaluator, works directly against the archived v12 or another compatible release. For the same frozen set, it estimates source-supported ranking and independently scans exact article facts for filter counts, validates returned exact article, family uniqueness, assortment eligibility and image mapping. Specific checks cover 4-color family 0892823, red filter/variant identity, pagination non-overlap and saved variant dedup. It does not treat the index's learned annotations as human-validated facts.
- `cold-payload-diagnostic.mjs` and its JSON output: separate fixed sample of new-engine compressed-file breakdown for default and multi-token queries; do not alter the original benchmark.
- `v12-results.json`: raw per-query top 10 article IDs, scored support, total results, latency, transferred bytes; per-case smoke and trap results; group/aggregate metrics. `query-results.csv`: compact query-level table.
- `v12/`: immutable git-archive copy of the 3 search engine source modules and generated search index at v12. The exact currently installed fflate package is vendored into this private snapshot for reruns; no credentials or raw customer transactions. `v12-snapshot-manifest.json` hashes every preserved file.

### Reproduce

Use Node v24 (supports TypeScript type stripping). From this folder:
```sh
sha256sum -c tasks.sha256
node run_benchmark.mjs ./v12 ./rerun-v12.json
# For any future compatible checkout, keep the SAME tasks, labels and traps:
node run_benchmark.mjs /path/to/new-checkout ./new-release-results.json
```
To independently regenerate source-support.json, use the original pinned CSV from the authorized working copy, and **the frozen v12 index for scope membership**:
```sh
python label_source.py --source /path/to/pinned/articles.csv --index ./v12/public/data/shop-bits --output ./regenerated-support.json
cmp source-support.json regenerated-support.json
```
Do not change these task or label files in response to measured ranking deficiencies. Maintain an additional fresh holdout for later iterations after engineers see this diagnostic suite. Future evaluator changes require versioning with frozen historical results preserved. Hashes embedded in each report verify input files; latency is nondeterministic.

## Results (v12)

| Metric | Baseline |
| --- | ---: |
| Scope | 105,542 exact articles / 47,224 families; 28,889 recent articles / 15,040 recent families; 105,100 actual photos |
| Source-supported nDCG@10 | 0.7422 |
| Supported precision@10 (unreturned counted zero) | 72.4% |
| At least one source-supported result @10 | 91/100 |
| Source-positive search with zero returns | 6/100 |
| MRR@10 (first supported result) | 0.8023 |
| Filter/identity/scope smoke | 28/28 |
| Real cross-variant traps | 24/24 |
| Duplicate family / wrong-scope violations in first result pages | 0 / 0 |
| Mixed sequence local p50 / p95 | 18.2 / 34.3 ms |
| Cold engine 12-query sample p50 / p95 | 33.9 / 65.0 ms |
| Cold compressed bytes p95 | 1.16 MB (1.11 MiB); excludes HTML/images |

By intent type: category .899 nDCG; colour .784; fabric .836; feature .653; audience .430; vernacular .698. The biggest gaps are audience matching and combinations of detailed features. All four `mens ...` queries returned zero despite known supported variants; `swimming costume` and `summer linen shirt` also returned zero. Black/high-waist/wide-leg type queries deserve explicit source-aware interpretation rather than broad token matches. `padded bra` returned results but no source-supported article in the top ten. Verified support for the `gold earrings` query is limited to literal original source wording, and missing support must not be treated as proof of irrelevance.

Timing uses Node execution plus local compressed-file reads/decompression, with filesystem caching that may remain warm. Cold means a new engine/index cache, not a cleared disk/browser/network cache. Warm mixed sequence means one engine finding different queries, not repeated identical searches. Neither establishes mobile performance; browser/phone validation must remain separate. All measured result counts are from historical catalog data, not current stock.

## Interpretation limits and release guardrail

The source-support relevance proxy is strict and binary: a displayed **exact article** must satisfy the original source predicates to receive credit. Missing support is **unknown**, not automatically user-perceived irrelevance; literal logic can miss paraphrases, misunderstand rare fit phrases or contextual/negated materials; some source type and colour labels are inconsistent. The ideal DCG denominator is the number of distinct source-supported families (capped at 10). The source criteria are independent of the search ranking but are not semantic human gold labels. Neither the task instances nor their binary relevance labels were authored or validated by human subjects. Use independent review later for ambiguous, subjective, and high-impact queries. All task groups are equally weighted by query, not real traffic. Do not imply click/save, conversion, or lift.

For later M4 improvements: look for >=10% relative improvement in the **source-support** nDCG proxy (~.816 or higher), fewer source-positive zero-results, no drop in major intent slices without an explained trade-off, 28/28 smoke and 24/24 actual trap passes, zero unique-family/scope failures, and no material regression in mixed/cold asset budgets. Real user evaluation must still use concrete tasks and separate metrics; this benchmark is an offline comparison, not an A/B test.

### Supplementary exact cold payload decomposition

The v12 base index load is 830,562 bytes (46,331 metadata + 662,824 core + 117,958 groups + 3,449 legacy photo metadata), before token postings and article-detail shards. These are compressed file bytes **excluding all actual image media, application JavaScript, HTML, CSS, network headers, caching and browser decode**.

| Query | Base bytes | Token postings | Article details | Total bytes | File reads |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default, no query | 830,562 | 0 | 13,602 | 844,164 | 8 |
| black high waist jeans | 830,562 | 281,792 | 95,685 | 1,208,039 | 33 |
| blue dress | 830,562 | 194,932 | 137,818 | 1,163,312 | 38 |
| rib-knit cardigan | 830,562 | 127,895 | 147,594 | 1,106,051 | 42 |
| mens hoodie (no result) | 830,562 | 54,754 | 0 | 885,316 | 6 |

These supplementary queries were chosen to explain the index workload, not as a new relevance holdout. Variation is principally postings and number of scattered product-detail shards. Their milliseconds differ from the 12-query cold summary because each measurement is sensitive to OS cache and concurrent workload; do not compare tiny timing differences. The bytes are deterministic for the frozen index.

Source-repository checkpoint: v12/ snapshot itself is not duplicated in source. Recover exact private v12 commit a749b086bfdd532197b8b8c1ff44908451498cc7 and locked dependencies, then pass that checkout as evaluator engine root. The frozen result/evidence fixtures reside here. An independent snapshot is separately checkpointed.
