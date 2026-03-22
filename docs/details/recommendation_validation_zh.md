# 推荐实验验证

本文件不是解释消融，而是一组独立的推荐实验验证模板。目标是验证不同推荐产出方式在推荐指标上的差异，重点比较三种策略：

- `Vanilla`
- `Candidate-Cut`
- `EviXRec`

同时区分两类推荐算法：

- `MF`
- `SASRec`

整体表格风格按“按规模分小节、数据集合并在同一张表、指标在左、方法在上”的方式组织，便于直接横向比较。

## 规模定义

下面这张表用于记录不同数据集下 `Small / Medium / Large / Extra-Large` 与真实 `USER_TOP_PCT` 的对应关系。由于不同数据集的划分阈值可能不同，所以不再把具体数值直接写进小节标题里。

| 数据集 | Small | Medium | Large | Extra-Large |
|---|---|---|---|---|
| `Industrial_and_Scientific` | `0.5` |  |  |  |
| `Video_Games` |  |  |  |  |
| `Office_Products` |  |  |  |  |
| `Movies_and_TV` |  |  |  |  |
| `TripAdvisor` |  |  |  |  |
| `Yelp` |  |  |  |  |

## 1. 实验目标

这组实验主要回答三个问题：

1. `Vanilla` 与 `Candidate-Cut` 是否一致
2. `EviXRec` 是否真的改善推荐结果
3. 这种改善在 `MF` 和 `SASRec` 上是否都成立

## 2. 推荐指标

当前推荐验证建议统一报告以下指标：

- `HR@1`
- `HR@5`
- `HR@10`
- `NDCG@5`
- `NDCG@10`
- `MRR@10`

如果后续还需要，也可以继续补：

- `NDCG@1`
- `MRR@1`
- `MRR@5`

## 3. 对比设置

### 3.1 三种推荐方式

- `Vanilla`
- `Candidate-Cut`
- `EviXRec`

### 3.2 两种推荐算法

- `MF`
- `SASRec`

### 3.3 规模

统一按下面四个规模分小节记录：

- `Small`
- `Medium`
- `Large`
- `Extra-Large`

## 4. 推荐实验总表模板

#### 规模 = Small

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
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### 规模 = Medium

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
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### 规模 = Large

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
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

#### 规模 = Extra-Large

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
    <tr><td rowspan="6" style="text-align:center;">Industrial_and_Scientific</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Video_Games</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Office_Products</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Movies_and_TV</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">TripAdvisor</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td rowspan="6" style="text-align:center;">Yelp</td><td style="text-align:left;"><code>HR@1</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>HR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@5</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>NDCG@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
    <tr><td style="text-align:left;"><code>MRR@10</code></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td><td style="text-align:center;"></td></tr>
  </tbody>
</table>

## 5. 推荐写法建议

建议在结果分析中按下面顺序写：

1. 先比较 `Vanilla` 和 `Candidate-Cut`
2. 再比较 `Candidate-Cut` 和 `EviXRec`
3. 最后分别讨论 `MF` 与 `SASRec` 上的趋势是否一致

如果 `EviXRec` 的提升主要体现在 `NDCG` / `MRR` 而不是 `HR`，这是合理现象，因为重排更容易改善排序位置，而不一定改变命中集合本身。

## 6. 注意事项

- 若候选集合过小，例如只在最终 `top10` 内部重排，那么 `HR@10` 可能几乎不变
- 更合理的对比方式是先取更大的候选集合，例如 `top50`，再得到最终 `top10`
- 规模标签放在小标题中，不再单独按数据集拆分标题
- `MF` 与 `SASRec` 应分别报告，但可以放在同一张小表中横向比较
