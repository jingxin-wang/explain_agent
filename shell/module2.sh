#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module2"
cd "$SCRIPT_DIR"

# ===================== Global Config =====================
PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
USER_REVIEW_MAX_SAMPLES="${USER_REVIEW_MAX_SAMPLES:-64}"
USER_REVIEW_SAMPLE_STRATEGY="${USER_REVIEW_SAMPLE_STRATEGY:-spread}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
STAGES="${STAGES:-review-base review-vision review-finalize combine analyze}"
REVIEW_START_IDX="${REVIEW_START_IDX:-0}"
USER_INTEREST_START_IDX="${USER_INTEREST_START_IDX:-0}"
AUTO_RESUME="${AUTO_RESUME:-1}"

BASE_MODEL_PATH="${BASE_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
VISION_MODEL_PATH="${VISION_MODEL_PATH:-Qwen/Qwen2.5-VL-7B-Instruct}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS="${VLLM_MAX_NUM_SEQS:-256}"
VLLM_BATCH_SIZE="${VLLM_BATCH_SIZE:-256}"
VLLM_VISION_BATCH_SIZE="${VLLM_VISION_BATCH_SIZE:-128}"
VLLM_MAX_IMAGES_PER_PROMPT="${VLLM_MAX_IMAGES_PER_PROMPT:-4}"

VLLM_INTEREST_MAX_TOKENS_TEXT="${VLLM_INTEREST_MAX_TOKENS_TEXT:-256}"
VLLM_INTEREST_MAX_TOKENS_VISION="${VLLM_INTEREST_MAX_TOKENS_VISION:-512}"
VLLM_SUMMARY_MAX_TOKENS="${VLLM_SUMMARY_MAX_TOKENS:-2048}"

VISION_DOWNLOAD_WORKERS="${VISION_DOWNLOAD_WORKERS:-64}"
VISION_DOWNLOAD_TIMEOUT="${VISION_DOWNLOAD_TIMEOUT:-30}"
VISION_IMAGE_CACHE_DIR="${VISION_IMAGE_CACHE_DIR:-$SCRIPT_DIR/output/$DATASET/vision_image_cache}"

BASE_SAVE_STEP="${BASE_SAVE_STEP:-200}"
FINALIZE_SAVE_STEP="${FINALIZE_SAVE_STEP:-200}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module2.sh" \
  DATASET USER_TOP_PCT USER_REVIEW_MAX_SAMPLES BASE_SAVE_STEP FINALIZE_SAVE_STEP; then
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
MODULE2_OUTPUT_DIR="$SCRIPT_DIR/output/$DATASET/$USER_TOP_PCT_TAG"
MODULE2_TMP_DIR="$MODULE2_OUTPUT_DIR/tmp"
MODULE2_ANALYSIS_DIR="${MODULE2_ANALYSIS_DIR:-$MODULE2_OUTPUT_DIR/analysis}"

stage_efficiency_init "$MODULE2_ANALYSIS_DIR" "module2"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "subset_strategy" "$SUBSET_STRATEGY"
stage_efficiency_add_metadata "user_review_max_samples" "$USER_REVIEW_MAX_SAMPLES"
stage_efficiency_add_metadata "output_dir" "$MODULE2_OUTPUT_DIR"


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


resolve_review_start_idx_for_stage() {
  local stage="$1"
  local manual_idx="$REVIEW_START_IDX"
  local prefix end_idx
  if [[ "$AUTO_RESUME" != "1" || "$manual_idx" -gt 0 ]]; then
    echo "$manual_idx"
    return 0
  fi

  case "$stage" in
    review-base)
      prefix="$MODULE2_TMP_DIR/review_base_mid"
      ;;
    review-vision)
      prefix="$MODULE2_TMP_DIR/review_vision_mid"
      ;;
    review-finalize)
      prefix="$MODULE2_OUTPUT_DIR/review_interest"
      ;;
    *)
      echo "$manual_idx"
      return 0
      ;;
  esac

  end_idx="$(detect_resume_end_from_prefix "$prefix" "csv")"
  echo "$end_idx"
}


