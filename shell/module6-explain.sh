#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module6/explain"
MODULE6_ROOT="$ROOT_DIR/code/module6"
LLAMA_FACTORY_DIR="$MODULE6_ROOT/LLaMA-Factory"

cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"
ANALYSIS_PYTHON_BIN="${ANALYSIS_PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$SCRIPT_DIR/data/$DATASET/${DATASET}_top10.txt}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-2}"
TARGET_KINDS="${TARGET_KINDS:-history_only user_interest item_feature joint}"
PROMPT_TYPE="${PROMPT_TYPE:-specialized}"
NUM_GENERATIONS="${NUM_GENERATIONS:-5}"

INTEREST_SELECTOR="${INTEREST_SELECTOR:-embedding_llm}"
SELECTED_INTEREST_TOPK="${SELECTED_INTEREST_TOPK:-2}"
EMBEDDING_CANDIDATE_POOL="${EMBEDDING_CANDIDATE_POOL:-5}"
EMBEDDING_MODEL_PATH="${EMBEDDING_MODEL_PATH:-}"
EMBEDDING_DEVICE="${EMBEDDING_DEVICE:-cpu}"
SELECTED_INTEREST_MIN_SCORE="${SELECTED_INTEREST_MIN_SCORE:-0.0}"
MAX_USER_INTEREST_CHARS="${MAX_USER_INTEREST_CHARS:-1024}"
MAX_ITEM_FEATURE_CHARS="${MAX_ITEM_FEATURE_CHARS:-1024}"
MAX_HISTORY_ITEMS="${MAX_HISTORY_ITEMS:-8}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS="${VLLM_MAX_NUM_SEQS:-256}"
VLLM_MAX_NEW_TOKENS="${VLLM_MAX_NEW_TOKENS:-2048}"
VLLM_BATCH_SIZE="${VLLM_BATCH_SIZE:-256}"
SELECTOR_VLLM_MODEL_PATH="${SELECTOR_VLLM_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
SELECTOR_VLLM_MAX_NEW_TOKENS="${SELECTOR_VLLM_MAX_NEW_TOKENS:-64}"
SELECTOR_VLLM_BATCH_SIZE="${SELECTOR_VLLM_BATCH_SIZE:-256}"

MODEL_ROOT="${MODEL_ROOT:-$LLAMA_FACTORY_DIR/models/explain_agent}"
EXPLAIN_OUTPUT_ROOT="${EXPLAIN_OUTPUT_ROOT:-$SCRIPT_DIR/outputs/$DATASET}"
EXPLAIN_OUTPUT_NAME="${EXPLAIN_OUTPUT_NAME:-ours}"
STAGES="${STAGES:-prepare-routing explain merge analyze}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module6-explain.sh" \
  DATASET USER_TOP_PCT RECOMMENDED_ITEM_TOPK \
  SELECTED_INTEREST_TOPK EMBEDDING_CANDIDATE_POOL \
  NUM_GENERATIONS MAX_HISTORY_ITEMS MAX_USER_INTEREST_CHARS \
  MAX_ITEM_FEATURE_CHARS TAG EXPLAIN_OUTPUT_NAME; then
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
TAG="${TAG:-${USER_TOP_PCT_TAG}+top${RECOMMENDED_ITEM_TOPK}}"
MODULE6_EXPLAIN_ANALYSIS_DIR="${MODULE6_EXPLAIN_ANALYSIS_DIR:-$EXPLAIN_OUTPUT_ROOT/$TAG/$EXPLAIN_OUTPUT_NAME/analysis}"

stage_efficiency_init "$MODULE6_EXPLAIN_ANALYSIS_DIR" "module6-explain"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "tag" "$TAG"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "target_kinds" "$TARGET_KINDS"
stage_efficiency_add_metadata "prompt_type" "$PROMPT_TYPE"
stage_efficiency_add_metadata "num_generations" "$NUM_GENERATIONS"
stage_efficiency_add_metadata "explain_output_root" "$EXPLAIN_OUTPUT_ROOT"
stage_efficiency_add_metadata "explain_output_name" "$EXPLAIN_OUTPUT_NAME"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"


