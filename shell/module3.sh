#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module3"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"
ANALYSIS_PYTHON_BIN="${ANALYSIS_PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
REC_MODEL="${REC_MODEL:-sasrec}"
BASE_MODEL_PATH="${BASE_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
VISION_MODEL_PATH="${VISION_MODEL_PATH:-Qwen/Qwen2.5-VL-7B-Instruct}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-2}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$SCRIPT_DIR/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
ITEM_REVIEW_MAX_SAMPLES="${ITEM_REVIEW_MAX_SAMPLES:-64}"
ITEM_REVIEW_SAMPLE_STRATEGY="${ITEM_REVIEW_SAMPLE_STRATEGY:-spread}"
STAGES="${STAGES:-review-base review-vision review-finalize image-vision image-finalize attribute combine analyze}"
ITEM_REVIEW_START_IDX="${ITEM_REVIEW_START_IDX:-0}"
ITEM_IMAGE_START_IDX="${ITEM_IMAGE_START_IDX:-0}"
ITEM_ATTRIBUTE_START_IDX="${ITEM_ATTRIBUTE_START_IDX:-0}"
AUTO_RESUME="${AUTO_RESUME:-1}"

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

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module3.sh" \
  DATASET USER_TOP_PCT RECOMMENDED_ITEM_TOPK ITEM_REVIEW_MAX_SAMPLES \
  REVIEW_BASE_SAVE_STEP IMAGE_VISION_SAVE_STEP ATTRIBUTE_SAVE_STEP; then
  exit 0
fi

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"


format_user_top_pct() {
  local value="$1"
  if [[ "$value" =~ ^[0-9]+$ ]]; then
    printf '%s.0' "$value"
    return 0
  fi
  printf '%s' "$value"
}


USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"
MODULE3_OUTPUT_DIR="${MODULE3_OUTPUT_DIR:-$SCRIPT_DIR/output/$DATASET/$USER_TOP_PCT_TAG/top${RECOMMENDED_ITEM_TOPK}/$REC_MODEL}"
MODULE3_TMP_DIR="$MODULE3_OUTPUT_DIR/tmp"
MODULE3_ANALYSIS_DIR="${MODULE3_ANALYSIS_DIR:-$MODULE3_OUTPUT_DIR/analysis}"

stage_efficiency_init "$MODULE3_ANALYSIS_DIR" "module3"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "subset_strategy" "$SUBSET_STRATEGY"
stage_efficiency_add_metadata "item_review_max_samples" "$ITEM_REVIEW_MAX_SAMPLES"
stage_efficiency_add_metadata "output_dir" "$MODULE3_OUTPUT_DIR"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"


contains_stage() {
  local stage="$1"
  [[ " $STAGES " == *" $stage "* ]]
}


detect_resume_end_from_prefix() {
  local prefix="$1"
  local suffix="$2"
  local dir base file name start end current
  dir="$(dirname "$prefix")"
  base="$(basename "$prefix")"

  if [[ ! -d "$dir" ]]; then
    echo 0
    return 0
  fi

  declare -A chunk_end=()
  shopt -s nullglob
  for file in "$dir"/"${base}"_*.${suffix}; do
    name="$(basename "$file")"
    if [[ "$name" =~ ^${base}_([0-9]+)_([0-9]+)\.${suffix}$ ]]; then
      start="${BASH_REMATCH[1]}"
      end="${BASH_REMATCH[2]}"
      if [[ -z "${chunk_end[$start]+x}" || "$end" -gt "${chunk_end[$start]}" ]]; then
        chunk_end["$start"]="$end"
      fi
    fi
  done
  shopt -u nullglob

  current=1
  while [[ -n "${chunk_end[$current]+x}" ]]; do
    current=$((chunk_end[$current] + 1))
  done
  echo $((current - 1))
}


resolve_resume_start_idx() {
  local manual_idx="$1"
  local prefix="$2"
  if [[ "$AUTO_RESUME" != "1" || "$manual_idx" -gt 0 ]]; then
    echo "$manual_idx"
    return 0
  fi
  detect_resume_end_from_prefix "$prefix" "csv"
}


