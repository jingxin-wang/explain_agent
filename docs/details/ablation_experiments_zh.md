# 消融实验设计
本文件改为“先固定一个主数据集，把全部指标和全部消融跑清楚，再扩展到多数据集统一汇总”的工作方式。当前建议先以 `Industrial_and_Scientific` 作为主实验数据集，把 `lexical`、`semantic`、`llm`、`other`、`mismatch` 五类指标全部打通；后续如果结论稳定，再按同一模板扩展到 `Video_Games`、`Office_Products`、`Movies_and_TV`、`Yelp`、`Industrial_and_Scientific`。
整体表格风格按“按规模小节展示、数据集合并在同一张表、设置在左、指标在右”的方式组织，便于直接横向比较不同数据集上的消融趋势。

## 规模定义

下面这张表用于记录不同数据集下 `Small / Medium / Large / Extra-Large` 与真实 `USER_TOP_PCT` 的对应关系。由于不同数据集的划分方式可能不同，所以把映射表单独放在文档前面统一维护。

| 数据集 | Small | Medium | Large | Extra-Large |
|---|---|---|---|---|
| `Industrial_and_Scientific` | `0.5` |  |  |  |
| `Video_Games` |  |  |  |  |
| `Office_Products` |  |  |  |  |
| `Movies_and_TV` |  |  |  |  |
| `Yelp` |  |  |  |  |

## 1. 当前阶段目标
当前阶段只解决一件事：先在一个主数据集上把实验口径固定下来，再把同一模板扩展到多数据集。
建议的完成标准：
- 5 组消融全部跑通：微调、上下文、兴趣选择、路由、重排
- 5 类指标全部有结果：`lexical`、`semantic`、`llm`、`other`、`mismatch`
- 每个指标都明确“越大越好”还是“越小越好”
- 每张汇总表的列名、模型名、目录名保持一致
- 至少先完成一个稳定规模，例如 `Small`
## 2. 数据规模规划
这里的“数据量”优先指文档里的规模标签。当前阶段不追求多规模并行，先固定一个规模把流程跑顺。具体命令里仍可保留真实 `USER_TOP_PCT` 数值。
| 阶段 | 规模 | 目的 |
|---|---|---|
| 主实验阶段 | `Small` | 先把一个数据集上的全部指标与全部消融跑完整 |
| 扩展阶段 | `Medium` / `Large` / `Extra-Large` | 在主结论稳定后再验证规模扩展是否保持趋势 |
## 3. 指标口径
### 3.1 当前采用全量指标
本文件中的模板统一按结果 `csv` 的全量字段填写，不再只保留代表性指标。
- `lexical`: `BLEU-1`, `BLEU-2`, `BLEU-3`, `BLEU-4`, `ROUGE-L`
- `semantic`: `BERTScore-P`, `BERTScore-R`, `BERTScore-F1`, `BartScore`, `BLEURT`, `GPTScore-RefHypo`, `GPTScore-HypoRef`, `GPTScore-AvgF`, `GPTScore-HarmF`
- `llm`: `Relevance`, `Coherence`, `Faithfulness`, `Plausibility`, `Helpfulness`, `Overall`
- `other`: `Distinct-1`, `Distinct-2`, `USR`, `FMR`, `FCR`, `DIV`, `FP`, `FR`, `FHR`, `D-FHR`
- `mismatch`: `count_mismatch`, `count_match`, `mismatch_rate`, `match_rate`, `avg_explain_chars`, `avg_explain_words`
其中 `count_total` 不再单独作为一列展示，而是合并到规模小标题中，记为例如 `规模 = Small（xxx）`。当前先保留为空，待实验跑完后再回填括号内的样本数。
### 3.2 指标方向速查
| 指标 | 方向 |
|---|---|
| `count_mismatch`, `count_match`, `avg_explain_chars`, `avg_explain_words` | 统计量，本身无统一优劣 |
| `BLEU-1`, `BLEU-2`, `BLEU-3`, `BLEU-4`, `ROUGE-L` | 越大越好 |
| `BERTScore-P`, `BERTScore-R`, `BERTScore-F1`, `BLEURT`, `GPTScore-RefHypo`, `GPTScore-HypoRef`, `GPTScore-AvgF`, `GPTScore-HarmF` | 越大越好 |
| `BartScore` | 通常越大越好 |
| `Relevance`, `Coherence`, `Faithfulness`, `Plausibility`, `Helpfulness`, `Overall` | 越大越好 |
| `Distinct-1`, `Distinct-2`, `USR`, `FMR`, `FCR`, `FP`, `FR`, `match_rate` | 越大越好 |
| `DIV`, `FHR`, `D-FHR`, `mismatch_rate` | 越小越好 |
## 4. 实验执行顺序
建议先按下面的顺序推进，而不是一开始就铺开多个数据集：
1. 先固定 `DATASET=Industrial_and_Scientific` 与 `USER_TOP_PCT=0.01`
2. 先跑 5 组消融的全部结果
3. 再补齐每组结果对应的 5 类指标
4. 最后整理成统一汇总表和论文表述
这样做的好处是：
- 出问题时更容易定位到底是模型、评测还是汇总脚本的问题
- 各类指标之间的相关性可以先在一个数据集上看清楚
- 后续扩展数据集时，只需要按同一套总表模板回填结果，不需要重新设计表结构
## 5. 消融设置
下面所有命令默认都先在 `Industrial_and_Scientific` 上执行。
### 5.1 是否微调

