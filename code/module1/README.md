# 基本情况
## 1. 范式
推荐模型无关
## 2. 推荐模型选择
1. 传统协同过滤模型（MF）
2. 基于Transformer的模型（SASRec）
3. 自监督序列推荐模型（S3Rec）
4. 基于双向Transformer的模型（BERT4Rec）
5. 解释型推荐模型（PETER）
6. 生成式解释推荐模型（PEPLER，当前默认接入 `MF` 正则版本）
7. 大语言模型推荐模型（PLEASER）

## 3. 当前脚本入口
- 根目录脚本：`shell/module1.sh`
- 解释感知重排：`shell/module1-rerank.sh`
- 通过 `REC_MODEL=sasrec`、`REC_MODEL=s3rec`、`REC_MODEL=mf`、`REC_MODEL=bert4rec`、`REC_MODEL=peter`、`REC_MODEL=pepler` 或 `REC_MODEL=pleaser` 切换推荐器
- 推荐输出与发布结果统一按推荐器分目录组织，例如 `sasrec/top10.txt`、`s3rec/top10.txt`、`peter/top10.txt`、`pepler/top10.txt`、`pleaser/top10.txt`
- `S3Rec` 额外支持 `S3REC_MODE=legacy_sampled`
- 当前 `mf / sasrec / s3rec / bert4rec / peter / pepler` 主线默认统一使用同一份 sampled negative 文件做评估与 topK 选择，文件默认在 `code/module1/SASRec/SASRec.pytorch/python/data/<DATASET>_sample.txt`
- `PETER / PEPLER` 当前已接入 `Industrial_and_Scientific`；`PEPLER` 默认读取 `comparison/traditional_explainable_recommendation/PEPLER/gpt2_local`
- `PLEASER` 已接入 `Industrial_and_Scientific`；在该数据集下训练时可将 `PLEASER_MAX_EPOCHS` 设置为 `150`
- 默认路径示例：
  `code/module1/SASRec/SASRec.pytorch/python/recommend/<DATASET>/sasrec/top10.txt`
  `code/module1/s3rec/recommend/<DATASET>/top10.txt`
  `code/module1/mf/recommend/<DATASET>/top10.txt`
  `code/module1/bert4rec/recommend/<DATASET>/top10.txt`
  `code/module1/peter/recommend/<DATASET>/top10.txt`
  `code/module1/pepler/recommend/<DATASET>/top10.txt`
  `code/module1/pleaser/recommend/<DATASET>/top10.txt`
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

## 5. S3Rec 两种模式

- `S3REC_MODE=module1_full`
  - 当前 `module1` 原生封装版
  - 适合输出 `topK.txt` / `topK_scores.csv`
  - 更适合接 rerank 链路
- `S3REC_MODE=legacy_sampled`
  - 迁移自旧的 `comparison/recommendation_accuracy_baselines/traditional_recommendation/S3Rec`
  - 使用 `transfer/pretrain/train/recommend/publish` 统一管理老高分实验
  - `train` 保留 sampled-ranking 指标日志与摘要
  - `recommend/publish` 导出的 `topK.txt` / `topK_scores.csv` 也基于 sampled candidates，与这条链的训练/评测口径一致
