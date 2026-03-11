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