is_chained_stage_complete() {
  local manual_idx="$1"
  local input_prefix="$2"
  local output_prefix="$3"
  if [[ "$AUTO_RESUME" != "1" || "$manual_idx" -gt 0 ]]; then
    echo 0
    return 0
  fi

  local input_end output_end
  input_end="$(detect_resume_end_from_prefix "$input_prefix" "csv")"
  output_end="$(detect_resume_end_from_prefix "$output_prefix" "csv")"
  if [[ "$input_end" -gt 0 && "$output_end" -ge "$input_end" ]]; then
    echo 1
    return 0
  fi
  echo 0
}

run_stage() {
  local stage_name="$1"
  shift
  echo
  echo "==================== ${stage_name} ===================="
  echo "dataset=${DATASET}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run \
    "$stage_name" \
    "$PYTHON_BIN" main-small.py \
    --recommendation_file "$RECOMMENDATION_FILE" \
    --review_feature_save_path_prefix "$MODULE3_OUTPUT_DIR/review_feature" \
    --image_feature_save_path_prefix "$MODULE3_OUTPUT_DIR/image_feature" \
    --review_base_mid_save_path_prefix "$MODULE3_TMP_DIR/review_base_mid" \
    --review_vision_mid_save_path_prefix "$MODULE3_TMP_DIR/review_vision_mid" \
    --image_vision_mid_save_path_prefix "$MODULE3_TMP_DIR/image_vision_mid" \
    --text_attribute_feature_save_path "$MODULE3_OUTPUT_DIR/text_attribute_feature.csv" \
    --num_attribute_feature_save_path "$MODULE3_OUTPUT_DIR/num_attribute_feature.csv" \
    "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}

run_post_analysis() {
  echo
  echo "==================== post-analysis ===================="
  echo "dataset=${DATASET}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "post-analysis" \
    env DATASET="$DATASET" USER_TOP_PCT="$USER_TOP_PCT" RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" REC_MODEL="$REC_MODEL" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/analyze_review_base_empty_rate.py"
  echo "finished post-analysis at $(date '+%F %T')"
}

echo "module3 all stages start"
echo "script_dir=$SCRIPT_DIR"
echo "python=$PYTHON_BIN"
echo "analysis_python=$ANALYSIS_PYTHON_BIN"
echo "dataset=$DATASET"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "stages=$STAGES"
echo "item_review_start_idx=$ITEM_REVIEW_START_IDX"
echo "item_image_start_idx=$ITEM_IMAGE_START_IDX"
echo "item_attribute_start_idx=$ITEM_ATTRIBUTE_START_IDX"
echo "auto_resume=$AUTO_RESUME"
echo "base_model=$BASE_MODEL_PATH"
echo "vision_model=$VISION_MODEL_PATH"
echo "vision_image_cache_dir=$VISION_IMAGE_CACHE_DIR"
echo "recommendation_file=$RECOMMENDATION_FILE"

if contains_stage "review-base"; then
  stage_item_review_start_idx="$(resolve_resume_start_idx "$ITEM_REVIEW_START_IDX" "$MODULE3_TMP_DIR/review_base_mid")"
  echo "[Resume] review-base item_review_start_idx=$stage_item_review_start_idx"
  run_stage "review-base" \
    --dataset "$DATASET" \
    --get_review_base_stage \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
    --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
    --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
    --item_review_start_idx "$stage_item_review_start_idx" \
    --api_type local \
    --text_infer_backend vllm \
    --vllm_model_path "$BASE_MODEL_PATH" \
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
    --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_TEXT" \
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
    --vllm_batch_size "$VLLM_BATCH_SIZE" \
    --save_step "$REVIEW_BASE_SAVE_STEP"
fi

if contains_stage "review-vision"; then
  stage_review_vision_complete="$(
    is_chained_stage_complete \
      "$ITEM_REVIEW_START_IDX" \
      "$MODULE3_TMP_DIR/review_base_mid" \
      "$MODULE3_TMP_DIR/review_vision_mid"
  )"
  if [[ "$stage_review_vision_complete" == "1" ]]; then
    echo "[Resume] review-vision already complete, skip"
  else
    stage_item_review_start_idx="$(resolve_resume_start_idx "$ITEM_REVIEW_START_IDX" "$MODULE3_TMP_DIR/review_vision_mid")"
    echo "[Resume] review-vision item_review_start_idx=$stage_item_review_start_idx"
    run_stage "review-vision" \
      --dataset "$DATASET" \
      --get_review_vision_stage \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
      --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
      --item_review_start_idx "$stage_item_review_start_idx" \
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
  fi
