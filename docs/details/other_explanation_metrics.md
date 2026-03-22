# 解释质量中的 Other 指标说明

本文档整理当前项目中归类为 `other` 的解释质量指标，包括：

- `Distinct-1` 
- `Distinct-2`
- `USR`
- `FMR`
- `FCR`
- `DIV`越低越好
- `FP`
- `FR`
- `FHR`越低越好
- `D-FHR`越低越好

这些指标已接入项目评估代码：

- [eval.py](/home/jingxin-wang/paper/explain_agent/code/module6/explain/eval.py)
- [batch_eval_metric_group.py](/home/jingxin-wang/paper/explain_agent/code/module6/explain/batch_eval_metric_group.py)
- [compare_model_quality.py](/home/jingxin-wang/paper/explain_agent/code/module6/explain/compare_model_quality.py)

## 1. Distinct-1 / Distinct-2（多样性）

### 含义

衡量生成文本在词和短语层面的多样性。

- `Distinct-1`: unigram 多样性
- `Distinct-2`: bigram 多样性

### 公式

对于一组生成解释集合 `Y`：

```text
Distinct-1 = 不同 unigram 数量 / 全部 unigram 数量
Distinct-2 = 不同 bigram 数量 / 全部 bigram 数量
```

更一般地：

```text
Distinct-n = |unique n-grams in Y| / |all n-grams in Y|
```

### 来源论文

