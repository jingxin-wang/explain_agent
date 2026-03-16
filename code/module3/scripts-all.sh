#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"
ANALYSIS_PYTHON_BIN="${ANALYSIS_PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
BASE_MODEL_PATH="${BASE_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
VISION_MODEL_PATH="${VISION_MODEL_PATH:-Qwen/Qwen2.5-VL-7B-Instruct}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-2}"
ITEM_REVIEW_MAX_SAMPLES="${ITEM_REVIEW_MAX_SAMPLES:-64}"
ITEM_REVIEW_SAMPLE_STRATEGY="${ITEM_REVIEW_SAMPLE_STRATEGY:-spread}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS="${VLLM_MAX_NUM_SEQS:-256}"
VLLM_BATCH_SIZE="${VLLM_BATCH_SIZE:-256}"
VLLM_VISION_BATCH_SIZE="${VLLM_VISION_BATCH_SIZE:-256}"
VLLM_MAX_IMAGES_PER_PROMPT="${VLLM_MAX_IMAGES_PER_PROMPT:-4}"

VLLM_FEATURE_MAX_TOKENS_TEXT="${VLLM_FEATURE_MAX_TOKENS_TEXT:-256}"
VLLM_FEATURE_MAX_TOKENS_REVIEW_VISION="${VLLM_FEATURE_MAX_TOKENS_REVIEW_VISION:-512}"
VLLM_FEATURE_MAX_TOKENS_IMAGE_VISION="${VLLM_FEATURE_MAX_TOKENS_IMAGE_VISION:-1024}"
VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE="${VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE:-2048}"
VLLM_SUMMARY_MAX_TOKENS="${VLLM_SUMMARY_MAX_TOKENS:-2048}"

VISION_DOWNLOAD_WORKERS="${VISION_DOWNLOAD_WORKERS:-64}"
VISION_DOWNLOAD_TIMEOUT="${VISION_DOWNLOAD_TIMEOUT:-30}"
VISION_IMAGE_CACHE_DIR="${VISION_IMAGE_CACHE_DIR:-$SCRIPT_DIR/output/$DATASET/vision_image_cache}"

REVIEW_BASE_SAVE_STEP="${REVIEW_BASE_SAVE_STEP:-400}"
IMAGE_VISION_SAVE_STEP="${IMAGE_VISION_SAVE_STEP:-400}"
ATTRIBUTE_SAVE_STEP="${ATTRIBUTE_SAVE_STEP:-400}"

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
  echo
  echo "==================== post-analysis ===================="
  DATASET="$DATASET" USER_TOP_PCT="$USER_TOP_PCT" RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
    "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/analyze_review_base_empty_rate.py"
}

echo "module3 all stages start"
echo "script_dir=$SCRIPT_DIR"
echo "python=$PYTHON_BIN"
echo "analysis_python=$ANALYSIS_PYTHON_BIN"
echo "dataset=$DATASET"
echo "base_model=$BASE_MODEL_PATH"
echo "vision_model=$VISION_MODEL_PATH"
echo "vision_image_cache_dir=$VISION_IMAGE_CACHE_DIR"

run_stage "review-base" \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_TEXT" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_batch_size "$VLLM_BATCH_SIZE" \
  --save_step "$REVIEW_BASE_SAVE_STEP"

run_stage "review-vision" \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --vision_download_workers "$VISION_DOWNLOAD_WORKERS" \
  --vision_download_timeout "$VISION_DOWNLOAD_TIMEOUT" \
  --vision_image_cache_dir "$VISION_IMAGE_CACHE_DIR" \
  --vllm_max_images_per_prompt "$VLLM_MAX_IMAGES_PER_PROMPT" \
  --api_type local \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_REVIEW_VISION" \
  --vllm_vision_batch_size "$VLLM_VISION_BATCH_SIZE"

run_stage "review-finalize" \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
  --vllm_batch_size "$VLLM_BATCH_SIZE"

run_stage "image-vision" \
  --dataset "$DATASET" \
  --get_image_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --vision_download_workers "$VISION_DOWNLOAD_WORKERS" \
  --vision_download_timeout "$VISION_DOWNLOAD_TIMEOUT" \
  --vision_image_cache_dir "$VISION_IMAGE_CACHE_DIR" \
  --api_type local \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_max_images_per_prompt "$VLLM_MAX_IMAGES_PER_PROMPT" \
  --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_IMAGE_VISION" \
  --vllm_vision_batch_size "$VLLM_VISION_BATCH_SIZE" \
  --save_step "$IMAGE_VISION_SAVE_STEP"

run_stage "image-finalize" \
  --dataset "$DATASET" \
  --get_image_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
  --vllm_batch_size "$VLLM_BATCH_SIZE"

run_stage "attribute" \
  --dataset "$DATASET" \
  --feature_types attribute \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
  --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
  --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
  --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE" \
  --vllm_batch_size "$VLLM_BATCH_SIZE" \
  --save_step "$ATTRIBUTE_SAVE_STEP"

run_stage "combine" \
  --dataset "$DATASET" \
  --combine \
  --combine_types review image attribute \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK"

run_post_analysis

echo
echo "module3 all stages completed successfully"
