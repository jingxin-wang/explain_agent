#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module6/explain"
MODULE6_ROOT="$ROOT_DIR/code/module6"
EXPLAIN_DIR="$SCRIPT_DIR"

cd "$EXPLAIN_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"
ANALYSIS_PYTHON_BIN="${ANALYSIS_PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
REC_MODEL="${REC_MODEL:-sasrec}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-5}"
INTEREST_SELECTOR="${INTEREST_SELECTOR:-embedding_llm}"
SELECTED_INTEREST_TOPK="${SELECTED_INTEREST_TOPK:-}"
EMBEDDING_CANDIDATE_POOL="${EMBEDDING_CANDIDATE_POOL:-}"
EMBEDDING_MODEL_PATH="${EMBEDDING_MODEL_PATH:-}"
EMBEDDING_DEVICE="${EMBEDDING_DEVICE:-cuda}"
SELECTED_INTEREST_MIN_SCORE="${SELECTED_INTEREST_MIN_SCORE:-0.0}"

TEACHER_MODEL_PATH="${TEACHER_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
SELECTOR_TEACHER_MODEL_PATH="${SELECTOR_TEACHER_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS_PSEUDO_GOLD="${VLLM_MAX_NUM_SEQS_PSEUDO_GOLD:-64}"
VLLM_MAX_NEW_TOKENS_PSEUDO_GOLD="${VLLM_MAX_NEW_TOKENS_PSEUDO_GOLD:-2048}"
VLLM_BATCH_SIZE_PSEUDO_GOLD="${VLLM_BATCH_SIZE_PSEUDO_GOLD:-256}"
SELECTOR_VLLM_MAX_NEW_TOKENS="${SELECTOR_VLLM_MAX_NEW_TOKENS:-64}"
SELECTOR_VLLM_BATCH_SIZE="${SELECTOR_VLLM_BATCH_SIZE:-64}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module6-pseudo-gold.sh" \
  DATASET REC_MODEL USER_TOP_PCT RECOMMENDED_ITEM_TOPK \
  SELECTED_INTEREST_TOPK EMBEDDING_CANDIDATE_POOL TAG; then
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


resolve_interest_selector_defaults() {
  local dataset_name="$1"
  local dataset_selected_interest_topk=""
  local dataset_embedding_candidate_pool=""

  case "$dataset_name" in
    Industrial_and_Scientific)
      dataset_selected_interest_topk="2"
      dataset_embedding_candidate_pool="5"
      ;;
  esac

  if [[ -z "$SELECTED_INTEREST_TOPK" ]]; then
    SELECTED_INTEREST_TOPK="${dataset_selected_interest_topk:-2}"
  fi
  if [[ -z "$EMBEDDING_CANDIDATE_POOL" ]]; then
    EMBEDDING_CANDIDATE_POOL="${dataset_embedding_candidate_pool:-5}"
  fi
}


require_dir() {
  local path="$1"
  if [[ ! -d "$path" ]]; then
    echo "required directory not found: $path" >&2
    exit 1
  fi
}