- Jiwei Li, Michel Galley, Chris Brockett, Jianfeng Gao, Bill Dolan.
  [A Diversity-Promoting Objective Function for Neural Conversation Models](https://aclanthology.org/N16-1014/), NAACL 2016.

## 2. USR（是否生成有效解释）

### 含义

`USR` 表示 `Unique Sentence Ratio`，用于衡量生成解释中不同句子的比例，反映解释是否同质化。

### 公式

设生成解释集合为 `Y = {y_1, ..., y_N}`，其中不同文本个数为 `|unique(Y)|`，则：

```text
USR = |unique(Y)| / N
```

### 来源论文

- Lei Li, Yongfeng Zhang, Li Chen.
  [Generate Neural Template Explanations for Recommendation](https://yongfeng.me/attach/li-cikm2020.pdf), CIKM 2020.

## 3. FMR（解释是否命中参考文本，需要特征词）

### 含义

`FMR` 表示 `Feature Matching Ratio`，衡量生成解释是否命中了目标特征。

### 标准公式

若第 `i` 条样本的目标特征为 `f_i`，预测解释中抽取出的特征集合为 `\hat{F_i}`，则：

```text
FMR = (1 / N) * Σ 1[f_i ∈ \hat{F_i}]
```

### 来源论文

- Lei Li, Yongfeng Zhang, Li Chen.
  [Generate Neural Template Explanations for Recommendation](https://yongfeng.me/attach/li-cikm2020.pdf), CIKM 2020.

## 4. FCR（解释命中参考文本的比例，需要特征词）

### 含义

`FCR` 表示 `Feature Coverage Ratio`，衡量所有生成解释整体覆盖了多少种候选特征。

### 公式

设所有预测解释提取出的特征并集为 `U = ⋃ \hat{F_i}`，全局特征集合为 `F`，则：

```text
FCR = |U| / |F|
```

### 来源论文

- Lei Li, Yongfeng Zhang, Li Chen.
  [Generate Neural Template Explanations for Recommendation](https://yongfeng.me/attach/li-cikm2020.pdf), CIKM 2020.

## 5. DIV（用解释的重复读衡量多样性，越小越好）

### 含义

`DIV` 表示特征多样性，衡量不同样本之间生成解释在特征层面是否过于重复。

### 常见公式

设第 `i` 个样本预测特征集合为 `\hat{F_i}`，则：

```text
DIV = (1 / C(N,2)) * Σ_{i<j} |\hat{F_i} ∩ \hat{F_j}|
```

这个定义本质上度量的是“平均特征重叠程度”。  
数值越小，通常说明跨样本的特征重复越少，多样性越高。

### 来源论文

- Lei Li, Yongfeng Zhang, Li Chen.
  [Generate Neural Template Explanations for Recommendation](https://yongfeng.me/attach/li-cikm2020.pdf), CIKM 2020.

## 6. FP（命中率，类似于HR，但是是比例）

### 含义

`FP` 表示 `Feature Precision`，衡量模型生成出的特征中，有多少是真正相关的。

### 公式

设第 `i` 个样本预测特征集合为 `\hat{F_i}`，真实特征集合为 `F_i`，则单样本精确率为：

```text
FP_i = |\hat{F_i} ∩ F_i| / |\hat{F_i}|
```

总体指标通常取平均：

```text
FP = (1 / N) * Σ FP_i
```

### 来源论文

- Alejandro Ariza-Casabona, Ludovico Boratto, Maria Salamó.
  [A Comparative Analysis of Text-Based Explainable Recommender Systems](https://hdl.handle.net/11584/431011), RecSys 2024.

## 7. FR（覆盖比例）

### 含义

`FR` 表示 `Feature Recall`，衡量真实相关特征中有多少被生成解释覆盖到。

### 公式

单样本召回率：

```text
FR_i = |\hat{F_i} ∩ F_i| / |F_i|
```

总体指标：

```text
FR = (1 / N) * Σ FR_i
```

### 来源论文

- Alejandro Ariza-Casabona, Ludovico Boratto, Maria Salamó.
  [A Comparative Analysis of Text-Based Explainable Recommender Systems](https://hdl.handle.net/11584/431011), RecSys 2024.

## 8. FHR

### 含义

`FHR` 表示 `Feature Hallucination Rate`，衡量生成解释中有多少特征并不被目标物品或证据支持。

### 常见句子级公式

设第 `i` 个样本预测特征集合为 `\hat{F_i}`，真实特征集合为 `F_i`，则幻觉特征集合为：

```text
H_i = \hat{F_i} - F_i
```

句子级特征幻觉率通常写作：

```text
FHR = (1 / N) * Σ (|H_i| / |\hat{F_i}|)
```

### 来源论文

- Alejandro Ariza-Casabona, Ludovico Boratto, Maria Salamó.
  [A Comparative Analysis of Text-Based Explainable Recommender Systems](https://hdl.handle.net/11584/431011), RecSys 2024.

## 9. D-FHR

### 含义

`D-FHR` 表示文档级的特征幻觉率，关注“有多少条解释至少出现了一次幻觉特征”。

### 公式

若第 `i` 条解释只要存在一个幻觉特征就记为 1，否则记为 0，则：

```text
D-FHR = (1 / N) * Σ 1[|H_i| > 0]
```

### 来源论文

- Alejandro Ariza-Casabona, Ludovico Boratto, Maria Salamó.
  [A Comparative Analysis of Text-Based Explainable Recommender Systems](https://hdl.handle.net/11584/431011), RecSys 2024.

## 10. 当前项目中的实现口径

当前项目的 `other` 指标实现位于 [eval.py](/home/jingxin-wang/paper/explain_agent/code/module6/explain/eval.py#L1392)。

### 10.1 Distinct-1 / Distinct-2

严格按标准定义实现：

```text
Distinct-n = 生成解释集合中的不同 n-gram 数 / 全部 n-gram 数
```

### 10.2 USR

实现为对整条生成解释字符串去重后计算：

```text
USR = 唯一解释条数 / 解释总条数
```

### 10.3 FMR / FCR / DIV / FP / FR / FHR / D-FHR

当前项目没有单独的人工标注特征字段，因此采用“基于 item feature 证据文本自动抽取特征词”的近似实现：

1. 从 `item_feature_map` 中抽取 token 级特征词，形成样本级真实特征集合 `F_i`
2. 从生成解释中抽取 token 级特征词，形成预测特征集合 `\hat{F_i}`
3. 只保留出现在全局 item-feature 词表中的 token，减少无关词干扰

因此当前项目中的这些指标含义是：

- `FMR`: 某条解释是否至少命中一个目标 item-feature 词
- `FCR`: 所有解释覆盖到的 item-feature 词，占全局 item-feature 词表的比例
- `DIV`: 不同解释之间预测特征集合的平均交集大小
- `FP`: 预测特征中有多少比例属于目标 item-feature 集合
- `FR`: 目标 item-feature 集合中有多少被解释命中
- `FHR`: 单条解释中幻觉特征比例的平均值
- `D-FHR`: 至少含 1 个幻觉特征的解释占比

### 10.4 与原论文定义的差异

需要注意：

- 原始论文中的 `FMR / FCR / DIV / FP / FR / FHR / D-FHR` 通常依赖显式特征标注或可控特征抽取模块
- 本项目当前实现使用的是 `item feature` 证据文本自动抽取的特征词，因此属于工程近似版本
- 这个实现适合做模型间横向比较，但如果写论文，需要明确说明“feature 是从 item-feature 证据文本中自动抽取得到的”

## 11. 建议在论文中的写法

可直接写成：

```text
除词面相似度与 LLM 评分外，本文还引入一组 explanation-specific 指标评估解释质量，包括多样性指标 Distinct-1/2 与 USR，特征对齐指标 FMR、FCR、FP、FR，及幻觉相关指标 FHR、D-FHR。其中特征集合由推荐物品的 item-feature 证据文本自动抽取得到，用于度量生成解释与目标证据的一致性、覆盖性、多样性及幻觉程度。
```

## 12. 相关文献

1. Li J, Galley M, Brockett C, et al. [A Diversity-Promoting Objective Function for Neural Conversation Models](https://aclanthology.org/N16-1014/). NAACL 2016.
2. Li L, Zhang Y, Chen L. [Generate Neural Template Explanations for Recommendation](https://yongfeng.me/attach/li-cikm2020.pdf). CIKM 2020.
3. Li L, Zhang Y, Chen L. Personalized Prompt Learning for Explainable Recommendation. TOIS 2023.
4. Ariza-Casabona A, Boratto L, Salamó M. [A Comparative Analysis of Text-Based Explainable Recommender Systems](https://hdl.handle.net/11584/431011). RecSys 2024.

## 13. 论文中的消融实验设计

当前阶段建议先固定一个主数据集，把全部指标与全部消融做透，再扩展到更多数据集。现阶段默认以 `TripAdvisor` 作为主数据集模板，后续其他数据集沿用同一套设置。

### 13.1 消融维度

1. 是否微调

```bash
DATASET=TripAdvisor USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-finetune/no-finetune,w-o-finetune/pseudo-finetune" \
bash shell/module6-evaluate.sh
```

2. 不同上下文

```bash
DATASET=TripAdvisor USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-context/history-only,w-o-context/user-interest,w-o-context/item-feature,w-o-context/joint" \
bash shell/module6-evaluate.sh
```

3. 是否使用兴趣选择

```bash
DATASET=TripAdvisor USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-selector/no-selector,w-o-selector/embedding_llm_selector" \
bash shell/module6-evaluate.sh
```

4. 是否使用路由

```bash
DATASET=TripAdvisor USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-routing/no-routing,w-o-routing/with-routing" \
bash shell/module6-evaluate.sh
```

5. 是否使用重排

```bash
DATASET=TripAdvisor USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-rerank/no-rerank,w-o-rerank/with-rerank" \
bash shell/module6-evaluate.sh
```

### 13.2 论文中的实验目的

这 5 组消融分别回答以下问题：

- 微调是否显著提升解释质量
- 不同证据上下文对解释生成的贡献是否一致
- 兴趣选择模块是否能提升用户兴趣与目标物品之间的匹配性
- 路由机制是否能让样本进入更合适的 prompt / model 分支
- 重排机制是否能提升最终解释的相关性与稳定性

从论文呈现上看，这 5 组实验应当被组织为 5 个独立的 ablation block，而不是混成一个大杂表。其中，`context` 组是四路比较，其余 4 组是成对比较。

### 13.3 数据集范围

建议采用“两步走”：

1. 先完成单数据集主实验  
   当前优先固定 `TripAdvisor`，把 5 组消融和 5 类指标全部跑通、汇总并分析清楚。

2. 再扩展到更多数据集  
   当主数据集上的实验口径稳定后，再复制同一模板到：
   `Yelp`、`Movies_and_TV`、`Video_Games`、`Office_Products`、`Industrial_and_Scientific`。

带 `copy` 的目录不建议纳入最终论文主表，只用于开发或中间检查，避免结果来源不一致。

### 13.4 数据规模控制原则

为了保证不同消融设置之间可比，论文中需要明确说明以下控制变量保持一致：

- `USER_TOP_PCT`
- `RECOMMENDED_ITEM_TOPK`
- `TARGET_KINDS`
- `METRIC_GROUPS`
- `MAX_HISTORY_ITEMS`
- `NUM_GENERATIONS`
- 评测时使用的 `MAX_SAMPLES`

当前更推荐采用“单数据集先打透，再扩规模”的两阶段评测：

1. `pilot` 阶段  
   先只在主数据集上跑一个较小规模版本，例如固定 `MAX_SAMPLES=200`，用于快速筛查趋势、检查脚本和统一表头。

2. `final` 阶段  
   在主数据集上把结果跑稳后，再统一扩大样本规模；等主结论稳定后，再迁移到其他数据集。

如果不同数据集最终采用了不同的 `MAX_SAMPLES`，则必须在论文中明确写出原因，例如“由于评测成本限制，对大规模数据集采用固定样本数采样评测”。

### 13.5 建议的论文表格组织方式

建议不要把 5 组消融全部塞进一张表。当前单数据集阶段更适合的方式是：

1. 主表先放单数据集完整结果  
   当前主数据集建议先保留完整代表性指标：`lexical`、`semantic`、`llm`、`other`、`mismatch` 各选几项核心指标，先把口径跑顺。

2. 每组消融单独成表  
   例如：
   - Table X: Ablation on finetuning
   - Table Y: Ablation on context types
   - Table Z: Ablation on interest selection
   - Table A: Ablation on routing
   - Table B: Ablation on reranking

3. 细粒度完整指标放附录  
   等扩展到多数据集后，再把 `lexical / semantic / llm / other / mismatch` 的全量结果放到 appendix 或补充材料。

### 13.6 建议在正文中强调的指标

如果论文正文篇幅有限，建议优先展示下列几类指标：

- `semantic`：反映语义接近程度
- `llm`：反映整体主观质量
- `FMR / FP / FR`：反映解释与目标证据的一致性
- `FHR / D-FHR`：反映幻觉问题
- `Distinct-1 / Distinct-2 / USR`：反映多样性

其中：

- `semantic` 和 `llm` 更适合作为主结果
- `FHR / D-FHR` 适合突出“是否幻觉”
- `Distinct` 与 `USR` 适合说明模型没有生成高度模板化的解释

### 13.7 论文中的结果分析口径

建议在写结果分析时统一采用下面的叙述顺序：

1. 先说总体趋势  
   例如某模块是否在大多数数据集上稳定提升。

2. 再说提升体现在哪类指标  
   例如提升主要体现在语义质量、特征对齐还是幻觉控制。

3. 最后解释为什么  
   例如 routing 帮助模型根据证据充分性选择不同 prompt，interest selection 降低了无关兴趣点对生成的干扰，rerank 则提高了候选解释与目标物品的一致性。

### 13.8 可直接写进论文的方法描述

可在实验设置部分写成：

```text
We first conduct a focused ablation study on TripAdvisor to fully examine the metric behavior of the proposed explanation framework. The ablations cover five component groups, including finetuning, context type, interest selection, routing, and reranking. All settings are evaluated under the same dataset split, user filtering ratio, recommendation cutoff, generation configuration, and evaluation protocol. After verifying the metric trends on this primary dataset, we extend the same protocol to additional datasets.
```

也可在中文版本中写成：

```text
为分析各模块对解释生成质量的贡献，本文先在 TripAdvisor 数据集上开展聚焦式消融实验，分别考察微调、上下文类型、兴趣选择、路由机制和重排机制的作用。为保证可比性，所有消融实验在相同的数据划分、用户筛选比例、推荐截断阈值、生成配置与评测协议下进行。在该主数据集上确认指标趋势后，再将同一评测协议扩展到其他数据集。
```

### 13.9 建议在论文中单独说明的注意事项

- `context` 消融是四路比较，不应和其余二元消融混为同一分析粒度
- `routing` 的作用前提是不同样本在用户兴趣和物品特征证据覆盖上存在差异，因此分析时最好结合各分支样本占比一起解释
- `other` 指标中的特征相关指标依赖 `item-feature` 证据自动抽取的特征词，属于工程近似版本，论文中应明确说明
- 如果某些数据集在路由后几乎只落入 `joint` 或 `item-feature` 分支，那么 routing 的增益可能会较小，这应在分析中如实报告