target_kind_dirname() {
  case "$1" in
    history_only|history-only) printf '%s' "history-only" ;;
    user_interest) printf '%s' "user-interest" ;;
    item_feature) printf '%s' "item-feature" ;;
    joint) printf '%s' "user-interest-and-item-feature" ;;
    *)
      echo "unsupported TARGET_KIND: $1" >&2
      exit 1
      ;;
  esac
}


main_script_for_kind() {
  case "$1" in
    history_only|history-only) printf '%s' "$SCRIPT_DIR/main_history-only.py" ;;
    user_interest) printf '%s' "$SCRIPT_DIR/main_user-interest.py" ;;
    item_feature) printf '%s' "$SCRIPT_DIR/main_item-feature.py" ;;
    joint) printf '%s' "$SCRIPT_DIR/main_user-interest-and-item-feature.py" ;;
    *)
      echo "unsupported TARGET_KIND: $1" >&2
      exit 1
      ;;
  esac
}


require_dir() {
  local path="$1"
  if [[ ! -d "$path" ]]; then
    echo "required directory not found: $path" >&2
    exit 1
  fi
}


count_allowed_pairs() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo 0
    return 0
  fi
  local lines
  lines=$(wc -l < "$path")
  if [[ "$lines" -le 1 ]]; then
    echo 0
    return 0
  fi
  echo $((lines - 1))
}


contains_stage() {
  local stage="$1"
  [[ " $STAGES " == *" $stage "* ]]
}


run_stage() {
  local stage_name="$1"
  shift
  echo
  echo "==================== ${stage_name} ===================="
  echo "dataset=${DATASET}"
  echo "target_kinds=${TARGET_KINDS}"
  echo "tag=${TAG}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_explain_for_kind() {
  local target_kind="$1"
  local target_dirname
  target_dirname="$(target_kind_dirname "$target_kind")"

  local main_script
  main_script="$(main_script_for_kind "$target_kind")"

  local merged_model_dir="${MODEL_ROOT}/${target_dirname}/${DATASET}/${TAG}/merged"
  local final_output_dir="${EXPLAIN_OUTPUT_ROOT}/${TAG}/${EXPLAIN_OUTPUT_NAME}"
  local temp_root_dir="${final_output_dir}/tmp"
  local temp_output_dir="${temp_root_dir}/${target_dirname}"
  local routing_dir="${final_output_dir}/routing"
  local allowed_pairs_file="${routing_dir}/${target_kind}_pairs.csv"
  local allowed_pair_count
  allowed_pair_count="$(count_allowed_pairs "$allowed_pairs_file")"
  if [[ "$allowed_pair_count" -eq 0 ]]; then
    rm -rf "$temp_output_dir"
    echo "[Skip] ${target_kind}: no routed samples in ${allowed_pairs_file}"
    return 0
  fi
  require_dir "$merged_model_dir"
  mkdir -p "$final_output_dir"
  mkdir -p "$temp_root_dir"
  rm -rf "$temp_output_dir"
  echo "[Routing] ${target_kind}: allowed_pairs=${allowed_pair_count}"

  local common_args=(
    --dataset "$DATASET"
    --user_top_pct "$USER_TOP_PCT"
    --subset_strategy "$SUBSET_STRATEGY"
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK"
    --recommendation_file "$RECOMMENDATION_FILE"
    --prompt_type "$PROMPT_TYPE"
    --num_generations "$NUM_GENERATIONS"
    --text_infer_backend vllm
    --vllm_model_path "$merged_model_dir"
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION"
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN"
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS"
    --vllm_max_new_tokens "$VLLM_MAX_NEW_TOKENS"
    --vllm_batch_size "$VLLM_BATCH_SIZE"
    --output_dir "$temp_output_dir"
    --allowed_pairs_file "$allowed_pairs_file"
  )
  if [[ -n "$MAX_HISTORY_ITEMS" ]]; then
    common_args+=(--max_history_items "$MAX_HISTORY_ITEMS")
  fi

  case "$target_kind" in
    history_only|history-only)
      run_stage "explain:${target_kind}" \
        "$PYTHON_BIN" "$main_script" \
        "${common_args[@]}"
      ;;
    item_feature)
      run_stage "explain:${target_kind}" \
        "$PYTHON_BIN" "$main_script" \
        "${common_args[@]}" \
        --max_item_feature_chars "$MAX_ITEM_FEATURE_CHARS"
      ;;
    user_interest)
      run_stage "explain:${target_kind}" \
        "$PYTHON_BIN" "$main_script" \
        "${common_args[@]}" \
        --interest_selector "$INTEREST_SELECTOR" \
        --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
        --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
        --embedding_model_path "$EMBEDDING_MODEL_PATH" \
        --selected_interest_min_score "$SELECTED_INTEREST_MIN_SCORE" \
        --max_user_interest_chars "$MAX_USER_INTEREST_CHARS" \
        --selector_vllm_model_path "$SELECTOR_VLLM_MODEL_PATH" \
        --selector_vllm_max_new_tokens "$SELECTOR_VLLM_MAX_NEW_TOKENS" \
        --selector_vllm_batch_size "$SELECTOR_VLLM_BATCH_SIZE"
      ;;
    joint)
      run_stage "explain:${target_kind}" \
        "$PYTHON_BIN" "$main_script" \
        "${common_args[@]}" \
        --interest_selector "$INTEREST_SELECTOR" \
        --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
        --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
        --embedding_model_path "$EMBEDDING_MODEL_PATH" \
        --embedding_device "$EMBEDDING_DEVICE" \
        --selected_interest_min_score "$SELECTED_INTEREST_MIN_SCORE" \
        --max_user_interest_chars "$MAX_USER_INTEREST_CHARS" \
        --max_item_feature_chars "$MAX_ITEM_FEATURE_CHARS" \
        --selector_vllm_model_path "$SELECTOR_VLLM_MODEL_PATH" \
        --selector_vllm_max_new_tokens "$SELECTOR_VLLM_MAX_NEW_TOKENS" \
        --selector_vllm_batch_size "$SELECTOR_VLLM_BATCH_SIZE"
      ;;
  esac

  echo "[Saved] ${target_kind} outputs in ${temp_output_dir}"
}


