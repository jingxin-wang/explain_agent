# explain_agent

这份 README 主要是给使用者看的上手说明，建议第一次使用仓库时从上往下顺着看一遍；后面的“参数手册”更适合在你需要改单个参数时当作查询表来用。

本仓库主流程分为五部分：

- `preprocess`：将原始数据整理成下游统一使用的 CSV 格式
- `module1`：训练推荐模型并生成推荐结果
- `module2`：提取用户兴趣点
- `module3`：提取物品特征
- `module6`：伪 gold、SFT 数据、微调、解释生成、评估

## 核心创新点

这个仓库的设计可以概括为三个核心点：

- 创新点 1：在证据构造层面，同时建模用户侧兴趣点和物品侧特征，并将用户评论文本、用户评论图片、物品特征图片以及物品评论图片中提取的文本内容统一纳入证据空间；进一步引入基于 LLM 的兴趣选择机制，压缩冗长兴趣提示、减少噪声证据、提升证据匹配质量
- 创新点 2：不把解释看作推荐完成后的附属文本，而是把用户兴趣与物品特征作为可计算证据回流到重排阶段，使解释能够反作用于推荐结果本身
- 创新点 3：在生成层面使用证据驱动的路由机制，根据样本实际可用的用户兴趣、物品特征及其组合情况，选择不同的微调模型，包括用户兴趣模型、物品特征模型和联合模型，实现推荐、证据与解释的有机融合

## 脚本入口

根目录 `shell/` 下提供可直接运行的完整脚本：

- `shell/preprocess.sh`
- `shell/module1.sh`
- `shell/module1-rerank.sh`
- `shell/module2.sh`
- `shell/module3.sh`
- `shell/module6-finetune.sh`
- `shell/module6-explain.sh`
- `shell/module6-evaluate.sh`

这些脚本会自动切到模块目录执行，不是简单 wrapper 调用。

## 开始前建议先确认

正式运行前建议先检查这些内容：

- 所有命令都在仓库根目录 `explain_agent/` 下执行
- 不同模块需要的 Python 环境已经准备好
- 如果你要从原始数据开始跑，原始数据需要放在 `code/preprocess/datasets/` 下
- 如果 `code/preprocess/outputs/<DATASET>/` 已经存在，可以直接跳过预处理
- 如果推荐结果、用户兴趣、物品特征、微调模型已经存在，也可以只跑后续需要的阶段

可以把整个仓库理解成下面这条链路：

- `preprocess`：统一整理底层数据
- `module1`：训练推荐模型并生成推荐结果
- `module1-rerank`：结合用户兴趣与物品特征，对候选推荐做解释感知重排
- `module2` 和 `module3`：生成解释证据
- `module6-finetune`：构造伪 gold、SFT 数据并训练解释模型
- `module6-explain`：用微调后的模型生成解释
- `module6-evaluate`：对解释结果做评估

## 解释感知重排

如果希望把“推荐”和“解释”更紧密地耦合起来，而不是只在推荐完成后单独生成解释，可以在 `module1` 和 `module6` 之间插入解释感知重排阶段：

- 第 1 步：先用 `SASRec` 生成较大的候选集合，例如 `top50`
- 第 2 步：用 `module2` 提取用户兴趣，用 `module3` 为这批候选物品提取特征
- 第 3 步：运行 `shell/module1-rerank.sh`，把原始排序分和“用户兴趣-物品特征匹配分”融合，输出最终 `top10`
- 第 4 步：`module6-explain` 读取重排后的推荐结果生成解释

这种做法的关键点是：解释证据不再只是事后描述，而是会反过来影响最终排序结果。

一个典型流程如下：

```bash
DATASET=Office_Products TOPK=50 bash shell/module1.sh

DATASET=Office_Products USER_TOP_PCT=1 bash shell/module2.sh

DATASET=Office_Products USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=50 \
RECOMMENDATION_FILE=code/module6/explain/data/Office_Products/Office_Products_top50.txt \
bash shell/module3.sh

DATASET=Office_Products USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=50 FINAL_TOPK=10 \
RECOMMENDATION_FILE=code/module6/explain/data/Office_Products/Office_Products_top50.txt \
bash shell/module1-rerank.sh

DATASET=Office_Products USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=10 \
RECOMMENDATION_FILE=code/module6/explain/data/Office_Products/Office_Products_top10.txt \
bash shell/module6-explain.sh
```

说明：

- 为了让重排真正改变推荐指标，建议先召回更大的候选集合，例如 `top50 -> top10`，而不是直接对 `top10` 内部换序。
- `shell/module1-rerank.sh` 会同时输出重排明细和一个简单的推荐指标摘要，便于论文中同时报告推荐指标和解释指标。
- `module1` 现在会额外生成 `*_scores.csv`，保存每个候选 item 的原始推荐分；`module1-rerank` 会优先读取这个文件融合真实推荐分，如果找不到才回退到基于原始名次的近似分数。
- 当前重排分采用 `lambda_base * 原始排序分 + (1 - lambda_base) * 解释证据匹配分` 的形式，其中 `lambda_base` 默认是 `0.65`。

### 生成推荐精度对比图

仓库提供了一个简单脚本，用于把三组主结果画成同一张图：

- `Direct-5`：推荐模型直接生成 `top5`
- `Recall50-Base5`：推荐模型先生成 `top50`，再直接截前 `5`
- `Recall50-Rerank5`：在 `top50` 候选上做解释感知重排后得到最终 `top5`

脚本路径：

- `code/module1/plot_rerank_metric_compare.py`

