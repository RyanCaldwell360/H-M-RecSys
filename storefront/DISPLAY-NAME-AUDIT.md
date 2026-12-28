# H&M name and product-family source audit

Source: exact pinned `articles.csv`, SHA-256 `25f21882053517f7684ea43f524225a9481a7bb9aab9cf0abfc7fe8c4576a72b`.

## Why the leading ampersand exists

The H&M Group announced [Introducing &denim – H&M’s new jeans brand](https://hmgroup.com/news/introducing-denim-hms-new-jeans-brand/) in August 2005. This is a genuine historical range marker, not randomly corrupted punctuation. The source contains 139 leading-ampersand rows across 71 product codes and 77 raw display strings, entirely variants of this marker (including a fused `&DENIMSkinny` and an abbreviated `&Den vintage strt ankle trash`).

For the shopper-facing display only, normalize the prefix to `Denim` or `Denim+`, with consistent spacing; maintain raw names in the source and retain the plus designation. No broad punctuation stripping or inferred rewrites.

| Raw name | Display name |
|---|---|
| & Denim Boyfriend LW denim | Denim Boyfriend LW denim |
| &DENIM Skinny shaping RW | Denim Skinny shaping RW |
| &Denim+ Lou shirtdress. | Denim+ Lou shirtdress. |
| &DENIMSkinny ancle RW brooklyn | Denim Skinny ancle RW brooklyn |
| &Den vintage strt ankle trash | Denim vintage strt ankle trash |

All 139 leading-mark rows repaired for display; all 105,403 other source rows unchanged (134 include legitimate interior ampersands). No names were empty or had surrounding whitespace. Future unknown leading ampersands are deliberately preserved. Tests confirm exact-source SHA, all-row bounded changes, idempotence and preserved punctuation.

## Product family counts

| Metric | Count |
|---|---:|
| Full source articles | 105,542 |
| Full product codes | 47,224 |
| Product codes with multiple articles | 23,158 |
| Product codes with exactly one article | 24,066 |
| Final-30-day article cohort | 28,889 |
| Final-30-day distinct product codes | 15,040 |
| Product codes with multiple recent articles | 6,371 |
| Product codes with exactly one recent article | 8,669 |

All article IDs share their seven-digit prefix with their source product code; zero mismatches. A maximum of 75 variants belong to any one product code. Do not group by text/name or color alone: 2,176 product families contain different raw names, 314 disagree in product type labels, 100 disagree in department labels, 96 disagree in product group, and 5,529 have multiple variants with the same color-group label. Preserve article-specific facts, exact image IDs, and filters. Family counts should be counted only when an individual eligible article satisfies all filters.
