方案
1. LLM
2. embedding+llm（粗排+精排）
# 用户兴趣选择机制

## 背景与动机

当前解释生成流程会将用户的全部兴趣点直接拼接到 prompt 中。这种做法有两个明显问题：

1. 兴趣点数量多时，prompt 冗长，噪声较大。
2. LLM 会在全部兴趣点中“自主挑选理由”，容易产生强行解释（forced justification）风险。

即使 prompt 中加入“不要过度解释”“仅使用证据”等约束，模型仍然可能从大量候选兴趣中拼接出表面合理、但并不忠实的解释。

因此，我们希望将“用户兴趣使用”从开放式生成改为：

1. 先从用户兴趣集合中选择与当前推荐物品最相关的少量兴趣点
2. 再基于被选中的兴趣点生成解释

这可以将解释过程从 “all-interests prompting” 转换为 “evidence selection + constrained generation”，并作为论文中的核心创新点之一。

## 问题定义

给定：

- 用户兴趣点集合 `I_u = {i_1, i_2, ..., i_n}`
- 目标推荐物品 `v`
- 物品标题与物品特征 `f_v`
- 用户历史 `H_u`

目标是先学习或构建一个选择器：

`Selector(I_u, f_v, H_u) -> S_{u,v}`

其中 `S_{u,v}` 是从 `I_u` 中选出的 top-k 兴趣点子集。

再由解释器生成：

`Explainer(S_{u,v}, f_v, H_u) -> e_{u,v}`

其中 `e_{u,v}` 为最终解释文本。

## 方法框架

### 总体框架

推荐采用“两阶段解释”框架：

1. 用户兴趣选择阶段
   从全量兴趣点中选择少量与目标物品最相关的兴趣点。
2. 约束解释生成阶段
   仅将选中的兴趣点输入解释模型，限制模型可使用的用户侧证据范围。

### 第一版实验：检索式兴趣选择

为了快速开始实验，优先采用工程可落地、易于做消融的第一版：

- 选择器类型：`idf_overlap`
- 输入：
  - 用户兴趣点
  - 推荐物品标题
  - 推荐物品特征（来自 module3，可选但推荐使用）
  - 用户历史标题（作为弱辅助）
- 输出：
  - top-k 兴趣点

### 选择器打分

第一版实现采用启发式检索打分：

- token overlap
- idf 加权 overlap
- bigram overlap
- 覆盖率分数
- 轻量长度奖励
- 精确短语匹配奖励

其目标不是直接追求最终最优，而是先构建一个可靠、可解释、可做消融的 evidence selection baseline。

## 与当前代码的结合方式

### 已接入位置

目前第一版实验已接入：

- `code/module6/explain/main_user-interest.py`

新增可选参数：

- `--interest_selector`
- `--selected_interest_topk`
- `--selected_interest_min_score`
- `--item_feature_file`
- `--item_feature_files`
- `--max_item_feature_chars`

### 当前实验逻辑

当 `--interest_selector idf_overlap` 时：

1. 读取用户兴趣文件
2. 自动读取 module3 物品特征文件（若未显式指定）
3. 对每个 `(user, recommended_item)` 对进行兴趣点打分
4. 选择 top-k 兴趣点
5. prompt 中仅保留被选中的兴趣点，而不再使用全部兴趣点

同时在 prompt dump 中保留：

- `user_interest`
  当前用于生成的兴趣点（可能已选择）
- `user_interest_full`
  原始全量兴趣点
- `item_feature_for_selection`
  供选择器使用的物品侧特征

这便于后续做定性分析和误差分析。

## 实验设计建议

### 主要对比组

建议至少做以下几组：

1. `All-Interests`
   不做兴趣选择，直接输入全部兴趣点。
2. `Selected-Top3`
   使用选择器保留 top-3 兴趣点。
3. `Selected-Top5`
   使用选择器保留 top-5 兴趣点。
4. `Random-TopK`
   从用户兴趣中随机选 top-k，作为弱基线。

