# 推荐方式：module2 直接使用本地 vLLM Python API，不再依赖本地 HTTP 服务
DATASET=amazon_industrial_and_scientific
BASE_MODEL_PATH="<YOUR_MODULE2_BASE_MODEL_PATH>"
REASONING_MODEL_PATH="<YOUR_MODULE2_REASONING_MODEL_PATH>"

# 阶段1：只跑 base，筛选 good_review
python main-small.py \
  --dataset "$DATASET" \
  --get_good_review \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_base_max_tokens 8 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --good_review_save_step 1000 \
  --user_top_pct 1 \
  --item_top_pct 1

# 阶段2：切到 reasoning 模型继续跑（读取阶段1中间结果）
python main-small.py \
  --dataset "$DATASET" \
  --get_cot_from_good_review \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_reasoning_model_path "$REASONING_MODEL_PATH" \
  --vllm_reasoning_max_tokens 256 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --save_step 50 \
  --user_top_pct 1 \
  --item_top_pct 1

# 合并 COT 分片
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --user_top_pct 1 \
  --item_top_pct 1

# 单阶段旧流程也可直连 vLLM，但仍推荐上面的两阶段
python main-small.py \
  --dataset "$DATASET" \
  --get \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_reasoning_model_path "$REASONING_MODEL_PATH" \
  --save_step 50 \
  --user_top_pct 1 \
  --item_top_pct 1

# 典型产物路径（示例）
# output/amazon_industrial_and_scientific/cot_1_XXXX.csv