这个脚本会自动：

- 从 `top5.txt` 计算 `Direct-5`
- 从 `top50.txt` 计算 `Recall50-Base5`
- 从你指定的 rerank `metrics.json` 读取 `Recall50-Rerank5`
- 默认把前两组过滤到与 rerank 结果完全相同的用户集合，保证三组严格可比

一个典型命令如下：

```bash
MPLCONFIGDIR=/tmp/mpl_plot conda run -n explain_agent_llama_factory python \
code/module1/plot_rerank_metric_compare.py \
--dataset Office_Products \
--user_top_pct 0.1 \
--rerank_metrics_file code/module1/output/Office_Products/rerank/Office_Products_evidence_top50_to_5_llm_top5_metrics.json
```

默认输出：

- 图像：`code/module1/output/Office_Products/rerank/analysis/main_compare_direct_base_rerank.png`
- `Direct-5` 指标缓存：`code/module1/output/Office_Products/rerank/analysis/direct_top5_metrics.json`

图中会同时展示三项推荐指标：

- `HR`
- `NDCG`
- `MRR`

## 数据集规模

下表汇总了当前仓库 `code/preprocess/outputs` 中已经预处理好的数据集规模，表格按照“用户数从小到大”排序。这些数字来自工作区现有产物，所以如果你重新跑了预处理，统计结果也会随之变化。

| 数据集 | 用户数 | 物品数 | 交互数（评论数） | 有帮助评论数 | 有图片评论数（占比） | 有图片物品数（占比） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Industrial_and_Scientific` | 11,041 | 5,334 | 77,071 | 9,620 | 1,719（2.23%） | 3,491（65.45%） |
| `Video_Games` | 55,223 | 17,408 | 497,577 | 107,793 | 3,634（0.73%） | 14,969（85.99%） |
| `Office_Products` | 101,501 | 27,965 | 800,357 | 88,817 | 11,302（1.41%） | 20,542（73.46%） |
| `Movies_and_TV` | 297,529 | 60,175 | 3,410,019 | 642,009 | 6,971（0.20%） | 11,846（19.69%） |
| `TripAdvisor` | 653,754 | 3,945 | 878,561（878,633） | 387,971 | 0（0.00%） | 0（0.00%） |
| `Yelp` | 1,987,929 | 150,346 | 6,990,280 | 3,149,784 | 0（0.00%） | 36,680（24.40%） |

说明：

- `用户数` 和 `物品数` 来自 `user_map.json` 与 `item_map.json`。
- `交互数（评论数）` 在两者相同的时候只显示一个数字。
- 如果两者不相同，就会写成 `交互数（评论数）` 的形式；`TripAdvisor` 当前存在一个小的差异。
- `有帮助评论数` 来自 `review_vote_no_line.csv`。
- `有图片评论数（占比）` 表示 `all_review_no_line.csv` 中 `image` 非空的评论数量，以及它占全部评论的比例。
- `有图片物品数（占比）` 表示 `meta_item.csv` 中 `imageURL` 非空的物品数量，以及它占全部物品的比例。
- `TripAdvisor` 当前预处理结果里没有评论图片和物品图片，因此相关列为 `0`。

## 评论长度统计

为了更直观地理解不同数据集的评论噪声和文本规模差异，我们进一步统计了 `all_review_no_line.csv` 中 `reviewText` 的长度分布。下面给出每个数据集的评论条数、平均字符数、中位数字符数、P95 字符数，以及平均词数和中位词数。

| 数据集 | 评论数 | 平均字符数 | 中位数字符数 | P95 字符数 | 平均词数 | 中位词数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Industrial_and_Scientific` | 77,071 | 241.02 | 95 | 902 | 44.17 | 18 |
| `Video_Games` | 497,577 | 670.08 | 210 | 2,903 | 122.66 | 40 |
| `Office_Products` | 800,357 | 240.56 | 108 | 907 | 44.34 | 20 |
| `Movies_and_TV` | 3,410,019 | 458.89 | 135 | 2,096 | 81.15 | 25 |
| `TripAdvisor` | 878,561 | 801.95 | 619 | 2,047 | 146.37 | 112 |
| `Yelp` | 6,990,280 | 567.76 | 406 | 1,565 | 104.78 | 75 |

说明：

- 统计对象为预处理后的 `all_review_no_line.csv`，长度基于 `reviewText` 字段计算。
- `平均字符数` 容易受到超长评论影响；论文中更建议同时关注 `中位数字符数` 和 `P95`，以观察主体分布和长尾情况。
- `Industrial_and_Scientific` 与 `Office_Products` 的评论整体最短，中位长度约为 100 字符，说明大量评论是偏工具型、直接给结论的短评论。
- `TripAdvisor` 的评论整体最长，不仅平均长度高，中位长度也显著更高，说明其评论普遍包含更完整的场景描述和体验叙述。
- `Video_Games` 与 `Movies_and_TV` 呈现更明显的长尾分布，少量超长评论会显著拉高平均长度。
- 这些差异说明，直接使用原始评论进行用户兴趣建模和解释生成时，不同数据集面临的文本冗余、场景噪声和输入长度压力并不相同，因此也更需要兴趣抽取、兴趣选择与证据路由机制来压缩输入并突出有效证据。

## 抽样策略

由于部分数据集规模较大，仓库默认支持抽样式实验，而不是所有阶段都直接跑全量。这里最关键的四个控制参数是：

- `USER_TOP_PCT`：下游阶段保留多少用户

在下游标签命名里，整数形式的 `USER_TOP_PCT` 通常会被格式化成小数形式，例如 `1 -> 1.0`。

