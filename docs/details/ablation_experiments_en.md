# Ablation Study Design
This file now follows a workflow of first fixing one primary dataset, running all metrics and all ablations end to end, and then extending to a unified multi-dataset summary. The current recommendation is to use `Industrial_and_Scientific` as the primary dataset, fully covering the five metric groups `lexical`, `semantic`, `llm`, `other`, and `mismatch`; once the conclusions are stable, the same template can be extended to `Video_Games`, `Office_Products`, `Movies_and_TV`, `Yelp`, and `Industrial_and_Scientific`.
The overall table layout is organized by scale subsections, with all datasets combined in one table, settings on the left, and metrics on the right, so that ablation trends can be compared horizontally across datasets.

## Scale Definition

The scale labels below are dataset-specific aliases for concrete `USER_TOP_PCT` settings. Since the exact thresholds may differ across datasets, this mapping table is defined explicitly at the front of the document.

| Dataset | Small | Medium | Large | Extra-Large |
|---|---|---|---|---|
| `Industrial_and_Scientific` | `0.5` |  |  |  |
| `Video_Games` |  |  |  |  |
| `Office_Products` |  |  |  |  |
| `Movies_and_TV` |  |  |  |  |
| `Yelp` |  |  |  |  |

## 1. Current Stage Goal
At the current stage, we focus on one thing only: first fix the experimental protocol on one primary dataset, and then extend the same template to multiple datasets.
Suggested completion criteria:
- All 5 ablation groups are fully run: finetuning, context, interest selection, routing, and reranking
- All 5 metric categories have results: `lexical`, `semantic`, `llm`, `other`, and `mismatch`
- Each metric clearly indicates whether larger or smaller values are better
- Column names, model names, and directory names remain consistent across all summary tables
- At least one stable scale is completed first, for example the `Small` scale
## 2. Data Scale Plan
Here, “data scale” primarily refers to the table-level scale label. At the current stage, the goal is not to run multiple scales in parallel, but to first stabilize the full pipeline at one scale. Concrete `USER_TOP_PCT` values can still be kept in run commands when needed.
| Stage | Scale | Purpose |
|---|---|---|
| Main experiment stage | `Small` | First complete all metrics and all ablations on one dataset |
| Expansion stage | `Medium` / `Large` / `Extra-Large` | After the main conclusions are stable, verify whether the trends remain consistent under scale expansion |
## 3. Metric Scope
### 3.1 Full Metric Set Used in This Version
The templates in this file are filled according to the full set of fields in the result `csv`, rather than keeping only representative metrics.
- `lexical`: `BLEU-1`, `BLEU-2`, `BLEU-3`, `BLEU-4`, `ROUGE-L`
- `semantic`: `BERTScore-P`, `BERTScore-R`, `BERTScore-F1`, `BartScore`, `BLEURT`, `GPTScore-RefHypo`, `GPTScore-HypoRef`, `GPTScore-AvgF`, `GPTScore-HarmF`
- `llm`: `Relevance`, `Coherence`, `Faithfulness`, `Plausibility`, `Helpfulness`, `Overall`
- `other`: `Distinct-1`, `Distinct-2`, `USR`, `FMR`, `FCR`, `DIV`, `FP`, `FR`, `FHR`, `D-FHR`
- `mismatch`: `count_mismatch`, `count_match`, `mismatch_rate`, `match_rate`, `avg_explain_chars`, `avg_explain_words`
Here, `count_total` is no longer shown as a separate column. Instead, it is folded into the scale subsection title, for example `Scale = Small (xxx)`. It is currently left blank and can be filled with the sample count after the experiments finish.
### 3.2 Metric Direction Quick Reference
| Metric | Direction |
|---|---|
| `count_mismatch`, `count_match`, `avg_explain_chars`, `avg_explain_words` | Descriptive statistics, with no uniform better-or-worse direction |
| `BLEU-1`, `BLEU-2`, `BLEU-3`, `BLEU-4`, `ROUGE-L` | Higher is better |
| `BERTScore-P`, `BERTScore-R`, `BERTScore-F1`, `BLEURT`, `GPTScore-RefHypo`, `GPTScore-HypoRef`, `GPTScore-AvgF`, `GPTScore-HarmF` | Higher is better |
| `BartScore` | Usually higher is better |
| `Relevance`, `Coherence`, `Faithfulness`, `Plausibility`, `Helpfulness`, `Overall` | Higher is better |
| `Distinct-1`, `Distinct-2`, `USR`, `FMR`, `FCR`, `FP`, `FR`, `match_rate` | Higher is better |
| `DIV`, `FHR`, `D-FHR`, `mismatch_rate` | Lower is better |
## 4. Suggested Execution Order
It is recommended to proceed in the following order, rather than spreading across multiple datasets from the beginning:
1. First fix `DATASET=Industrial_and_Scientific` and `USER_TOP_PCT=0.01`
2. Run the full results for all 5 ablation groups
3. Fill in the corresponding 5 metric categories for each ablation group
4. Finally organize everything into unified summary tables and paper-ready descriptions
Benefits of this order:
- When something goes wrong, it is easier to identify whether the problem comes from the model, evaluation, or summarization scripts
- Correlations across metric categories can first be understood clearly on a single dataset
- When extending to more datasets later, results only need to be filled back into the same summary-table template, without redesigning the table structure
## 5. Ablation Settings
All commands below are assumed to run on `Industrial_and_Scientific` first.
### 5.1 Finetuning

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-finetune/no-finetune,w-o-finetune/pseudo-finetune" \
bash shell/module6-evaluate.sh
```
### 5.2 Context Variants

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-context/history-only,w-o-context/user-interest,w-o-context/item-feature,w-o-context/joint" \
bash shell/module6-evaluate.sh
```
### 5.3 Interest Selection

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-selector/no-selector,w-o-selector/embedding_llm_selector" \
bash shell/module6-evaluate.sh
```
### 5.4 Routing

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-routing/no-routing,w-o-routing/with-routing" \
bash shell/module6-evaluate.sh
```
### 5.5 Reranking

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-rerank/no-rerank,w-o-rerank/with-rerank" \
bash shell/module6-evaluate.sh
```
## 6. Multi-Dataset Ablation Summary Templates
Section 6 is uniformly organized by scale subsections. Under each scale, the five ablation groups are listed separately, and each table merges all datasets together, making it easier to directly compare whether ablation trends are consistent across datasets.
<h3>Scale = Small</h3>
<h4>6.1 Finetuning</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.2 Context Variants</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.3 Interest Selection</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.4 Routing</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.5 Reranking</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h3>Scale = Medium</h3>
<h4>6.1 Finetuning</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.2 Context Variants</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.3 Interest Selection</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.4 Routing</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.5 Reranking</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h3>Scale = Large</h3>
<h4>6.1 Finetuning</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.2 Context Variants</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.3 Interest Selection</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.4 Routing</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.5 Reranking</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h3>Scale = Extra-Large</h3>
<h4>6.1 Finetuning</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>pseudo-finetune</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.2 Context Variants</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="4" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>history-only</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>user-interest</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>item-feature</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>joint</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.3 Interest Selection</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>embedding_llm_selector</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.4 Routing</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-routing</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h4>6.5 Reranking</h4>
<h5>lexical</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BLEU-1</th>
      <th style="text-align:center;">BLEU-2</th>
      <th style="text-align:center;">BLEU-3</th>
      <th style="text-align:center;">BLEU-4</th>
      <th style="text-align:center;">ROUGE-L</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>semantic</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">BERTScore-P</th>
      <th style="text-align:center;">BERTScore-R</th>
      <th style="text-align:center;">BERTScore-F1</th>
      <th style="text-align:center;">BartScore</th>
      <th style="text-align:center;">BLEURT</th>
      <th style="text-align:center;">GPTScore-RefHypo</th>
      <th style="text-align:center;">GPTScore-HypoRef</th>
      <th style="text-align:center;">GPTScore-AvgF</th>
      <th style="text-align:center;">GPTScore-HarmF</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>llm</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Relevance</th>
      <th style="text-align:center;">Coherence</th>
      <th style="text-align:center;">Faithfulness</th>
      <th style="text-align:center;">Plausibility</th>
      <th style="text-align:center;">Helpfulness</th>
      <th style="text-align:center;">Overall</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>other</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">Distinct-1</th>
      <th style="text-align:center;">Distinct-2</th>
      <th style="text-align:center;">USR</th>
      <th style="text-align:center;">FMR</th>
      <th style="text-align:center;">FCR</th>
      <th style="text-align:center;">DIV</th>
      <th style="text-align:center;">FP</th>
      <th style="text-align:center;">FR</th>
      <th style="text-align:center;">FHR</th>
      <th style="text-align:center;">D-FHR</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h5>mismatch</h5>
<table>
  <thead>
    <tr>
      <th style="text-align:center;">Datasets</th>
      <th style="text-align:center;">Setting</th>
      <th style="text-align:center;">count_mismatch</th>
      <th style="text-align:center;">count_match</th>
      <th style="text-align:center;">mismatch_rate</th>
      <th style="text-align:center;">match_rate</th>
      <th style="text-align:center;">avg_explain_chars</th>
      <th style="text-align:center;">avg_explain_words</th>
    </tr>
  </thead>
  <tbody>
    <tr><td rowspan="2" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="2" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>no-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>with-rerank</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>
<h2>7. Follow-Up Expansion Rules</h2>
<p>After the metric protocol has become stable on <code>Industrial_and_Scientific</code>, it can then be extended to other datasets. During extension, do not change the table headers, ablation groups, or metric definitions. Only replace:</p>
<ul>
  <li><code>DATASET</code></li>
  <li>scale label</li>
  <li>result directories</li>
  <li>necessary dataset-specific notes</li>
</ul>
<p>If the work has already entered the multi-dataset stage, then fill results directly into the same table under the corresponding scale subsection, rather than creating separate top-level headings for each dataset.</p>
