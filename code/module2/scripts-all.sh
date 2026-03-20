#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ===================== Global Config =====================
PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
USER_REVIEW_MAX_SAMPLES="${USER_REVIEW_MAX_SAMPLES:-64}"
USER_REVIEW_SAMPLE_STRATEGY="${USER_REVIEW_SAMPLE_STRATEGY:-spread}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"

BASE_MODEL_PATH="${BASE_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
VISION_MODEL_PATH="${VISION_MODEL_PATH:-Qwen/Qwen2.5-VL-7B-Instruct}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS="${VLLM_MAX_NUM_SEQS:-256}"
VLLM_BATCH_SIZE="${VLLM_BATCH_SIZE:-256}"
VLLM_VISION_BATCH_SIZE="${VLLM_VISION_BATCH_SIZE:-64}"
VLLM_MAX_IMAGES_PER_PROMPT="${VLLM_MAX_IMAGES_PER_PROMPT:-4}"

VLLM_INTEREST_MAX_TOKENS_TEXT="${VLLM_INTEREST_MAX_TOKENS_TEXT:-256}"
VLLM_INTEREST_MAX_TOKENS_VISION="${VLLM_INTEREST_MAX_TOKENS_VISION:-512}"
VLLM_SUMMARY_MAX_TOKENS="${VLLM_SUMMARY_MAX_TOKENS:-2048}"

VISION_DOWNLOAD_WORKERS="${VISION_DOWNLOAD_WORKERS:-64}"
VISION_DOWNLOAD_TIMEOUT="${VISION_DOWNLOAD_TIMEOUT:-30}"
VISION_IMAGE_CACHE_DIR="${VISION_IMAGE_CACHE_DIR:-$SCRIPT_DIR/output/$DATASET/vision_image_cache}"

BASE_SAVE_STEP="${BASE_SAVE_STEP:-200}"
FINALIZE_SAVE_STEP="${FINALIZE_SAVE_STEP:-200}"


format_user_top_pct() {
  local value="$1"
  if [[ "$value" =~ ^[0-9]+$ ]]; then
    printf '%s.0' "$value"
    return 0
  fi
  printf '%s' "$value"
}


USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"


run_stage() {
  local stage_name="$1"
  shift
  echo
  echo "==================== ${stage_name} ===================="
  echo "dataset=${DATASET}"
  echo "time=$(date '+%F %T')"
  "$PYTHON_BIN" main-small.py "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_post_analysis() {
  local analysis_dir="$SCRIPT_DIR/output/$DATASET/$USER_TOP_PCT_TAG/analysis"
  echo
  echo "==================== post-analysis ===================="
  echo "analysis_dir=$analysis_dir"
  mkdir -p "$analysis_dir"
  "$PYTHON_BIN" "$SCRIPT_DIR/analyze_review_base_empty_rate.py"
}


echo "module2 all stages start"
echo "script_dir=$SCRIPT_DIR"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
echo "base_model=$BASE_MODEL_PATH"
echo "vision_model=$VISION_MODEL_PATH"
echo "vision_image_cache_dir=$VISION_IMAGE_CACHE_DIR"

# 1. review stage 1: extract user interests from single review text
run_stage "review-base" \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_interest_max_tokens "$VLLM_INTEREST_MAX_TOKENS_TEXT" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_batch_size "$VLLM_BATCH_SIZE" \
  --save_step "$BASE_SAVE_STEP"

# 2. review stage 2: augment user interests with review images
run_stage "review-vision" \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --vision_download_workers "$VISION_DOWNLOAD_WORKERS" \
  --vision_download_timeout "$VISION_DOWNLOAD_TIMEOUT" \
  --vision_image_cache_dir "$VISION_IMAGE_CACHE_DIR" \
  --vllm_max_images_per_prompt "$VLLM_MAX_IMAGES_PER_PROMPT" \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_interest_max_tokens "$VLLM_INTEREST_MAX_TOKENS_VISION" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_vision_batch_size "$VLLM_VISION_BATCH_SIZE"

# 3. review stage 3: summarize multiple single-review interests
run_stage "review-finalize" \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_batch_size "$VLLM_BATCH_SIZE" \
  --save_step "$FINALIZE_SAVE_STEP"

# 4. combine: merge interest point files and split final outputs
run_stage "combine" \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --combine

export SCRIPT_DIR
export DATASET
export USER_TOP_PCT
run_post_analysis

echo
echo "module2 all stages completed successfully"