### 推荐搭配策略

`Office_Products` 作为主要参考配置：

- `USER_TOP_PCT`：`1 2 5 10`

`shell/module2.sh`、`shell/module3.sh`、`shell/module6-finetune.sh`、`shell/module6-explain.sh` 和 `shell/module6-evaluate.sh` 也直接支持这种写法。用斜杠 `/` 连接的值会按位置展开成多次顺序执行；单值会自动广播到所有运行；多个列表参数的长度必须一致。

例如，下面这条命令会自动展开成 4 次顺序执行：

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=10/20/50/100 \
BASE_SAVE_STEP=200/400/1000/2000 FINALIZE_SAVE_STEP=200/400/1000/2000 \
bash shell/module2.sh
```

基于数据集规模，并参考 `Office_Products` 的搭配方式，其他数据集可以按下面的建议设置：

<table>
  <thead>
    <tr>
      <th align="center">数据集</th>
      <th align="center">建议的 <code>USER_TOP_PCT</code></th>
      <th align="center">原因</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="4" align="center"><code>Industrial_and_Scientific</code></td>
      <td align="center"><code>10</code></td>
      <td rowspan="4" align="center">数据集较小，可以使用更高的用户覆盖率</td>
    </tr>
    <tr>
      <td align="center"><code>20</code></td>
    </tr>
    <tr>
      <td align="center"><code>50</code></td>
    </tr>
    <tr>
      <td align="center"><code>100</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Video_Games</code></td>
      <td align="center"><code>2</code></td>
      <td rowspan="4" align="center">中等规模 Amazon 子集，用户抽样可以比 Office 更宽</td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td align="center"><code>10</code></td>
    </tr>
    <tr>
      <td align="center"><code>20</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Office_Products</code></td>
      <td align="center"><code>1</code></td>
      <td rowspan="4" align="center">基准参考配置</td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td align="center"><code>10</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Movies_and_TV</code></td>
      <td align="center"><code>0.5</code></td>
      <td rowspan="4" align="center">用户和物品规模更大，需要更保守的用户抽样</td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>TripAdvisor</code></td>
      <td align="center"><code>0.5</code></td>
      <td rowspan="4" align="center">用户规模大，但物品池相对较小</td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Yelp</code></td>
      <td align="center"><code>0.1</code></td>
      <td rowspan="4" align="center">全仓库最大的数据集，建议采用更保守的用户抽样</td>
    </tr>
    <tr>
      <td align="center"><code>0.2</code></td>
    </tr>
    <tr>
      <td align="center"><code>0.5</code></td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
  </tbody>
</table>

实践建议：

- 先从最小的一组开始跑，再根据时间预算和显存预算逐步放大。
- 如果你想严格对齐当前 `Office_Products` 基线，直接复用表格中 `Office_Products` 下面的四行配置即可。

补充说明：`module6-finetune.sh` 里的兴趣选择参数 `SELECTED_INTEREST_TOPK` 和 `EMBEDDING_CANDIDATE_POOL` 也建议和上面的数据集搭配策略一起维护。这两个值通常要在跑完 `module2` 和 `module3` 之后，结合生成出来的用户兴趣点和物品特征结果来校准，不同数据集往往不同。

当前已经登记到 `shell/module6-finetune.sh` 的数据集默认值：

| 数据集 | `SELECTED_INTEREST_TOPK` | `EMBEDDING_CANDIDATE_POOL` |
| --- | --- | --- |
| `Industrial_and_Scientific` | `2` | `5` |

例如运行：

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=10 RECOMMENDED_ITEM_TOPK=2 bash shell/module6-finetune.sh
```

如果没有显式覆盖，脚本会自动补上 `SELECTED_INTEREST_TOPK=2` 和 `EMBEDDING_CANDIDATE_POOL=5`。

## 快速开始

在仓库根目录执行：

在执行脚本之前，你可以先选择性设置：

```bash
export HF_ENDPOINT="https://hf-mirror.com"
```

在部分环境下，这样可以帮助你下载 Hugging Face 模型，从而避免再额外做代理配置。

```bash
bash shell/preprocess.sh
bash shell/module1.sh
bash shell/module2.sh
bash shell/module3.sh
bash shell/module6-finetune.sh
bash shell/module6-explain.sh
bash shell/module6-evaluate.sh
```

如果你想直接复现一组 `Movies_and_TV` 的完整实验，可以按下面的顺序运行。