### 推荐的第一轮实验设置

优先在现有 `main_user-interest.py` 上进行：

- 数据集：Amazon / Yelp / TripAdvisor 等推荐解释数据集
- 推荐集合：现有 top-k 推荐文件
- 解释模式：`user-interest`
- 选择器：
  - `none`
  - `idf_overlap`
- top-k：
  - 3
  - 5

### 推荐指标

可从以下几类指标展开：

1. 文本质量
   - BLEU / ROUGE / BERTScore / BARTScore
2. 忠实性
   - 被解释文本与选中兴趣点之间的重合率
   - 删除选中兴趣点后的反事实变化
   - 解释中可被证据支持的比例
3. 选择质量
   - 选中兴趣点与物品特征的相似度均值
   - top-k 中的去重率、多样性

### 重点分析问题

1. 选择机制是否能降低强行解释
2. 选择后 prompt 是否更短、更集中
3. 选择后解释是否更贴近推荐物品
4. 不同 `top-k` 下的效果差异

## 后续可扩展方向

当前 `idf_overlap` 是第一版基线，后续可以扩展为：

1. `retrieve + rerank`
   - bi-encoder 召回
   - cross-encoder 重排
2. 可学习选择器
   - sparse selection
   - Gumbel-Top-k
   - pointer / gating mechanism
3. 图建模
   - 兴趣点、历史物品、目标物品构图
   - 使用 GAT 或 heterogeneous GNN 进行证据选择

## 建议的论文贡献写法

可以将该部分贡献表述为：

1. 提出一个面向推荐解释的用户兴趣选择机制，在生成前先筛选与目标物品最相关的兴趣证据。
2. 将原有“全量兴趣开放式生成”改为“证据选择 + 证据约束解释生成”的两阶段框架。
3. 通过兴趣选择减少 prompt 噪声，缓解解释中的强行归因与不忠实风险。

## 相关参考

以下工作可作为方法设计与论文写作参考：

1. NILE: Natural Language Inference with Faithful Natural Language Explanations, ACL 2020
   URL: https://aclanthology.org/2020.acl-main.771/
2. Why do you think that? Exploring Faithful Sentence-Level Rationales Without Supervision, Findings EMNLP 2020
   URL: https://aclanthology.org/2020.findings-emnlp.97/
3. DocInfer: Document-level Natural Language Inference using Optimal Evidence Selection, EMNLP 2022
   URL: https://aclanthology.org/2022.emnlp-main.51/
4. Are self-explanations from Large Language Models faithful?, Findings ACL 2024
   URL: https://aclanthology.org/2024.findings-acl.19/

以上文献共同支持一个关键判断：

“直接相信模型自发生成的解释并不可靠，显式证据选择与忠实性约束是必要的。”

## 当前实验命令

第一版实验可直接在 `module6/explain` 中运行：

```bash
cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

python main_user-interest.py \
  --dataset YOUR_DATASET \
  --user_top_pct YOUR_USER_TOP_PCT \
  --recommended_item_topk YOUR_TOPK \
  --text_infer_backend vllm \
  --vllm_model_path YOUR_MODEL_PATH \
  --output_dir outputs/YOUR_DATASET/selector_top5 \
  --interest_selector idf_overlap \
  --selected_interest_topk 5
```

对照组：

```bash
cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

python main_user-interest.py \
  --dataset YOUR_DATASET \
  --user_top_pct YOUR_USER_TOP_PCT \
  --recommended_item_topk YOUR_TOPK \
  --text_infer_backend vllm \
  --vllm_model_path YOUR_MODEL_PATH \
  --output_dir outputs/YOUR_DATASET/all_interests \
  --interest_selector none
```

## 下一步

建议按以下顺序推进：

1. 先完成 `none` vs `idf_overlap` 的第一轮实验
2. 观察 prompt dump 中 `user_interest_full` 与 `user_interest` 的差异
3. 分析是否减少强行解释
4. 再考虑加入更强的 reranker 或可学习选择器
