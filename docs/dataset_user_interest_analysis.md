# Dataset User Interest Analysis

This note summarizes user interaction statistics for the datasets currently available under `code/preprocess/outputs`, with a focus on how suitable each dataset is for multi-interaction user-interest extraction.

## Scope

The following datasets currently have usable `history.csv` / `interact.csv` files:

- `Industrial_and_Scientific`
- `Movies_and_TV`
- `Office_Products`
- `TripAdvisor`
- `Video_Games`
- `Yelp`

## Statistics

User-history length is computed from `history.csv` as the number of interacted items per user.

| Dataset | Users | Interactions | Avg Hist | P50 | P90 | P95 | P99 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Industrial_and_Scientific | 11,041 | 77,071 | 6.98 | 6 | 10 | 13 | 21 | 99 |
| Movies_and_TV | 297,529 | 3,410,019 | 11.46 | 7 | 19 | 29 | 71 | 3509 |
| Office_Products | 101,501 | 800,357 | 7.89 | 6 | 12 | 16 | 29 | 323 |
| TripAdvisor | 653,754 | 878,561 | 1.34 | 1 | 2 | 3 | 6 | 299 |
| Video_Games | 55,223 | 497,577 | 9.01 | 6 | 15 | 20 | 43 | 815 |
| Yelp | 1,987,929 | 6,990,280 | 3.52 | 1 | 6 | 11 | 36 | 3048 |

## High-Interaction User Ratios

These ratios are useful for estimating how many users have enough behavioral evidence to support richer interest extraction.

| Dataset | >=5 Interactions | >=10 | >=20 | >=50 |
|---|---:|---:|---:|---:|
| Industrial_and_Scientific | 99.85% | 12.54% | 1.25% | 0.04% |
| Movies_and_TV | 99.99% | 31.23% | 9.50% | 1.92% |
| Office_Products | 99.98% | 18.62% | 3.03% | 0.24% |
| TripAdvisor | 1.83% | 0.25% | 0.02% | 0.00% |
| Video_Games | 99.99% | 23.65% | 5.46% | 0.76% |
| Yelp | 14.44% | 5.90% | 2.26% | 0.64% |

## Interaction Concentration

The following table shows how much of the interaction volume is covered by the most active users.

| Dataset | Top 1% Share | Top 5% Share | Top 10% Share |
|---|---:|---:|---:|
| Industrial_and_Scientific | 4.04% | 13.00% | 21.17% |
| Movies_and_TV | 13.98% | 28.49% | 38.46% |
| Office_Products | 5.78% | 16.18% | 24.98% |
| TripAdvisor | 6.49% | 17.88% | 26.85% |
| Video_Games | 8.38% | 20.66% | 30.05% |
| Yelp | 24.39% | 44.64% | 56.09% |

Yelp is especially concentrated: the most active 10% of users account for more than half of all interactions.

## Dataset-by-Dataset Interpretation

### Movies_and_TV

- Best overall dataset for multi-interaction user-interest extraction.
- Highest average history length among the analyzed datasets.
- A large fraction of users have enough history to support multiple stable interests.
- Suitable for both broad experiments and head-user experiments.

Recommended starting range:

- `USER_TOP_PCT=1.0`
- `USER_TOP_PCT=5.0`

### Industrial_and_Scientific

- Good fit for user-interest extraction.
- Median history length is already 6, which is enough to support multiple preference points for many users.
- Strong candidate for controlled selector comparisons.

Recommended starting range:

- `USER_TOP_PCT=5.0`
- `USER_TOP_PCT=10.0`

### Office_Products

- Also suitable for user-interest extraction.
- Slightly weaker than `Industrial_and_Scientific`, but still dense enough for meaningful interest mining.
- A reasonable second e-commerce dataset for comparison.

Recommended starting range:

- `USER_TOP_PCT=5.0`

### Yelp

- Very large dataset, but highly sparse at the user level.
- Median history length is only 1.
- Interest extraction is more realistic on head users than on the full population.
- Strong long-tail behavior makes it useful for studying sparse-interest selection.

Recommended starting range:

- `USER_TOP_PCT=1.0`
- `USER_TOP_PCT=5.0`

### Video_Games

- Strong candidate for user-interest extraction.
- Denser than `Office_Products` and clearly much better than `Yelp` or `TripAdvisor`.
- Median history length is 6, with good upper-tail support for extracting multiple interests from active users.
- Suitable for both selector comparison and richer multi-interest extraction.

Recommended starting range:

- `USER_TOP_PCT=1.0`
- `USER_TOP_PCT=5.0`

### TripAdvisor

- Least suitable dataset for extracting multiple stable interests from interaction history.
- Most users only have one interaction.
- Better viewed as a sparse-data or hard-case dataset rather than a main interest-extraction benchmark.

Recommended starting range:

- very small head-user subsets only

## Overall Recommendation

If the goal is to extract richer user interests from multiple interactions, the recommended priority order is:

1. `Movies_and_TV`
2. `Video_Games`
3. `Industrial_and_Scientific`
4. `Office_Products`
5. `Yelp`
6. `TripAdvisor`

In short:

- `Movies_and_TV` is the strongest dataset for multi-interest extraction.
- `Video_Games` is also a strong candidate and belongs in the top tier.
- `Industrial_and_Scientific` and `Office_Products` are solid choices.
- `Yelp` is better suited to head-user extraction than full-population extraction.
- `TripAdvisor` is too sparse to serve as the main dataset for rich user-interest extraction.