```bash
# 预处理

DATASET=Movies_and_TV \
bash shell/preprocess.sh

# 推荐

DATASET=Movies_and_TV TOPK=1/5/10/50/100 STAGES="transfer recommend" \
bash shell/module1.sh

# 用户兴趣

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
bash shell/module2.sh

# 物品特征

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 \
bash shell/module3.sh

# 感知重排

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=10 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=50 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=10 STAGES="publish" \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=50 STAGES="publish" \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 STAGES="publish" \
bash shell/module1-rerank.sh

# 生成参考文本

DATASET=Movies_and_TV USER_TOP_PCT=0.01 STAGES="pseudo-gold" \
bash shell/module6-finetune.sh

# 解释

## 微调 vs 不微调

### 用 Llama-8B 表示未微调的模型

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
BASE_MODEL_PATH=meta-llama/Meta-Llama-3.1-8B-Instruct \
EXPLAIN_OUTPUT_NAME=w-o-finetune/no-finetune \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### 用 Qwen-14B 模拟微调后的模型

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-finetune/pseudo-finetune \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## history-only vs user-interest vs item-feature vs joint（伪微调）

### history-only

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=history_only \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/history-only \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### user-interest

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=user_interest \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/user-interest \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### item-feature

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=item_feature \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/item-feature \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### joint

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=joint \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/joint \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

## 无兴趣选择 vs 有兴趣选择

### 无兴趣选择

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
INTEREST_SELECTOR=none \
EXPLAIN_OUTPUT_NAME=w-o-selector/no-selector \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### 有兴趣选择

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
INTEREST_SELECTOR=embedding_llm \
EXPLAIN_OUTPUT_NAME=w-o-selector/embedding_llm_selector \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## 不使用路由 vs 使用路由

### 不使用路由

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USE_ROUTING=0 \
TARGET_KINDS=joint \
EXPLAIN_OUTPUT_NAME=w-o-routing/no-routing \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### 使用路由

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USE_ROUTING=1 \
EXPLAIN_OUTPUT_NAME=w-o-routing/with-routing \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## 是否重排

### 未重新排序

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
RECOMMENDATION_FILE=/home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/top5_base.txt \
EXPLAIN_OUTPUT_NAME=w-o-rerank/no-rerank \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### 重新排序

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
RECOMMENDATION_FILE=/home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/top5.txt \
EXPLAIN_OUTPUT_NAME=w-o-rerank/with-rerank \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

# 评估

## 是否微调

DATASET=Movies_and_TV USER_TOP_PCT=0.01 STAGES="compare" \
MODELS_CSV="w-o-finetune/no-finetune,w-o-finetune/pseudo-finetune" \
bash shell/module6-evaluate.sh

## 不同上下文

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-context/history-only,w-o-context/user-interest,w-o-context/item-feature,w-o-context/joint" \
bash shell/module6-evaluate.sh

## 是否有兴趣选择

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-selector/no-selector,w-o-selector/embedding_llm_selector" \
bash shell/module6-evaluate.sh

## 是否使用路由

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-routing/no-routing,w-o-routing/with-routing" \
bash shell/module6-evaluate.sh

## 是否重排

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-rerank/no-rerank,w-o-rerank/with-rerank" \
bash shell/module6-evaluate.sh
```

## 流程总览

| 步骤 | 脚本 | 主要输入 | 主要输出 | 作用 |
| --- | --- | --- | --- | --- |
| 1 | `shell/preprocess.sh` | 原始数据文件 | `code/preprocess/outputs/<DATASET>/...` | 将不同来源数据统一整理成标准格式 |
| 2 | `shell/module1.sh` | `interact.csv` | 推荐结果 txt | 训练 SASRec 并生成推荐 |
| 3 | `shell/module2.sh` | `history.csv`、`review.csv`、`meta_item.csv` | 用户兴趣点结果与分析文档 | 提取用户兴趣点 |
| 4 | `shell/module3.sh` | 推荐结果、`review.csv`、`meta_item.csv` | 物品特征结果与分析文档 | 提取推荐物品特征 |
| 5 | `shell/module6-finetune.sh` | module2/module3 输出和推荐结果 | 伪 gold、SFT 数据、LoRA/merged 模型 | 构造训练数据并完成微调 |
| 6 | `shell/module6-explain.sh` | 微调后的模型和路由输入 | 最终解释 CSV | 生成解释结果 |
| 7 | `shell/module6-evaluate.sh` | 解释结果和伪 gold 参考答案 | 评估结果汇总 | 评估解释质量 |

## 如何使用这个仓库

### 1. 先选数据集

仓库当前已经有多个预处理后的数据集，例如 `Video_Games`、`Office_Products`、`Movies_and_TV`、`Industrial_and_Scientific`、`TripAdvisor`、`Yelp`。

- 通过 `DATASET=<name>` 切换数据集
- 只有在预处理阶段才需要关心 `DATASET_TYPE`
- Amazon 子集例如 `Video_Games`、`Office_Products`、`Movies_and_TV`、`Industrial_and_Scientific` 都应使用 `DATASET_TYPE=amazon`

### 2. 按顺序运行完整流程

一个典型的全流程命令如下：

```bash
DATASET=Video_Games DATASET_TYPE=amazon bash shell/preprocess.sh
DATASET=Video_Games bash shell/module1.sh
DATASET=Video_Games bash shell/module2.sh
DATASET=Video_Games bash shell/module3.sh
DATASET=Video_Games bash shell/module6-finetune.sh
DATASET=Video_Games bash shell/module6-explain.sh
DATASET=Video_Games bash shell/module6-evaluate.sh
```

### 3. 理解每一步依赖什么

- `preprocess.sh` 会生成后续模块共用的基础文件
- `module1.sh` 读取 `code/preprocess/outputs/<DATASET>/interact.csv`
- `module2.sh` 读取复制到 `code/module2/data/<DATASET>/` 下的预处理文件
- `module3.sh` 读取 `code/module3/data/<DATASET>/` 下的数据，以及 `module1` 的推荐结果
- `module6-finetune.sh` 依赖 `module2`、`module3` 和推荐结果
- `module6-explain.sh` 依赖 `module6-finetune.sh` 训练出的模型
- `module6-evaluate.sh` 依赖解释结果与伪 gold 文件

### 4. 知道哪些步骤可以跳过

- 如果 `code/preprocess/outputs/<DATASET>/` 已经准备好，可以跳过 `preprocess.sh`
- 如果推荐文件已经生成并发布到下游目录，可以跳过 `module1.sh`
- 如果用户兴趣或物品特征已经生成，且你不需要重跑，可以跳过 `module2.sh` 或 `module3.sh`
- 如果伪 gold、SFT 数据和微调模型已经存在，可以跳过 `module6-finetune.sh`
- 如果你当前只想迭代解释与评估，直接跑 `module6-explain.sh` 和 `module6-evaluate.sh` 即可

