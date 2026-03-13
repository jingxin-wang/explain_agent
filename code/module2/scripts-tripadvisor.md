# Module 2: User interest extraction for TripAdvisor
cd /home/jingxin-wang/paper/explain_agent/code/module2
DATASET=TripAdvisor
USER_TOP_PCT=0.1
USER_REVIEW_MAX_SAMPLES=32
USER_REVIEW_SAMPLE_STRATEGY=spread
SUBSET_STRATEGY=hybrid
BASE_MODEL_PATH="Qwen/Qwen2.5-7B-Instruct"
VISION_MODEL_PATH="Qwen/Qwen2.5-VL-7B-Instruct"

## 1. Review stage 1: extract user interests from individual review text
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_interest_max_tokens 256 \
  --vllm_max_num_seqs 256 \
  --vllm_batch_size 256 \
  --save_step 200

## 2. Review stage 2: image-based interest extraction
## TripAdvisor currently has no review images in review.csv, so this stage can be skipped.
# python main-small.py \
#   --dataset "$DATASET" \
#   --get_review_vision_stage \
#   --user_top_pct "$USER_TOP_PCT" \
#   --subset_strategy "$SUBSET_STRATEGY" \
#   --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
#   --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
#   --api_type local \
#   --vision_download_workers 64 \
#   --vision_download_timeout 30 \
#   --vision_image_cache_dir "output/$DATASET/vision_image_cache" \
#   --vllm_max_images_per_prompt 4 \
#   --vision_infer_backend vllm \
#   --vllm_vision_model_path "$VISION_MODEL_PATH" \
#   --vllm_gpu_memory_utilization 0.85 \
#   --vllm_max_model_len 4096 \
#   --vllm_interest_max_tokens 512 \
#   --vllm_max_num_seqs 256 \
#   --vllm_vision_batch_size 64

## 3. Review stage 3: summarize multiple single-review interests into final interest points
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_summary_max_tokens 2048 \
  --vllm_max_num_seqs 256 \
  --vllm_batch_size 256 \
  --save_step 100

## 4. Combine: merge interest files and split final interest points
python main-small.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --combine