fi

if contains_stage "review-finalize"; then
  stage_review_finalize_complete="$(
    is_chained_stage_complete \
      "$ITEM_REVIEW_START_IDX" \
      "$MODULE3_TMP_DIR/review_vision_mid" \
      "$MODULE3_OUTPUT_DIR/review_feature"
  )"
  if [[ "$stage_review_finalize_complete" == "1" ]]; then
    echo "[Resume] review-finalize already complete, skip"
  else
    stage_item_review_start_idx="$(resolve_resume_start_idx "$ITEM_REVIEW_START_IDX" "$MODULE3_OUTPUT_DIR/review_feature")"
    echo "[Resume] review-finalize item_review_start_idx=$stage_item_review_start_idx"
    run_stage "review-finalize" \
      --dataset "$DATASET" \
      --get_review_finalize_stage \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
      --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
      --item_review_start_idx "$stage_item_review_start_idx" \
      --api_type local \
      --text_infer_backend vllm \
      --vllm_model_path "$BASE_MODEL_PATH" \
      --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
      --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
      --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
      --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
      --vllm_batch_size "$VLLM_BATCH_SIZE"
  fi
fi

if contains_stage "image-vision"; then
  stage_item_image_start_idx="$(resolve_resume_start_idx "$ITEM_IMAGE_START_IDX" "$MODULE3_TMP_DIR/image_vision_mid")"
  echo "[Resume] image-vision item_image_start_idx=$stage_item_image_start_idx"
  run_stage "image-vision" \
    --dataset "$DATASET" \
    --get_image_vision_stage \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
    --item_image_start_idx "$stage_item_image_start_idx" \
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
fi

if contains_stage "image-finalize"; then
  stage_image_finalize_complete="$(
    is_chained_stage_complete \
      "$ITEM_IMAGE_START_IDX" \
      "$MODULE3_TMP_DIR/image_vision_mid" \
      "$MODULE3_OUTPUT_DIR/image_feature"
  )"
  if [[ "$stage_image_finalize_complete" == "1" ]]; then
    echo "[Resume] image-finalize already complete, skip"
  else
    stage_item_image_start_idx="$(resolve_resume_start_idx "$ITEM_IMAGE_START_IDX" "$MODULE3_OUTPUT_DIR/image_feature")"
    echo "[Resume] image-finalize item_image_start_idx=$stage_item_image_start_idx"
    run_stage "image-finalize" \
      --dataset "$DATASET" \
      --get_image_finalize_stage \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --item_image_start_idx "$stage_item_image_start_idx" \
      --api_type local \
      --text_infer_backend vllm \
      --vllm_model_path "$BASE_MODEL_PATH" \
      --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
      --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
      --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
      --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
      --vllm_batch_size "$VLLM_BATCH_SIZE"
  fi
fi

if contains_stage "attribute"; then
  stage_item_attribute_start_idx="$(resolve_resume_start_idx "$ITEM_ATTRIBUTE_START_IDX" "$MODULE3_OUTPUT_DIR/text_attribute_feature")"
  echo "[Resume] attribute item_attribute_start_idx=$stage_item_attribute_start_idx"
  run_stage "attribute" \
    --dataset "$DATASET" \
    --feature_types attribute \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
    --item_attribute_start_idx "$stage_item_attribute_start_idx" \
    --api_type local \
    --text_infer_backend vllm \
    --vllm_model_path "$BASE_MODEL_PATH" \
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
    --vllm_feature_max_tokens "$VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE" \
    --vllm_batch_size "$VLLM_BATCH_SIZE" \
    --save_step "$ATTRIBUTE_SAVE_STEP"
fi

if contains_stage "combine"; then
  echo "[Resume] combine item_review_start_idx=$ITEM_REVIEW_START_IDX item_image_start_idx=$ITEM_IMAGE_START_IDX"
  run_stage "combine" \
    --dataset "$DATASET" \
    --combine \
    --combine_types review image attribute \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
    --item_review_start_idx "$ITEM_REVIEW_START_IDX" \
    --item_image_start_idx "$ITEM_IMAGE_START_IDX"
fi

if contains_stage "analyze"; then
  run_post_analysis
fi

echo
stage_efficiency_finish "completed"
echo "module3 all stages completed successfully"