run_stage() {
  local stage_name="$1"
  shift
  echo
  echo "==================== ${stage_name} ===================="
  echo "dataset=${DATASET}"
  echo "rec_model=${REC_MODEL}"
  echo "tag=${TAG}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


resolve_interest_selector_defaults "$DATASET"
USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"
TAG="${TAG:-top${RECOMMENDED_ITEM_TOPK}}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$EXPLAIN_DIR/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
PSEUDO_GOLD_OUTPUT_DIR="${PSEUDO_GOLD_OUTPUT_DIR:-$EXPLAIN_DIR/outputs/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL/pseudo-gold}"
PSEUDO_GOLD_OUTPUT_FILE="${PSEUDO_GOLD_OUTPUT_FILE:-pseudo_gold_joint_gen.csv}"
PSEUDO_GOLD_PROMPT_OUTPUT_FILE="${PSEUDO_GOLD_PROMPT_OUTPUT_FILE:-pseudo_gold_joint_gen_prompts.csv}"
MODULE6_PSEUDO_GOLD_ANALYSIS_DIR="${MODULE6_PSEUDO_GOLD_ANALYSIS_DIR:-$PSEUDO_GOLD_OUTPUT_DIR/analysis}"

stage_efficiency_init "$MODULE6_PSEUDO_GOLD_ANALYSIS_DIR" "module6-pseudo-gold"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "tag" "$TAG"
stage_efficiency_add_metadata "interest_selector" "$INTEREST_SELECTOR"
stage_efficiency_add_metadata "selected_interest_topk" "$SELECTED_INTEREST_TOPK"
stage_efficiency_add_metadata "embedding_candidate_pool" "$EMBEDDING_CANDIDATE_POOL"
stage_efficiency_add_metadata "pseudo_gold_output_dir" "$PSEUDO_GOLD_OUTPUT_DIR"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"

echo "module6 pseudo-gold pipeline start"
echo "module6_root=$MODULE6_ROOT"
echo "python=$PYTHON_BIN"
echo "analysis_python=$ANALYSIS_PYTHON_BIN"
echo "dataset=$DATASET"
echo "rec_model=$REC_MODEL"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "user_top_pct=$USER_TOP_PCT"
echo "recommended_item_topk=$RECOMMENDED_ITEM_TOPK"
echo "interest_selector=$INTEREST_SELECTOR"
echo "selected_interest_topk=$SELECTED_INTEREST_TOPK"
echo "embedding_candidate_pool=$EMBEDDING_CANDIDATE_POOL"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "teacher_model=$TEACHER_MODEL_PATH"
echo "selector_teacher_model=$SELECTOR_TEACHER_MODEL_PATH"

require_dir "$EXPLAIN_DIR"

run_stage "pseudo-gold" \
  "$PYTHON_BIN" "$EXPLAIN_DIR/generate_pseudo_gold.py" \
    --dataset "$DATASET" \
    --user_top_pct "$USER_TOP_PCT" \
    --subset_strategy "$SUBSET_STRATEGY" \
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
    --recommendation_file "$RECOMMENDATION_FILE" \
    --text_infer_backend vllm \
    --interest_selector "$INTEREST_SELECTOR" \
    --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
    --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
    --embedding_model_path "$EMBEDDING_MODEL_PATH" \
    --embedding_device "$EMBEDDING_DEVICE" \
    --selected_interest_min_score "$SELECTED_INTEREST_MIN_SCORE" \
    --vllm_model_path "$TEACHER_MODEL_PATH" \
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS_PSEUDO_GOLD" \
    --vllm_max_new_tokens "$VLLM_MAX_NEW_TOKENS_PSEUDO_GOLD" \
    --vllm_batch_size "$VLLM_BATCH_SIZE_PSEUDO_GOLD" \
    --selector_vllm_model_path "$SELECTOR_TEACHER_MODEL_PATH" \
    --selector_vllm_max_new_tokens "$SELECTOR_VLLM_MAX_NEW_TOKENS" \
    --selector_vllm_batch_size "$SELECTOR_VLLM_BATCH_SIZE" \
    --output_dir "$PSEUDO_GOLD_OUTPUT_DIR" \
    --output_file "$PSEUDO_GOLD_OUTPUT_FILE" \
    --prompt_output_file "$PSEUDO_GOLD_PROMPT_OUTPUT_FILE"

run_stage "pseudo-gold-analysis" \
  env \
    DATASET="$DATASET" \
    REC_MODEL="$REC_MODEL" \
    USER_TOP_PCT="$USER_TOP_PCT" \
    RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
    TAG="$TAG" \
    ANALYZE_MODE="gold" \
    GOLD_OUTPUT_DIR="$PSEUDO_GOLD_OUTPUT_DIR" \
    "$ANALYSIS_PYTHON_BIN" "$EXPLAIN_DIR/analyze_generation_outputs.py"

echo
stage_efficiency_finish "completed"
echo "module6 pseudo-gold pipeline completed successfully"