resolve_user_interest_start_idx() {
  if [[ "$AUTO_RESUME" != "1" || "$USER_INTEREST_START_IDX" -gt 0 ]]; then
    echo "$USER_INTEREST_START_IDX"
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
    --review_base_mid_save_path_prefix "$MODULE2_TMP_DIR/review_base_mid" \
    --review_vision_mid_save_path_prefix "$MODULE2_TMP_DIR/review_vision_mid" \
    --review_interest_save_path_prefix "$MODULE2_OUTPUT_DIR/review_interest" \
    --user_interest_save_path_prefix "$MODULE2_OUTPUT_DIR/user_interest" \
    "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_post_analysis() {
  local analysis_dir="$MODULE2_ANALYSIS_DIR"
  mkdir -p "$analysis_dir"
  echo
  echo "==================== post-analysis ===================="
  echo "dataset=${DATASET}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "post-analysis" \
    "$PYTHON_BIN" "$SCRIPT_DIR/analyze_review_base_empty_rate.py"
  echo "finished post-analysis at $(date '+%F %T')"
}


echo "module2 all stages start"
echo "script_dir=$SCRIPT_DIR"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "stages=$STAGES"
echo "review_start_idx=$REVIEW_START_IDX"
echo "user_interest_start_idx=$USER_INTEREST_START_IDX"
echo "auto_resume=$AUTO_RESUME"
echo "base_model=$BASE_MODEL_PATH"
echo "vision_model=$VISION_MODEL_PATH"
echo "vision_image_cache_dir=$VISION_IMAGE_CACHE_DIR"

# 1. review stage 1: extract user interests from single review text
if contains_stage "review-base"; then
  stage_review_start_idx="$(resolve_review_start_idx_for_stage "review-base")"
  echo "[Resume] review-base start_idx=$stage_review_start_idx"
  run_stage "review-base" \
    --dataset "$DATASET" \
    --get_review_base_stage \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
    --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
    --review_start_idx "$stage_review_start_idx" \
    --api_type local \
    --text_infer_backend vllm \
    --vllm_model_path "$BASE_MODEL_PATH" \
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
    --vllm_interest_max_tokens "$VLLM_INTEREST_MAX_TOKENS_TEXT" \
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
    --vllm_batch_size "$VLLM_BATCH_SIZE" \
    --save_step "$BASE_SAVE_STEP"
fi

# 2. review stage 2: augment user interests with review images
if contains_stage "review-vision"; then
  stage_review_vision_complete="$(
    is_chained_stage_complete \
      "$REVIEW_START_IDX" \
      "$MODULE2_TMP_DIR/review_base_mid" \
      "$MODULE2_TMP_DIR/review_vision_mid"
  )"
  if [[ "$stage_review_vision_complete" == "1" ]]; then
    echo "[Resume] review-vision already complete, skip"
  else
    stage_review_start_idx="$(resolve_review_start_idx_for_stage "review-vision")"
    echo "[Resume] review-vision start_idx=$stage_review_start_idx"
    run_stage "review-vision" \
      --dataset "$DATASET" \
      --get_review_vision_stage \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
      --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
      --review_start_idx "$stage_review_start_idx" \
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
  fi
fi

# 3. review stage 3: summarize multiple single-review interests
if contains_stage "review-finalize"; then
  stage_review_finalize_complete="$(
    is_chained_stage_complete \
      "$REVIEW_START_IDX" \
      "$MODULE2_TMP_DIR/review_vision_mid" \
      "$MODULE2_OUTPUT_DIR/review_interest"
  )"
  if [[ "$stage_review_finalize_complete" == "1" ]]; then
    echo "[Resume] review-finalize already complete, skip"
  else
    stage_review_start_idx="$(resolve_review_start_idx_for_stage "review-finalize")"
    echo "[Resume] review-finalize start_idx=$stage_review_start_idx"
    run_stage "review-finalize" \
      --dataset "$DATASET" \
      --get_review_finalize_stage \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
      --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
      --review_start_idx "$stage_review_start_idx" \
      --api_type local \
      --text_infer_backend vllm \
      --vllm_model_path "$BASE_MODEL_PATH" \
      --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
      --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
      --vllm_summary_max_tokens "$VLLM_SUMMARY_MAX_TOKENS" \
      --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
      --vllm_batch_size "$VLLM_BATCH_SIZE" \
      --save_step "$FINALIZE_SAVE_STEP"
  fi
fi

# 4. combine: merge interest point files and split final outputs
if contains_stage "combine"; then
  stage_user_interest_start_idx="$(resolve_user_interest_start_idx)"
  echo "[Resume] combine user_interest_start_idx=$stage_user_interest_start_idx"
  run_stage "combine" \
    --dataset "$DATASET" \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --user_interest_start_idx "$stage_user_interest_start_idx" \
    --combine
fi

export SCRIPT_DIR
export DATASET
export USER_TOP_PCT
if contains_stage "analyze"; then
  run_post_analysis
fi

echo
stage_efficiency_finish "completed"
echo "module2 all stages completed successfully"