### 5. 重点关注这些输出目录

| 阶段 | 关键输出位置 |
| --- | --- |
| 预处理 | `code/preprocess/outputs/<DATASET>/` |
| 推荐 | `code/module1/SASRec/SASRec.pytorch/python/recommend/<DATASET>/`，以及发布到 `code/module3/data/<DATASET>/` 的文件 |
| 用户兴趣 | `code/module2/output/<DATASET>/` |
| 物品特征 | `code/module3/output/<DATASET>/` |
| 微调数据 / 模型 | `code/module6/LLaMA-Factory/data/<DATASET>/` 与 `code/module6/LLaMA-Factory/models/explain_agent/` |
| 解释结果 | `code/module6/explain/outputs/<DATASET>/` |
| 评估结果 | `code/module6/explain/evaluate-result/<DATASET>/` |

## 参数传递方式

所有参数通过环境变量传入：

```bash
VAR1=value VAR2=value bash shell/module6-explain.sh
```


## 参数手册

### `shell/preprocess.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `DATASET` | `Video_Games` | 数据集名 |
| `DATASET_TYPE` | `amazon` | 原始数据类型：`amazon/tripadvisor/yelp` |
| `STAGES` | `prepare publish` | 执行阶段集合 |
| `OUTPUT_DIR` | `code/preprocess/outputs/$DATASET` | 预处理输出目录 |

#### Amazon 参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `INTER_PATH` | 空 | Amazon 交互文件路径，可选 |
| `META_PATH` | 空 | Amazon 元数据文件路径，可选 |

#### TripAdvisor 参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `REVIEW_PATH` | 空 | TripAdvisor reviews.csv 路径，可选 |
| `OFFERING_PATH` | 空 | TripAdvisor offerings.csv 路径，可选 |

#### Yelp 参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `REVIEW_PATH` | 空 | Yelp review JSON 路径，可选 |
| `BUSINESS_PATH` | 空 | Yelp business JSON 路径，可选 |
| `PHOTO_PATH` | 空 | Yelp photo metadata 路径，可选 |
| `PHOTOS_DIR` | 空 | Yelp 图片目录路径，可选 |
| `MAX_PHOTOS_PER_BUSINESS` | `5` | 每个商家最多保留图片数 |

#### 分发参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PUBLISH_TO_MODULE2` | `1` | 是否复制到 module2 数据目录 |
| `PUBLISH_TO_MODULE3` | `0` | 是否复制到 module3 数据目录 |
| `PUBLISH_TO_MODULE6` | `0` | 是否复制到 module6 数据目录 |
| `MODULE2_DATA_DIR` | `code/module2/data/$DATASET` | module2 目标目录 |
| `MODULE3_DATA_DIR` | `code/module3/data/$DATASET` | module3 目标目录 |
| `MODULE6_DATA_DIR` | `code/module6/explain/data/$DATASET` | module6 目标目录 |

### `shell/module1.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `DATASET` | `Video_Games` | 数据集名 |
| `STAGES` | `transfer train recommend publish` | 执行阶段集合 |
| `INPUT_CSV` | `code/preprocess/outputs/$DATASET/interact.csv` | 输入交互 CSV |
| `OUTPUT_TXT` | `code/module1/SASRec/SASRec.pytorch/python/data/$DATASET.txt` | SASRec 格式交互文件 |

#### SASRec 训练参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `TRAIN_DIR` | `lr0.0005` | 训练输出目录后缀 |
| `BATCH_SIZE` | `64` | 训练批量大小 |
| `LR` | `0.0005` | 学习率 |
| `MAXLEN` | `200` | 序列最大长度 |
| `HIDDEN_UNITS` | `50` | 隐层维度 |
| `NUM_BLOCKS` | `2` | Transformer block 数量 |
| `NUM_HEADS` | `1` | 注意力头数 |
| `DROPOUT_RATE` | `0.1` | Dropout 比例 |
| `L2_EMB` | `0.0` | embedding L2 正则 |
| `NUM_EPOCHS` | `100` | 训练轮数 |
| `DEVICE` | `cuda` | 训练 / 推理设备 |
| `NORM_FIRST` | `0` | 设置为 `1` 时启用 `--norm_first` |

#### 推荐参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `TOPK` | `10` | 每个用户输出的推荐数量 |
| `STATE_DICT_PATH` | 根据训练参数自动生成 | 训练好的 SASRec 权重路径 |
| `RECOMMEND_OUTPUT_FILE` | `code/module1/SASRec/SASRec.pytorch/python/recommend/${DATASET}/${DATASET}_${REC_MODEL}_top${TOPK}.txt` | 推荐结果文件 |

#### 分发参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PUBLISH_TO_MODULE3` | `0` | 是否复制推荐结果到 module3 数据目录 |
| `MODULE3_DATA_DIR` | `code/module3/data/$DATASET` | module3 目标目录 |

