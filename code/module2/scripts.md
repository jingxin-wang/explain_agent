# 阶段1：只跑 base API，筛选 good_review（可提高并发打满单模型）
# 先启动 base 服务（示例）：
# vllm serve output/export/module2_base \
#   --port 6006 \
#   --served-model-name module2-base \
#   --gpu-memory-utilization 0.72 \
#   --max-model-len 512 \
#   --max-num-seqs 2 \
#   --enforce-eager
#
# 如果你的 served-model-name 不是 module2-base，请先：
# export MODULE2_LOCAL_BASE_MODEL=<你的served-model-name>
# 数据集名（会自动映射到 data/<dataset>/ 与 output/<dataset>/）
DATASET=amazon_industrial_and_scientific
python main-small.py \
  --dataset "$DATASET" \
  --get_good_review \
  --api_type local \
  --num_workers 8 \
  --good_review_save_step 1000 \
  --user_top_pct 1 \
  --item_top_pct 1

# 阶段2：停掉 base 模型，启动 reasoning 模型后继续跑（读取阶段1中间结果）
# 先启动 reasoning 服务（示例）：
# vllm serve output/export/module2_reasoning \
#   --port 6008 \
#   --served-model-name module2-reasoning \
#   --gpu-memory-utilization 0.72 \
#   --max-model-len 512 \
#   --max-num-seqs 2 \
#   --enforce-eager
#
# 如果你的 served-model-name 不是 module2-reasoning，请先：
# export MODULE2_LOCAL_REASONING_MODEL=<你的served-model-name>
python main-small.py \
  --dataset "$DATASET" \
  --get_cot_from_good_review \
  --api_type local \
  --num_workers 8 \
  --save_step 50 \
  --user_top_pct 1 \
  --item_top_pct 1

# 合并 COT 分片
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --user_top_pct 1 \
  --item_top_pct 1

# 旧模式（不推荐显存紧张场景）：每条样本内同时走两个 API
python main-small.py \
  --dataset "$DATASET" \
  --get \
  --api_type local \
  --save_step 50 \
  --user_top_pct 1 \
  --item_top_pct 1

# 典型产物路径（示例）
# output/amazon_industrial_and_scientific/cot_1_XXXX.csv