```bash
DATASET=Industrial_and_Scientific REC_MODEL=sasrec USER_TOP_PCT=0.5 \
MODELS_CSV="finetune-ablation/no-finetune,finetune-ablation/with-finetune" \
bash shell/module6-evaluate.sh

DATASET=Industrial_and_Scientific REC_MODEL=mf USER_TOP_PCT=0.5 \
MODELS_CSV="finetune-ablation/no-finetune,finetune-ablation/with-finetune" \
bash shell/module6-evaluate.sh

bash shell/module6-compare-cross-rec.sh
```
### 5.2 不同上下文

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-context/history-only,w-o-context/user-interest,w-o-context/item-feature,w-o-context/joint" \
bash shell/module6-evaluate.sh
```
### 5.3 是否使用兴趣选择

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-selector/no-selector,w-o-selector/embedding_llm_selector" \
bash shell/module6-evaluate.sh
```
### 5.4 是否使用路由

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-routing/no-routing,w-o-routing/with-routing" \
bash shell/module6-evaluate.sh
```
### 5.5 是否使用重排

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-rerank/no-rerank,w-o-rerank/with-rerank" \
bash shell/module6-evaluate.sh
```
## 6. 多数据集消融总表模板
第 6 节统一改为按规模分小节展示。在每个规模下，5 组消融分别列出，且每张表把全部数据集合并在一起，便于直接观察不同数据集上的消融一致性。
<h3>规模 = Small</h3>
<h4>6.1 是否微调</h4>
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
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>mf/no-finetune</code></td><td style="text-align:center;">0.2873</td><td style="text-align:center;">0.1974</td><td style="text-align:center;">0.1461</td><td style="text-align:center;">0.1129</td><td style="text-align:center;">0.2440</td></tr>
    <tr><td style="text-align:left;"><code>mf/with-finetune</code></td><td style="text-align:center;"><u>0.3933</u></td><td style="text-align:center;"><u>0.2849</u></td><td style="text-align:center;"><u>0.2201</u></td><td style="text-align:center;"><u>0.1758</u></td><td style="text-align:center;"><u>0.3178</u></td></tr>
    <tr><td style="text-align:left;"><code>sasrec/no-finetune</code></td><td style="text-align:center;">0.3047</td><td style="text-align:center;">0.2121</td><td style="text-align:center;">0.1592</td><td style="text-align:center;">0.1249</td><td style="text-align:center;">0.2599</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/with-finetune</code></td><td style="text-align:center;"><strong>0.4071</strong></td><td style="text-align:center;"><strong>0.2965</strong></td><td style="text-align:center;"><strong>0.2315</strong></td><td style="text-align:center;"><strong>0.1867</strong></td><td style="text-align:center;"><strong>0.3248</strong></td></tr>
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
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>mf/no-finetune</code></td><td style="text-align:center;">0.8655</td><td style="text-align:center;">0.8843</td><td style="text-align:center;">0.8745</td><td style="text-align:center;"><u>-2.6442</u></td><td style="text-align:center;">0.3939</td><td style="text-align:center;">-2.5275</td><td style="text-align:center;"><u>-2.3652</u></td><td style="text-align:center;">-2.4464</td><td style="text-align:center;">-1.2096</td></tr>
    <tr><td style="text-align:left;"><code>mf/with-finetune</code></td><td style="text-align:center;"><u>0.8981</u></td><td style="text-align:center;"><u>0.8953</u></td><td style="text-align:center;"><u>0.8965</u></td><td style="text-align:center;">-2.6473</td><td style="text-align:center;"><u>0.4219</u></td><td style="text-align:center;"><u>-2.3284</u></td><td style="text-align:center;">-2.3714</td><td style="text-align:center;"><u>-2.3499</u></td><td style="text-align:center;"><u>-1.1641</u></td></tr>
    <tr><td style="text-align:left;"><code>sasrec/no-finetune</code></td><td style="text-align:center;">0.8686</td><td style="text-align:center;">0.8870</td><td style="text-align:center;">0.8775</td><td style="text-align:center;"><strong>-2.6127</strong></td><td style="text-align:center;">0.4009</td><td style="text-align:center;">-2.4860</td><td style="text-align:center;"><strong>-2.3503</strong></td><td style="text-align:center;">-2.4182</td><td style="text-align:center;">-1.1958</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/with-finetune</code></td><td style="text-align:center;"><strong>0.9001</strong></td><td style="text-align:center;"><strong>0.8970</strong></td><td style="text-align:center;"><strong>0.8984</strong></td><td style="text-align:center;">-2.6435</td><td style="text-align:center;"><strong>0.4200</strong></td><td style="text-align:center;"><strong>-2.3619</strong></td><td style="text-align:center;">-2.4016</td><td style="text-align:center;"><strong>-2.3817</strong></td><td style="text-align:center;"><strong>-1.1802</strong></td></tr>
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
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>mf/no-finetune</code></td><td style="text-align:center;"><u>5.6403</u></td><td style="text-align:center;">6.9734</td><td style="text-align:center;">5.4942</td><td style="text-align:center;">6.0604</td><td style="text-align:center;"><u>5.3604</u></td><td style="text-align:center;"><u>5.5813</u></td></tr>
    <tr><td style="text-align:left;"><code>mf/with-finetune</code></td><td style="text-align:center;">5.5748</td><td style="text-align:center;"><u>7.3302</u></td><td style="text-align:center;"><u>5.6381</u></td><td style="text-align:center;"><u>6.1079</u></td><td style="text-align:center;">5.3540</td><td style="text-align:center;">5.5669</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/no-finetune</code></td><td style="text-align:center;">5.9236</td><td style="text-align:center;">7.1879</td><td style="text-align:center;">5.8971</td><td style="text-align:center;">6.3600</td><td style="text-align:center;">5.6421</td><td style="text-align:center;">5.8729</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/with-finetune</code></td><td style="text-align:center;"><strong>6.1207</strong></td><td style="text-align:center;"><strong>7.3907</strong></td><td style="text-align:center;"><strong>6.0121</strong></td><td style="text-align:center;"><strong>6.5171</strong></td><td style="text-align:center;"><strong>5.8514</strong></td><td style="text-align:center;"><strong>6.0307</strong></td></tr>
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
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>mf/no-finetune</code></td><td style="text-align:center;">0.0630</td><td style="text-align:center;">0.2891</td><td style="text-align:center;">1.0000</td><td style="text-align:center;">0.9924</td><td style="text-align:center;"><u>0.1768</u></td><td style="text-align:center;">8.0493</td><td style="text-align:center;">0.2870</td><td style="text-align:center;"><u>0.2825</u></td><td style="text-align:center;">0.7553</td><td style="text-align:center;">1.0000</td></tr>
    <tr><td style="text-align:left;"><code>mf/with-finetune</code></td><td style="text-align:center;"><u>0.0905</u></td><td style="text-align:center;"><u>0.3625</u></td><td style="text-align:center;">1.0000</td><td style="text-align:center;"><u>1.0000</u></td><td style="text-align:center;">0.1460</td><td style="text-align:center;"><u>4.9948</u></td><td style="text-align:center;"><u>0.3509</u></td><td style="text-align:center;">0.2550</td><td style="text-align:center;"><u>0.7008</u></td><td style="text-align:center;">1.0000</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/no-finetune</code></td><td style="text-align:center;">0.0716</td><td style="text-align:center;">0.3260</td><td style="text-align:center;">1.0000</td><td style="text-align:center;">0.9964</td><td style="text-align:center;"><strong>0.1969</strong></td><td style="text-align:center;">7.4885</td><td style="text-align:center;">0.2901</td><td style="text-align:center;"><strong>0.2809</strong></td><td style="text-align:center;">0.7109</td><td style="text-align:center;">1.0000</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/with-finetune</code></td><td style="text-align:center;"><strong>0.1122</strong></td><td style="text-align:center;"><strong>0.4311</strong></td><td style="text-align:center;">1.0000</td><td style="text-align:center;">0.9964</td><td style="text-align:center;">0.1749</td><td style="text-align:center;"><strong>4.1568</strong></td><td style="text-align:center;"><strong>0.3602</strong></td><td style="text-align:center;">0.2592</td><td style="text-align:center;"><strong>0.6411</strong></td><td style="text-align:center;">1.0000</td></tr>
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
    <tr><td rowspan="4" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>mf/no-finetune</code></td><td style="text-align:center;"><u>38.2</u></td><td style="text-align:center;"><u>239.8</u></td><td style="text-align:center;"><u>0.1374</u></td><td style="text-align:center;"><u>0.8626</u></td><td style="text-align:center;">1057.2906</td><td style="text-align:center;">165.1302</td></tr>
    <tr><td style="text-align:left;"><code>mf/with-finetune</code></td><td style="text-align:center;">44.0</td><td style="text-align:center;">234.0</td><td style="text-align:center;">0.1583</td><td style="text-align:center;">0.8417</td><td style="text-align:center;">592.9151</td><td style="text-align:center;">91.4194</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/no-finetune</code></td><td style="text-align:center;"><strong>28.8</strong></td><td style="text-align:center;"><strong>251.2</strong></td><td style="text-align:center;"><strong>0.1029</strong></td><td style="text-align:center;"><strong>0.8971</strong></td><td style="text-align:center;">1025.4893</td><td style="text-align:center;">161.4571</td></tr>
    <tr><td style="text-align:left;"><code>sasrec/with-finetune</code></td><td style="text-align:center;">29.8</td><td style="text-align:center;">250.2</td><td style="text-align:center;">0.1064</td><td style="text-align:center;">0.8936</td><td style="text-align:center;">568.3471</td><td style="text-align:center;">88.2543</td></tr>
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
<h4>6.2 不同上下文</h4>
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
<h4>6.3 是否使用兴趣选择</h4>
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
<h4>6.4 是否使用路由</h4>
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
<h4>6.5 是否使用重排</h4>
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
<h3>规模 = Medium</h3>
<h4>6.1 是否微调</h4>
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
<h4>6.2 不同上下文</h4>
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
<h4>6.3 是否使用兴趣选择</h4>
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
<h4>6.4 是否使用路由</h4>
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
<h4>6.5 是否使用重排</h4>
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
<h3>规模 = Large</h3>
<h4>6.1 是否微调</h4>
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
<h4>6.2 不同上下文</h4>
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
<h4>6.3 是否使用兴趣选择</h4>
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
<h4>6.4 是否使用路由</h4>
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
<h4>6.5 是否使用重排</h4>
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
<h3>规模 = Extra-Large</h3>
<h4>6.1 是否微调</h4>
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
<h4>6.2 不同上下文</h4>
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
<h4>6.3 是否使用兴趣选择</h4>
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
<h4>6.4 是否使用路由</h4>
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
<h4>6.5 是否使用重排</h4>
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
<h2>7. 后续扩展方式</h2>
<p>当 <code>Industrial_and_Scientific</code> 上的指标口径稳定后，再扩展到其他数据集。扩展时不要改表头、不要改消融分组、不要改指标口径，只替换：</p>
<ul>
  <li><code>DATASET</code></li>
  <li>规模标签</li>
  <li>结果目录</li>
  <li>必要的数据集特定说明</li>
</ul>
<p>如果已经进入多数据集阶段，就直接在对应的规模小节下回填同一张表，不再为每个数据集单独开标题。</p>
