# Analytical methodology

## Scope and provenance

Use the verified v5 DataCo order-line dataset cleaned in Week 1. Week 1 retains 180,519 of 180,519 records and projects 53 original attributes into 37 retained attributes plus a source record number. Week 2 keeps the position field out of the analysis and does not reconstruct the 16 excluded attributes. The raw CSV, published field dictionary, cleaned CSV and rejection ledger are rehashed independently before and after inspection.

| Source | SHA-256 |
| --- | --- |
| Original CSV | `fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6` |
| Cleaned CSV | `c420230cd41b5c2dfa8266c11bfb16a1d6b3e925e3ff9a0c6c00d602416c51a4` |
| Publisher dictionary | `9828e34669bd6d77e3b4463364cc44a5d52446b5e246fc258758cfe592566c4b` |

## Grains, denominators and interpretation

- The cleaned CSV is read as text before explicitly parsing selected fields. Order and item identifiers remain strings. Duplicate item IDs fail validation, repeated valid order IDs are grouped, and conflicting order-level fields are omitted only from analyses that require the conflicting value.
- Actual minus scheduled shipping days is positive above schedule, zero at schedule, and negative below schedule. The recorded late, on-time and early rates use the three recognized noncanceled labels as the denominator. Separate tables retain canceled counts and reconcile a calculated positive delay with the existing binary risk flag.
- Recorded sales and profit use one line contribution per source record. Order totals are sums over distinct order groups, and product-category amounts stay at order-line grain. Alias checks inform field selection. Margin divides sum of profit by sum of sales. Zero denominators are undefined, and a loss means negative aggregate profit among profit-observed orders.
- Financial measures retain source units. No foreign exchange conversion, unsupported receipt or freight metrics, or causality claims are made.
- Blank and whitespace-only full-schema values are counted as missing. Valid extremes are retained. Numeric IQR diagnostics use 1.5 times the interquartile range. Sample variance, skewness and excess kurtosis are descriptive.
- Geographic analyses report aggregate markets and regions. Rate rankings and market–mode figures require at least 30 eligible orders per displayed group. Time series follow order dates and flag first and last months and years as potentially incomplete.
- Chi-square uses sufficiently supported contingency cells; Kruskal–Wallis compares order delay ranks with ties. Pearson, Spearman, Cramér's V, epsilon squared and Wilson 95% intervals are reported with sample sizes and limitations. Holm correction covers the tested exploratory family. None of these tests controls for unobserved confounding.

The expected academic effort is 30–35 hours. This is an assignment scope estimate, not a record of hours worked.
