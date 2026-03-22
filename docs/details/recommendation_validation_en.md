# Recommendation Experiment Validation

This file is not for explanation ablation. Instead, it is a standalone template for recommendation-oriented validation experiments. The goal is to compare recommendation performance under different recommendation generation strategies, with a focus on the following three settings:

- `Vanilla`
- `Candidate-Cut`
- `EviXRec`

At the same time, we distinguish between two recommendation models:

- `MF`
- `SASRec`

The overall table layout follows the style of "`USER_TOP_PCT` as subsections, all datasets merged into one table, metrics on the left, and methods on the top", so that horizontal comparison is straightforward.

## 1. Experiment Goals

These experiments are mainly designed to answer three questions:

1. Whether `Vanilla` and `Candidate-Cut` are effectively the same
2. Whether `EviXRec` truly improves recommendation performance
3. Whether the same trend holds for both `MF` and `SASRec`

## 2. Recommendation Metrics

For the current recommendation validation, we suggest consistently reporting the following metrics:

- `HR@1`
- `HR@5`
- `HR@10`
- `NDCG@5`
- `NDCG@10`
- `MRR@10`

If needed later, we can also add:

- `NDCG@1`
- `MRR@1`
- `MRR@5`

## 3. Comparison Settings

### 3.1 Three Recommendation Variants

- `Vanilla`
- `Candidate-Cut`
- `EviXRec`

### 3.2 Two Recommendation Models

- `MF`
- `SASRec`

### 3.3 USER_TOP_PCT

Results are organized under the following four scales:

- `0.01`
- `0.05`
- `0.1`
- `0.5`
- `1.0`

## 4. Recommendation Result Table Template

#### USER_TOP_PCT = 0.01

<table>
  <thead>
    <tr>
      <th rowspan="2" style="text-align:center;">Datasets</th>
      <th rowspan="2" style="text-align:center;">Metric</th>
      <th colspan="3" style="text-align:center;">MF</th>
      <th colspan="3" style="text-align:center;">SASRec</th>
    </tr>
    <tr>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### USER_TOP_PCT = 0.05

<table>
  <thead>
    <tr>
      <th rowspan="2" style="text-align:center;">Datasets</th>
      <th rowspan="2" style="text-align:center;">Metric</th>
      <th colspan="3" style="text-align:center;">MF</th>
      <th colspan="3" style="text-align:center;">SASRec</th>
    </tr>
    <tr>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### USER_TOP_PCT = 0.1

<table>
  <thead>
    <tr>
      <th rowspan="2" style="text-align:center;">Datasets</th>
      <th rowspan="2" style="text-align:center;">Metric</th>
      <th colspan="3" style="text-align:center;">MF</th>
      <th colspan="3" style="text-align:center;">SASRec</th>
    </tr>
    <tr>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### USER_TOP_PCT = 0.5

<table>
  <thead>
    <tr>
      <th rowspan="2" style="text-align:center;">Datasets</th>
      <th rowspan="2" style="text-align:center;">Metric</th>
      <th colspan="3" style="text-align:center;">MF</th>
      <th colspan="3" style="text-align:center;">SASRec</th>
      <th rowspan="2" style="text-align:center;">▲%</th>
    </tr>
    <tr>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"><u>0.0294</u></td><td style="text-align:center;"><u>0.0294</u></td><td style="text-align:center;"><u>0.0294</u> (w=0.0)</td><td style="text-align:center;">0.0882</td><td style="text-align:center;">0.0882</td><td style="text-align:center;"><strong>0.1176</strong> (w=0.4)</td><td style="text-align:center;">33.33%</td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;">0.1471</td><td style="text-align:center;">0.1471</td><td style="text-align:center;"><u>0.1765</u> (w=0.0)</td><td style="text-align:center;">0.2353</td><td style="text-align:center;">0.2353</td><td style="text-align:center;"><strong>0.2647</strong> (w=0.2)</td><td style="text-align:center;">12.50%</td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;">0.1765</td><td style="text-align:center;">0.1765</td><td style="text-align:center;"><u>0.2353</u> (w=1.0)</td><td style="text-align:center;">0.2647</td><td style="text-align:center;">0.2647</td><td style="text-align:center;"><strong>0.3235</strong> (w=0.3)</td><td style="text-align:center;">22.22%</td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;">0.0939</td><td style="text-align:center;">0.0939</td><td style="text-align:center;"><u>0.0977</u> (w=0.0)</td><td style="text-align:center;">0.1772</td><td style="text-align:center;">0.1772</td><td style="text-align:center;"><strong>0.2033</strong> (w=0.2)</td><td style="text-align:center;">14.73%</td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;">0.1037</td><td style="text-align:center;">0.1037</td><td style="text-align:center;"><u>0.1118</u> (w=1.0)</td><td style="text-align:center;">0.1860</td><td style="text-align:center;">0.1860</td><td style="text-align:center;"><strong>0.2288</strong> (w=0.3)</td><td style="text-align:center;">23.01%</td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"><u>0.0802</u></td><td style="text-align:center;"><u>0.0802</u></td><td style="text-align:center;">0.0734 (w=1.0)</td><td style="text-align:center;">0.1601</td><td style="text-align:center;">0.1601</td><td style="text-align:center;"><strong>0.1991</strong> (w=0.3)</td><td style="text-align:center;">24.36%</td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### USER_TOP_PCT = 1.0

<table>
  <thead>
    <tr>
      <th rowspan="2" style="text-align:center;">Datasets</th>
      <th rowspan="2" style="text-align:center;">Metric</th>
      <th colspan="3" style="text-align:center;">MF</th>
      <th colspan="3" style="text-align:center;">SASRec</th>
    </tr>
    <tr>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
      <th style="text-align:center;"><code>Vanilla</code></th>
      <th style="text-align:center;"><code>Candidate-Cut</code></th>
      <th style="text-align:center;"><code>EviXRec</code></th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

## 5. Suggested Writing Order

We recommend presenting the results in the following order:

1. First compare `Vanilla` and `Candidate-Cut`
2. Then compare `Candidate-Cut` and `EviXRec`
3. Finally discuss whether the trend is consistent across `MF` and `SASRec`

If the gain from `EviXRec` mainly appears in `NDCG` or `MRR` rather than `HR`, that is a reasonable pattern, because reranking more directly improves ranking positions and does not necessarily change the hit set itself.

## 6. Notes

- If the candidate set is too small, for example if reranking is only performed within the final `top10`, then `HR@10` may remain almost unchanged
- A more reasonable comparison is to first keep a larger candidate set such as `top50`, and then produce the final `top10`
- `USER_TOP_PCT` should remain in subsection titles rather than being split into separate dataset-level headings
- `MF` and `SASRec` should be reported separately, but they can still be placed in the same table for side-by-side comparison