### `shell/module2.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器路径 |
| `DATASET` | `Video_Games` | 数据集名 |
| `USER_TOP_PCT` | `1` | 用户保留比例（整数会在下游格式化为 `1.0`） |
| `SUBSET_STRATEGY` | `hybrid` | 用户筛选策略：`range/spread/hybrid` |
| `USER_REVIEW_MAX_SAMPLES` | `64` | 每个用户最多采样评论数 |
| `USER_REVIEW_SAMPLE_STRATEGY` | `spread` | 评论采样策略 |
| `STAGES` | `review-base review-vision review-finalize combine analyze` | 执行阶段集合 |
| `REVIEW_START_IDX` | `0` | 手动指定 review 链路起始下标；大于 `0` 时会覆盖自动续跑 |
| `USER_INTEREST_START_IDX` | `0` | `combine` 阶段的手动起始下标 |
| `AUTO_RESUME` | `1` | 是否根据已有分片自动从断点续跑；对已完成链路会自动跳过 |

#### 模型与推理参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `BASE_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | 文本模型 |
| `VISION_MODEL_PATH` | `Qwen/Qwen2.5-VL-7B-Instruct` | 视觉模型 |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | vLLM 显存利用率 |
| `VLLM_MAX_MODEL_LEN` | `4096` | 最大上下文长度 |
| `VLLM_MAX_NUM_SEQS` | `256` | 并发序列数 |
| `VLLM_BATCH_SIZE` | `256` | 文本批量 |
| `VLLM_VISION_BATCH_SIZE` | `64` | 视觉批量 |
| `VLLM_MAX_IMAGES_PER_PROMPT` | `4` | 每条请求允许的最大图片数 |
| `VLLM_INTEREST_MAX_TOKENS_TEXT` | `256` | review-base 阶段输出长度上限 |
| `VLLM_INTEREST_MAX_TOKENS_VISION` | `512` | review-vision 阶段输出长度上限 |
| `VLLM_SUMMARY_MAX_TOKENS` | `2048` | review-finalize 阶段输出长度上限 |

#### 下载与保存参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `VISION_DOWNLOAD_WORKERS` | `64` | 图片下载并发数 |
| `VISION_DOWNLOAD_TIMEOUT` | `30` | 图片下载超时（秒） |
| `VISION_IMAGE_CACHE_DIR` | `code/module2/output/$DATASET/vision_image_cache` | 图片缓存目录 |
| `BASE_SAVE_STEP` | `200` | review-base 分批写盘步长 |
| `FINALIZE_SAVE_STEP` | `200` | review-finalize 分批写盘步长 |

### `shell/module3.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `ANALYSIS_PYTHON_BIN` | `python` | 分析脚本 Python |
| `DATASET` | `Video_Games` | 数据集名 |
| `USER_TOP_PCT` | `1` | 用户保留比例 |
| `SUBSET_STRATEGY` | `hybrid` | 用户筛选策略 |
| `RECOMMENDED_ITEM_TOPK` | `2` | 每个用户使用的推荐 TopK |
| `ITEM_REVIEW_MAX_SAMPLES` | `64` | 每个 item 最多采样评论数 |
| `ITEM_REVIEW_SAMPLE_STRATEGY` | `spread` | item 评论采样策略 |
| `STAGES` | `review-base review-vision review-finalize image-vision image-finalize attribute combine analyze` | 执行阶段集合 |
| `ITEM_REVIEW_START_IDX` | `0` | 手动指定 review 相关链路的起始下标；大于 `0` 时会覆盖自动续跑 |
| `ITEM_IMAGE_START_IDX` | `0` | 手动指定 image 相关链路的起始下标；大于 `0` 时会覆盖自动续跑 |
| `ITEM_ATTRIBUTE_START_IDX` | `0` | 手动指定 attribute 链路的起始下标；大于 `0` 时会覆盖自动续跑 |
| `AUTO_RESUME` | `1` | 是否根据已有分片自动从断点续跑；对已完成链路会自动跳过 |

#### 模型与推理参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `BASE_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | 文本模型 |
| `VISION_MODEL_PATH` | `Qwen/Qwen2.5-VL-7B-Instruct` | 视觉模型 |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | vLLM 显存利用率 |
| `VLLM_MAX_MODEL_LEN` | `4096` | 最大上下文长度 |
| `VLLM_MAX_NUM_SEQS` | `256` | 并发序列数 |
| `VLLM_BATCH_SIZE` | `256` | 文本批量 |
| `VLLM_VISION_BATCH_SIZE` | `256` | 视觉批量 |
| `VLLM_MAX_IMAGES_PER_PROMPT` | `4` | 每条请求最大图片数 |
| `VLLM_FEATURE_MAX_TOKENS_TEXT` | `256` | review-base 输出长度上限 |
| `VLLM_FEATURE_MAX_TOKENS_REVIEW_VISION` | `512` | review-vision 输出长度上限 |
| `VLLM_FEATURE_MAX_TOKENS_IMAGE_VISION` | `1024` | image-vision 输出长度上限 |
| `VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE` | `2048` | attribute 输出长度上限 |
| `VLLM_SUMMARY_MAX_TOKENS` | `2048` | finalize 输出长度上限 |

#### 下载与保存参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `VISION_DOWNLOAD_WORKERS` | `64` | 图片下载并发 |
| `VISION_DOWNLOAD_TIMEOUT` | `30` | 图片下载超时（秒） |
| `VISION_IMAGE_CACHE_DIR` | `code/module3/output/$DATASET/vision_image_cache` | 图片缓存目录 |
| `REVIEW_BASE_SAVE_STEP` | `400` | review-base 写盘步长 |
| `IMAGE_VISION_SAVE_STEP` | `400` | image-vision 写盘步长 |
| `ATTRIBUTE_SAVE_STEP` | `400` | attribute 写盘步长 |