echo "module6 explain pipeline start"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "user_top_pct=$USER_TOP_PCT"
echo "recommended_item_topk=$RECOMMENDED_ITEM_TOPK"
echo "target_kinds=$TARGET_KINDS"
echo "tag=$TAG"
echo "model_root=$MODEL_ROOT"
echo "explain_output_root=$EXPLAIN_OUTPUT_ROOT"
echo "explain_output_name=$EXPLAIN_OUTPUT_NAME"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "interest_selector=$INTEREST_SELECTOR"
echo "selector_vllm_model_path=$SELECTOR_VLLM_MODEL_PATH"
echo "max_history_items=${MAX_HISTORY_ITEMS:-<script-default>}"
echo "stages=$STAGES"

require_dir "$SCRIPT_DIR"
require_dir "$LLAMA_FACTORY_DIR"
require_dir "$MODEL_ROOT"

if contains_stage "prepare-routing"; then
  run_stage "prepare-routing" \
    env \
      DATASET="$DATASET" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      TAG="$TAG" \
      ROUTING_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$TAG/$EXPLAIN_OUTPUT_NAME/routing" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/prepare_explain_routing.py"
fi

if contains_stage "explain"; then
  read -r -a target_kinds_args <<< "$TARGET_KINDS"
  for target_kind in "${target_kinds_args[@]}"; do
    run_explain_for_kind "$target_kind"
  done
fi

if contains_stage "merge"; then
  run_stage "merge-explain" \
    env \
      DATASET="$DATASET" \
      TAG="$TAG" \
      EXPLAIN_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$TAG/$EXPLAIN_OUTPUT_NAME" \
      EXPLAIN_TMP_ROOT="$EXPLAIN_OUTPUT_ROOT/$TAG/$EXPLAIN_OUTPUT_NAME/tmp" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/merge_explain_outputs.py"
fi

if contains_stage "analyze"; then
  run_stage "explain-analysis" \
    env \
      DATASET="$DATASET" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      TAG="$TAG" \
      ANALYZE_MODE="explain" \
      EXPLAIN_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$TAG/$EXPLAIN_OUTPUT_NAME" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/analyze_generation_outputs.py"
fi

echo
stage_efficiency_finish "completed"
echo "module6 explain pipeline completed successfully"
