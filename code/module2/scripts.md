# 推荐方式：module2 使用 review/interact 分阶段流水
DATASET=amazon_industrial_and_scientific
BASE_MODEL_PATH="<YOUR_MODULE2_BASE_MODEL_PATH>"
VISION_MODEL_PATH="<YOUR_MODULE2_VISION_MODEL_PATH>"

# 1. review 阶段1：base-only，离线 vLLM
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 256 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_interest_max_tokens 128 \
  --save_step 1000 \
  --user_top_pct 10 \
  --item_top_pct 10 \
  --subset_strategy hybrid

# 2. review 阶段2：vision-only，离线 vLLM
python main-small.py \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --api_type local \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_vision_batch_size 64 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 128 \
  --vllm_max_images_per_prompt 4 \
  --vllm_interest_max_tokens 128 \
  --vision_image_cache_dir "output/$DATASET/tmp/vision_image_cache" \
  --vision_download_workers 64 \
  --vision_download_timeout 15 \
  --user_top_pct 10 \
  --item_top_pct 10 \
  --subset_strategy hybrid

# 3. review 阶段3：base-only，离线 vLLM
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 64 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_summary_max_tokens 128 \
  --save_step 50 \
  --user_review_max_samples 5 \
  --user_top_pct 10 \
  --item_top_pct 10 \
  --subset_strategy hybrid

# 4. interact 阶段：base-only，离线 vLLM，分段提取后汇总
python main-small.py \
  --dataset "$DATASET" \
  --get_interact_stage \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 64 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_interest_max_tokens 128 \
  --vllm_summary_max_tokens 128 \
  --user_history_segment_size 20 \
  --save_step 50 \
  --user_top_pct 10 \
  --item_top_pct 10 \
  --subset_strategy hybrid

# 5. 分别合并 review/interact 分片
# 生成：
# - output/$DATASET/review_interest_START_END.csv  （user_id, interest）
# - output/$DATASET/interact_interest_START_END.csv （user_id, interest）
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --user_top_pct 10 \
  --item_top_pct 10 \
  --subset_strategy hybrid