### `shell/module6-finetune.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `LLAMAFACTORY_BIN` | `llamafactory-cli` | LLaMA-Factory CLI |
| `ANALYSIS_PYTHON_BIN` | `python` | 分析脚本 Python |
| `DATASET` | `Video_Games` | 数据集名 |
| `USER_TOP_PCT` | `1` | 用户比例 |
| `SUBSET_STRATEGY` | `hybrid` | 用户筛选策略 |
| `RECOMMENDED_ITEM_TOPK` | `2` | 推荐 TopK |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | 目标数据类型 |
| `SFT_PROMPT_STYLE` | `specialized` | SFT prompt 风格 |
| `STAGES` | `pseudo-gold build-sft-data finetune` | 执行阶段集合 |

#### 兴趣选择参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `INTEREST_SELECTOR` | `embedding_llm` | 选择器：`none/llm/embedding/embedding_llm` |
| `SELECTED_INTEREST_TOPK` | 按数据集自动决定（`Industrial_and_Scientific` -> `2`） | 最终保留兴趣点数 |
| `EMBEDDING_CANDIDATE_POOL` | 按数据集自动决定（`Industrial_and_Scientific` -> `5`） | embedding 粗排候选池大小 |
| `EMBEDDING_MODEL_PATH` | 空 | embedding 模型路径 |
| `EMBEDDING_DEVICE` | `cuda` | embedding 运行设备 |
| `SELECTED_INTEREST_MIN_SCORE` | `0.0` | embedding 最小分数阈值 |
| `MAX_USER_INTEREST_CHARS` | `1024` | 兴趣文本最大长度 |

#### 模型参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `TEACHER_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | gold/SFT 生成模型 |
| `SELECTOR_TEACHER_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | selector LLM 模型 |
| `BASE_MODEL_PATH` | `meta-llama/Meta-Llama-3.1-8B-Instruct` | LoRA 训练基座模型 |

#### vLLM 与导出参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | 显存利用率 |
| `VLLM_MAX_MODEL_LEN` | `4096` | 最大上下文长度 |
| `VLLM_MAX_NUM_SEQS_PSEUDO_GOLD` | `64` | pseudo-gold 并发 |
| `VLLM_MAX_NUM_SEQS_SFT` | `128` | SFT 数据生成并发 |
| `VLLM_MAX_NEW_TOKENS_PSEUDO_GOLD` | `2048` | pseudo-gold 输出长度上限 |
| `VLLM_MAX_NEW_TOKENS_SFT` | `2048` | SFT 生成输出长度上限 |
| `VLLM_BATCH_SIZE_PSEUDO_GOLD` | `256` | pseudo-gold 批量 |
| `LLM_BATCH_SIZE_SFT` | `256` | SFT LLM 批量 |
| `SELECTOR_VLLM_MAX_NEW_TOKENS` | `64` | selector 输出长度上限 |
| `SELECTOR_VLLM_BATCH_SIZE` | `64` | selector 批量 |
| `RUN_EXPORT` | `1` | 是否导出 merged 模型 |
| `EXPORT_SIZE` | `5` | 导出并发大小 |
| `EXPORT_DEVICE` | `cpu` | 导出设备 |

#### 路径与命名参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | 运行标签 |
| `PSEUDO_GOLD_OUTPUT_DIR` | `code/module6/explain/outputs/$DATASET/pseudo-gold/$TAG` | gold 输出目录 |
| `PSEUDO_GOLD_OUTPUT_FILE` | `pseudo_gold_joint_gen.csv` | gold 文件名 |
| `PSEUDO_GOLD_PROMPT_OUTPUT_FILE` | `pseudo_gold_joint_gen_prompts.csv` | gold prompt 文件名 |
| `SFT_OUTPUT_DIR` | `code/module6/LLaMA-Factory/data/$DATASET` | SFT 数据输出目录 |

### `shell/module6-explain.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `ANALYSIS_PYTHON_BIN` | `python` | 分析脚本 Python |
| `DATASET` | `Video_Games` | 数据集名 |
| `USER_TOP_PCT` | `1` | 用户比例 |
| `SUBSET_STRATEGY` | `hybrid` | 用户筛选策略 |
| `RECOMMENDED_ITEM_TOPK` | `2` | 推荐 TopK |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | 目标解释类型 |
| `PROMPT_TYPE` | `specialized` | prompt 风格 |
| `NUM_GENERATIONS` | `2` | 每个样本生成次数 |
| `STAGES` | `explain` | 执行阶段 |

#### 兴趣选择参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `INTEREST_SELECTOR` | `embedding_llm` | selector 模式 |
| `SELECTED_INTEREST_TOPK` | `2` | 选择后保留数量 |
| `EMBEDDING_CANDIDATE_POOL` | `5` | embedding 粗排候选池 |
| `EMBEDDING_MODEL_PATH` | 空 | embedding 模型路径 |
| `EMBEDDING_DEVICE` | `cpu` | embedding 设备 |
| `SELECTED_INTEREST_MIN_SCORE` | `0.0` | selector 最小分数阈值 |
| `MAX_USER_INTEREST_CHARS` | `1024` | 兴趣文本最大长度 |
| `MAX_ITEM_FEATURE_CHARS` | `1024` | 特征文本最大长度 |
| `MAX_HISTORY_ITEMS` | `8` | 历史条目上限 |

#### 生成模型参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `MODEL_ROOT` | `code/module6/LLaMA-Factory/models/explain_agent` | 微调模型根目录 |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | 显存利用率 |
| `VLLM_MAX_MODEL_LEN` | `4096` | 上下文长度上限 |
| `VLLM_MAX_NUM_SEQS` | `256` | 并发序列数 |
| `VLLM_MAX_NEW_TOKENS` | `2048` | 解释输出长度上限 |
| `VLLM_BATCH_SIZE` | `256` | 解释生成批量 |

