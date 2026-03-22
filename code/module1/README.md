# 基本情况
## 1. 范式
推荐模型无关
## 2. 推荐模型选择
1. 传统协同过滤模型（MF）
2. 基于Transformer的模型（SASRec）

## 3. 当前脚本入口
- 根目录脚本：`shell/module1.sh`
- 解释感知重排：`shell/module1-rerank.sh`
- 通过 `REC_MODEL=sasrec` 或 `REC_MODEL=mf` 切换推荐器
- 推荐输出与发布结果统一按推荐器分目录组织，例如 `sasrec/top10.txt`、`sasrec/top10_scores.csv`、`mf/top10.txt`
- 默认路径示例：
  `code/module1/SASRec/SASRec.pytorch/python/recommend/<DATASET>/sasrec/top10.txt`
  `code/module1/mf/recommend/<DATASET>/top10.txt`
  `code/module3/data/<DATASET>/sasrec/top10.txt`

## 4. 解释感知重排

`shell/module1-rerank.sh` 用于把推荐候选与解释证据结合起来重排。它会读取：

- `module1` 产生的候选推荐列表
- `module2` 产生的用户兴趣
- `module3` 产生的物品特征

然后计算融合分：

`final_score = lambda_base * base_rank_score + (1 - lambda_base) * evidence_match_score`

其中：

- `base_rank_score` 优先来自推荐模型输出的原始分数归一化；如果分数文件不存在，则退回到原始推荐顺序
- `evidence_match_score` 来自用户兴趣和物品特征的词项匹配强度

建议使用更大的候选集合做重排，例如先召回 `top50`，再重排出最终 `top10`。如果直接在 `top10` 内部重排，`HR@10` 往往不会变化，只会影响位置相关指标。