#### selector LLM 参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `SELECTOR_VLLM_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | selector LLM 模型 |
| `SELECTOR_VLLM_MAX_NEW_TOKENS` | `64` | selector 输出长度上限 |
| `SELECTOR_VLLM_BATCH_SIZE` | `256` | selector 批量 |

#### 输出参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | 运行标签 |
| `EXPLAIN_OUTPUT_ROOT` | `code/module6/explain/outputs/$DATASET` | explain 输出根目录 |
| `EXPLAIN_OUTPUT_NAME` | `ours` | 输出目录名 |

### `shell/module6-evaluate.sh`

#### 基础参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python 解释器 |
| `DATASET` | `Video_Games` | 数据集 |
| `USER_TOP_PCT` | `1` | 用户比例（用于组装 TAG） |
| `RECOMMENDED_ITEM_TOPK` | `2` | 推荐 TopK（用于组装 TAG） |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | split 模式评估类型 |
| `EVAL_LAYOUT` | `merged` | 评估布局：`merged/split/both` |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | 运行标签 |

#### 路径与参考参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `OUT_ROOT` | `code/module6/explain/outputs/$DATASET` | explain 输出根目录 |
| `EVAL_ROOT` | `code/module6/explain/evaluate-result/$DATASET` | 评估输出根目录 |
| `PSEUDO_GOLD_OUTPUT_DIR` | `code/module6/explain/outputs/$DATASET/pseudo-gold` | 参考答案目录 |
| `PSEUDO_GOLD_OUTPUT_FILE` | `pseudo_gold_joint_gen.csv` | 参考答案文件名 |
| `REFERENCE_FILE` | `$PSEUDO_GOLD_OUTPUT_DIR/$TAG/$PSEUDO_GOLD_OUTPUT_FILE` | 可手动指定参考文件 |
| `REFERENCE_COL` | `pseudo_gold` | 参考列名 |

#### 指标组参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `METRIC_GROUPS` | `lexical llm semantic other` | 需要执行的评估组 |
| `COMPARE_GROUPS` | `lexical llm semantic other` | 需要执行的对比汇总组 |
| `MAX_SAMPLES` | `0` | 最大评估样本数，`0` 表示全量 |

#### LLM Judge 参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `FAST_EVAL` | `1` | 快速模式开关（会覆盖部分参数） |
| `LLM_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | LLM 评估模型 |
| `LLM_INFER_BACKEND` | `vllm` | LLM 评估后端 |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | judge 显存利用率 |
| `VLLM_MAX_MODEL_LEN` | `4096` | judge 上下文长度 |
| `VLLM_MAX_NUM_SEQS` | `256`（`FAST_EVAL=1` 时 `384`） | judge 并发 |
| `VLLM_MAX_NEW_TOKENS_LLM` | `64`（`FAST_EVAL=1` 时 `48`） | judge 输出长度 |
| `LLM_BATCH_SIZE` | `256`（`FAST_EVAL=1` 时 `384`） | judge 批量 |

#### 语义与其他指标参数

| 变量 | 默认值 | 作用 |
| --- | --- | --- |
| `DEVICE` | `cuda:0` | 评估设备 |
| `BART_REPO_PATH` | `code/module6/explain/evaluate/BARTScore` | BARTScore 代码目录 |
| `BART_CHECKPOINT` | `facebook/bart-large-cnn` | BARTScore checkpoint |
| `BERT_LANG` | `en` | BERTScore 语言 |
| `BLEURT_CHECKPOINT` | `lucadiliello/BLEURT-20-D12` | BLEURT checkpoint |
| `BLEURT_BACKEND` | `pytorch` | BLEURT 后端 |
| `BATCH_SIZE_BART` | `32` | BARTScore 批量 |
| `BATCH_SIZE_BERT` | `32` | BERTScore 批量 |
| `BATCH_SIZE_BLEURT` | `64` | BLEURT 批量 |
| `GPTSCORE_CHECKPOINT` | `google/flan-t5-base` | GPTScore checkpoint |
| `GPTSCORE_BATCH_SIZE` | `4`（`FAST_EVAL=1` 时 `12`） | GPTScore 批量 |
| `GPTSCORE_ASPECT` | `quality` | GPTScore 评分维度 |

## 推荐执行顺序

1. `bash shell/preprocess.sh`
2. `bash shell/module1.sh`
3. `bash shell/module2.sh`
4. `bash shell/module3.sh`
5. `bash shell/module6-finetune.sh`
6. `bash shell/module6-explain.sh`
7. `bash shell/module6-evaluate.sh`

## 常见命令模板

只跑预处理：

```bash
DATASET=Video_Games DATASET_TYPE=amazon \
bash shell/preprocess.sh
```

只跑推荐模块：

```bash
DATASET=Video_Games DEVICE=cuda NUM_EPOCHS=100 TOPK=10 \
bash shell/module1.sh
```

只跑 explain：

```bash
DATASET=Video_Games USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=2 \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-explain.sh
```

只跑 merged 评估，先不跑 llm（更稳）：

```bash
DATASET=Video_Games TAG='1.0+top2' EVAL_LAYOUT=merged \
METRIC_GROUPS='lexical semantic other' \
COMPARE_GROUPS='lexical semantic other' \
MPLCONFIGDIR=/tmp/matplotlib \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-evaluate.sh
```
