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
REC_MODEL="${REC_MODEL:-sasrec}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-5}"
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

MODEL_ROOT="${MODEL_ROOT:-$LLAMA_FACTORY_DIR/models}"
BASE_MODEL_PATH="${BASE_MODEL_PATH:-}"
HISTORY_ONLY_MODEL_PATH="${HISTORY_ONLY_MODEL_PATH:-}"
USER_INTEREST_MODEL_PATH="${USER_INTEREST_MODEL_PATH:-}"
ITEM_FEATURE_MODEL_PATH="${ITEM_FEATURE_MODEL_PATH:-}"
JOINT_MODEL_PATH="${JOINT_MODEL_PATH:-}"
EXPLAIN_OUTPUT_ROOT="${EXPLAIN_OUTPUT_ROOT:-}"
EXPLAIN_OUTPUT_NAME="${EXPLAIN_OUTPUT_NAME:-ours}"
STAGES="${STAGES:-prepare-routing explain merge analyze}"
USE_ROUTING="${USE_ROUTING:-1}"
SELECTION_MODE="${SELECTION_MODE:-simple}"
CONTEXT_FILTER_MODE="${CONTEXT_FILTER_MODE:-all}"
MOE_CANDIDATE_KINDS="${MOE_CANDIDATE_KINDS:-history_only item_feature joint}"
MOE_JUDGE_MODEL_PATH="${MOE_JUDGE_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
MOE_JUDGE_MAX_NEW_TOKENS="${MOE_JUDGE_MAX_NEW_TOKENS:-96}"
MOE_JUDGE_BATCH_SIZE="${MOE_JUDGE_BATCH_SIZE:-256}"
SELECTOR_MODEL_DIR="${SELECTOR_MODEL_DIR:-}"
SELECTOR_TOPK="${SELECTOR_TOPK:-1}"
SELECTOR_CONFIDENCE_THRESHOLD="${SELECTOR_CONFIDENCE_THRESHOLD:-}"
SELECTOR_HIGH_CONF_TOPK="${SELECTOR_HIGH_CONF_TOPK:-1}"
SELECTOR_LOW_CONF_TOPK="${SELECTOR_LOW_CONF_TOPK:-2}"
ROUTER_LLM_MODEL_PATH="${ROUTER_LLM_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
ROUTER_LLM_MAX_NEW_TOKENS="${ROUTER_LLM_MAX_NEW_TOKENS:-96}"
ROUTER_LLM_BATCH_SIZE="${ROUTER_LLM_BATCH_SIZE:-256}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module6-explain.sh" \
  DATASET USER_TOP_PCT RECOMMENDED_ITEM_TOPK \
  SELECTED_INTEREST_TOPK EMBEDDING_CANDIDATE_POOL \
  NUM_GENERATIONS MAX_HISTORY_ITEMS MAX_USER_INTEREST_CHARS \
  MAX_ITEM_FEATURE_CHARS TAG; then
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


normalize_selection_mode() {
  case "$1" in
    ""|route|simple) printf '%s' "simple" ;;
    llm|llm_router) printf '%s' "llm" ;;
    *)
      echo "unsupported SELECTION_MODE: $1 (supported: simple, llm)" >&2
      exit 1
      ;;
  esac
}


normalize_context_filter_mode() {
  case "$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')" in
    ""|all|none) printf '%s' "all" ;;
    both|full|full_context|has_full_context|all_used) printf '%s' "has_full_context" ;;
    has_user_interest|user_interest) printf '%s' "has_user_interest" ;;
    has_item_feature|item_feature) printf '%s' "has_item_feature" ;;
    *)
      echo "unsupported CONTEXT_FILTER_MODE: $1 (supported: all, has_user_interest, has_item_feature, has_full_context)" >&2
      exit 1
      ;;
  esac
}


USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"
TAG="${TAG:-top${RECOMMENDED_ITEM_TOPK}}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$SCRIPT_DIR/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
EXPLAIN_OUTPUT_ROOT="${EXPLAIN_OUTPUT_ROOT:-$SCRIPT_DIR/outputs/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL}"
MODULE6_EXPLAIN_ANALYSIS_DIR="${MODULE6_EXPLAIN_ANALYSIS_DIR:-$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/analysis}"
SFT_OUTPUT_DIR="${SFT_OUTPUT_DIR:-$LLAMA_FACTORY_DIR/data/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL}"
GOLD_PROMPT_FILE="${GOLD_PROMPT_FILE:-$EXPLAIN_OUTPUT_ROOT/pseudo-gold/pseudo_gold_joint_gen_prompts.csv}"

SELECTION_MODE="$(normalize_selection_mode "$SELECTION_MODE")"
CONTEXT_FILTER_MODE="$(normalize_context_filter_mode "$CONTEXT_FILTER_MODE")"

stage_efficiency_init "$MODULE6_EXPLAIN_ANALYSIS_DIR" "module6-explain"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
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
stage_efficiency_add_metadata "base_model_path" "$BASE_MODEL_PATH"
stage_efficiency_add_metadata "use_routing" "$USE_ROUTING"
stage_efficiency_add_metadata "selection_mode" "$SELECTION_MODE"
stage_efficiency_add_metadata "context_filter_mode" "$CONTEXT_FILTER_MODE"
stage_efficiency_add_metadata "moe_candidate_kinds" "$MOE_CANDIDATE_KINDS"
stage_efficiency_add_metadata "selector_model_dir" "$SELECTOR_MODEL_DIR"
stage_efficiency_add_metadata "selector_topk" "$SELECTOR_TOPK"
stage_efficiency_add_metadata "selector_confidence_threshold" "$SELECTOR_CONFIDENCE_THRESHOLD"
stage_efficiency_add_metadata "selector_high_conf_topk" "$SELECTOR_HIGH_CONF_TOPK"
stage_efficiency_add_metadata "selector_low_conf_topk" "$SELECTOR_LOW_CONF_TOPK"
stage_efficiency_add_metadata "router_llm_model_path" "$ROUTER_LLM_MODEL_PATH"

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


target_kind_dataset_file() {
  local target_kind="$1"
  local slug
  slug="$(printf '%s' "$DATASET" | tr '[:upper:]' '[:lower:]')"

  case "$target_kind" in
    history_only|history-only) printf '%s' "$SFT_OUTPUT_DIR/history-only.json" ;;
    user_interest) printf '%s' "$SFT_OUTPUT_DIR/user-interest.json" ;;
    item_feature) printf '%s' "$SFT_OUTPUT_DIR/item-feature.json" ;;
    joint) printf '%s' "$SFT_OUTPUT_DIR/user-interest-and-item-feature.json" ;;
    *)
      echo "unsupported TARGET_KIND: $target_kind" >&2
      exit 1
      ;;
  esac
}


json_file_has_samples() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    return 1
  fi
  if [[ ! -s "$path" ]]; then
    return 1
  fi

  local first_non_ws
  first_non_ws="$(tr -d '[:space:]' < "$path" | cut -c1-2)"
  [[ "$first_non_ws" != "[]" ]]
}


resolve_available_target_kinds() {
  local requested_args=("$@")
  local available=()
  local target_kind
  for target_kind in "${requested_args[@]}"; do
    local dataset_file
    dataset_file="$(target_kind_dataset_file "$target_kind")"
    if json_file_has_samples "$dataset_file"; then
      available+=("$target_kind")
    else
      echo "[skip-empty] explain target_kind=$target_kind dataset_file=$dataset_file" >&2
    fi
  done

  printf '%s\n' "${available[@]}"
}


resolve_text_model_path_for_kind() {
  local target_kind="$1"
  case "$target_kind" in
    history_only|history-only)
      if [[ -n "$HISTORY_ONLY_MODEL_PATH" ]]; then
        printf '%s' "$HISTORY_ONLY_MODEL_PATH"
        return 0
      fi
      ;;
    user_interest)
      if [[ -n "$USER_INTEREST_MODEL_PATH" ]]; then
        printf '%s' "$USER_INTEREST_MODEL_PATH"
        return 0
      fi
      ;;
    item_feature)
      if [[ -n "$ITEM_FEATURE_MODEL_PATH" ]]; then
        printf '%s' "$ITEM_FEATURE_MODEL_PATH"
        return 0
      fi
      ;;
    joint)
      if [[ -n "$JOINT_MODEL_PATH" ]]; then
        printf '%s' "$JOINT_MODEL_PATH"
        return 0
      fi
      ;;
  esac

  if [[ -n "$BASE_MODEL_PATH" ]]; then
    printf '%s' "$BASE_MODEL_PATH"
    return 0
  fi

  local target_dirname
  target_dirname="$(target_kind_dirname "$target_kind")"
  printf '%s' "${MODEL_ROOT}/${DATASET}/${USER_TOP_PCT_TAG}/${TAG}/${REC_MODEL}/${target_dirname}/merged"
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


build_context_filtered_pairs_file() {
  local base_pairs_file="${1:-}"
  if [[ "$CONTEXT_FILTER_MODE" == "all" ]]; then
    printf '%s' "$base_pairs_file"
    return 0
  fi

  local final_output_dir="${EXPLAIN_OUTPUT_ROOT}/${EXPLAIN_OUTPUT_NAME}"
  local filter_dir="${final_output_dir}/filters"
  local filter_pairs_file="${filter_dir}/${CONTEXT_FILTER_MODE}_pairs.csv"
  local filter_args=()

  mkdir -p "$filter_dir"
  if [[ -n "$base_pairs_file" ]]; then
    filter_args+=(--base_pairs_file "$base_pairs_file")
  fi
  "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/build_context_filtered_pairs.py" \
    --gold_prompt_file "$GOLD_PROMPT_FILE" \
    --output_pairs_file "$filter_pairs_file" \
    --filter_mode "$CONTEXT_FILTER_MODE" \
    "${filter_args[@]}" >&2

  printf '%s' "$filter_pairs_file"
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

  local text_model_path
  text_model_path="$(resolve_text_model_path_for_kind "$target_kind")"
  local final_output_dir="${EXPLAIN_OUTPUT_ROOT}/${EXPLAIN_OUTPUT_NAME}"
  local temp_root_dir="${final_output_dir}/tmp"
  local temp_output_dir="${temp_root_dir}/${target_dirname}"
  local allowed_pairs_file=""
  if [[ "$SELECTION_MODE" == "llm" ]]; then
    local routing_dir="${final_output_dir}/routing"
    case "$target_kind" in
      history_only|history-only) allowed_pairs_file="${routing_dir}/history_only_pairs.csv" ;;
      user_interest) allowed_pairs_file="${routing_dir}/user_interest_pairs.csv" ;;
      item_feature) allowed_pairs_file="${routing_dir}/item_feature_pairs.csv" ;;
      joint) allowed_pairs_file="${routing_dir}/joint_pairs.csv" ;;
    esac
    allowed_pairs_file="$(build_context_filtered_pairs_file "$allowed_pairs_file")"
    local allowed_pair_count
    allowed_pair_count="$(count_allowed_pairs "$allowed_pairs_file")"
    if [[ "$allowed_pair_count" -eq 0 ]]; then
      rm -rf "$temp_output_dir"
      echo "[Skip] ${target_kind}: no llm-routed samples in ${allowed_pairs_file}"
      return 0
    fi
    echo "[LLM Routing] ${target_kind}: allowed_pairs=${allowed_pair_count}"
  elif [[ "$USE_ROUTING" == "1" ]]; then
    local routing_dir="${final_output_dir}/routing"
    allowed_pairs_file="${routing_dir}/${target_kind}_pairs.csv"
    allowed_pairs_file="$(build_context_filtered_pairs_file "$allowed_pairs_file")"
    local allowed_pair_count
    allowed_pair_count="$(count_allowed_pairs "$allowed_pairs_file")"
    if [[ "$allowed_pair_count" -eq 0 ]]; then
      rm -rf "$temp_output_dir"
      echo "[Skip] ${target_kind}: no routed samples in ${allowed_pairs_file}"
      return 0
    fi
    echo "[Routing] ${target_kind}: allowed_pairs=${allowed_pair_count}"
  elif [[ "$CONTEXT_FILTER_MODE" != "all" ]]; then
    allowed_pairs_file="$(build_context_filtered_pairs_file "")"
    local allowed_pair_count
    allowed_pair_count="$(count_allowed_pairs "$allowed_pairs_file")"
    if [[ "$allowed_pair_count" -eq 0 ]]; then
      rm -rf "$temp_output_dir"
      echo "[Skip] ${target_kind}: no context-filtered samples in ${allowed_pairs_file}"
      return 0
    fi
    echo "[Context Filter] ${target_kind}: allowed_pairs=${allowed_pair_count}"
  else
    echo "[Routing Disabled] ${target_kind}: using all pairs from ${RECOMMENDATION_FILE}"
  fi
  if [[ -z "$BASE_MODEL_PATH" && -z "$HISTORY_ONLY_MODEL_PATH" && -z "$USER_INTEREST_MODEL_PATH" && -z "$ITEM_FEATURE_MODEL_PATH" && -z "$JOINT_MODEL_PATH" ]]; then
    require_dir "$text_model_path"
  fi
  mkdir -p "$final_output_dir"
  mkdir -p "$temp_root_dir"
  rm -rf "$temp_output_dir"
  echo "[Model] ${target_kind}: ${text_model_path}"

  local common_args=(
    --dataset "$DATASET"
    --user_top_pct "$USER_TOP_PCT"
    --subset_strategy "$SUBSET_STRATEGY"
    --recommended_item_topk "$RECOMMENDED_ITEM_TOPK"
    --recommendation_file "$RECOMMENDATION_FILE"
    --prompt_type "$PROMPT_TYPE"
    --num_generations "$NUM_GENERATIONS"
    --text_infer_backend vllm
    --vllm_model_path "$text_model_path"
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION"
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN"
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS"
    --vllm_max_new_tokens "$VLLM_MAX_NEW_TOKENS"
    --vllm_batch_size "$VLLM_BATCH_SIZE"
    --output_dir "$temp_output_dir"
  )
  if [[ -n "$allowed_pairs_file" ]]; then
    common_args+=(--allowed_pairs_file "$allowed_pairs_file")
  fi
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
echo "rec_model=$REC_MODEL"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "user_top_pct=$USER_TOP_PCT"
echo "recommended_item_topk=$RECOMMENDED_ITEM_TOPK"
echo "target_kinds=$TARGET_KINDS"
echo "tag=$TAG"
echo "model_root=$MODEL_ROOT"
echo "base_model_path=${BASE_MODEL_PATH:-<merged-per-kind>}"
echo "history_only_model_path=${HISTORY_ONLY_MODEL_PATH:-<auto>}"
echo "user_interest_model_path=${USER_INTEREST_MODEL_PATH:-<auto>}"
echo "item_feature_model_path=${ITEM_FEATURE_MODEL_PATH:-<auto>}"
echo "joint_model_path=${JOINT_MODEL_PATH:-<auto>}"
echo "explain_output_root=$EXPLAIN_OUTPUT_ROOT"
echo "explain_output_name=$EXPLAIN_OUTPUT_NAME"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "use_routing=$USE_ROUTING"
echo "selection_mode=$SELECTION_MODE"
echo "context_filter_mode=$CONTEXT_FILTER_MODE"
echo "moe_candidate_kinds=$MOE_CANDIDATE_KINDS"
echo "selector_model_dir=${SELECTOR_MODEL_DIR:-<unset>}"
echo "selector_topk=$SELECTOR_TOPK"
echo "selector_confidence_threshold=${SELECTOR_CONFIDENCE_THRESHOLD:-<unset>}"
echo "selector_high_conf_topk=$SELECTOR_HIGH_CONF_TOPK"
echo "selector_low_conf_topk=$SELECTOR_LOW_CONF_TOPK"
echo "router_llm_model_path=$ROUTER_LLM_MODEL_PATH"
echo "interest_selector=$INTEREST_SELECTOR"
echo "selector_vllm_model_path=$SELECTOR_VLLM_MODEL_PATH"
echo "max_history_items=${MAX_HISTORY_ITEMS:-<script-default>}"
echo "stages=$STAGES"

require_dir "$SCRIPT_DIR"
require_dir "$LLAMA_FACTORY_DIR"
if [[ -z "$BASE_MODEL_PATH" && -z "$HISTORY_ONLY_MODEL_PATH" && -z "$USER_INTEREST_MODEL_PATH" && -z "$ITEM_FEATURE_MODEL_PATH" && -z "$JOINT_MODEL_PATH" ]]; then
  require_dir "$MODEL_ROOT"
fi

if [[ "$SELECTION_MODE" == "llm" ]] && contains_stage "prepare-routing"; then
  llm_router_args=(
    --gold_prompt_file "$EXPLAIN_OUTPUT_ROOT/pseudo-gold/pseudo_gold_joint_gen_prompts.csv"
    --routing_output_dir "$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/routing"
    --predictions_csv "$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/routing/selector_predictions.csv"
    --llm_infer_backend vllm
    --vllm_model_path "$ROUTER_LLM_MODEL_PATH"
    --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION"
    --vllm_max_model_len "$VLLM_MAX_MODEL_LEN"
    --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS"
    --vllm_max_new_tokens "$ROUTER_LLM_MAX_NEW_TOKENS"
    --vllm_batch_size "$ROUTER_LLM_BATCH_SIZE"
    --topk "$SELECTOR_TOPK"
    --high_conf_topk "$SELECTOR_HIGH_CONF_TOPK"
    --low_conf_topk "$SELECTOR_LOW_CONF_TOPK"
  )
  if [[ -n "$SELECTOR_CONFIDENCE_THRESHOLD" ]]; then
    llm_router_args+=(--confidence_threshold "$SELECTOR_CONFIDENCE_THRESHOLD")
  fi
  run_stage "prepare-llm-routing" \
    env \
      DATASET="$DATASET" \
      REC_MODEL="$REC_MODEL" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      TAG="$TAG" \
      ROUTING_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/routing" \
      GOLD_PROMPT_FILE="$GOLD_PROMPT_FILE" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/prepare_explain_routing_llm.py" \
        "${llm_router_args[@]}"
elif [[ "$USE_ROUTING" == "1" ]] && contains_stage "prepare-routing"; then
  run_stage "prepare-routing" \
    env \
      DATASET="$DATASET" \
      REC_MODEL="$REC_MODEL" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      TAG="$TAG" \
      ROUTING_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/routing" \
      GOLD_PROMPT_FILE="$GOLD_PROMPT_FILE" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/prepare_explain_routing.py"
elif [[ "$USE_ROUTING" != "1" ]] && contains_stage "prepare-routing"; then
  echo
  echo "[Skip] prepare-routing: USE_ROUTING=$USE_ROUTING"
fi

if contains_stage "explain"; then
  if [[ "$SELECTION_MODE" == "llm" ]]; then
    read -r -a target_kinds_args <<< "$MOE_CANDIDATE_KINDS"
  else
    read -r -a target_kinds_args <<< "$TARGET_KINDS"
  fi
  mapfile -t target_kinds_args < <(resolve_available_target_kinds "${target_kinds_args[@]}")
  if [[ "${#target_kinds_args[@]}" -eq 0 ]]; then
    echo "[explain] no non-empty target kinds found under $SFT_OUTPUT_DIR"
  fi
  for target_kind in "${target_kinds_args[@]}"; do
    run_explain_for_kind "$target_kind"
  done
fi

if contains_stage "merge"; then
  if [[ "$SELECTION_MODE" == "llm" ]]; then
    moe_merge_args=()
    if [[ "$SELECTOR_TOPK" == "1" && -z "$SELECTOR_CONFIDENCE_THRESHOLD" ]]; then
      moe_merge_args+=(--skip_single_candidate_judge)
    fi
    run_stage "select-moe-explain" \
      env \
        DATASET="$DATASET" \
        TAG="$TAG" \
        "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/moe_select_explanations.py" \
        --tmp_root "$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/tmp" \
        --output_dir "$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME" \
        --candidate_kinds "$(printf '%s' "$MOE_CANDIDATE_KINDS" | sed 's/history_only/history-only/g; s/user_interest/user-interest/g; s/item_feature/item-feature/g; s/joint/user-interest-and-item-feature/g')" \
        --llm_infer_backend vllm \
        --vllm_model_path "$MOE_JUDGE_MODEL_PATH" \
        --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
        --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
        --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
        --vllm_max_new_tokens "$MOE_JUDGE_MAX_NEW_TOKENS" \
        --vllm_batch_size "$MOE_JUDGE_BATCH_SIZE" \
        "${moe_merge_args[@]}"
  else
    run_stage "merge-explain" \
      env \
        DATASET="$DATASET" \
        TAG="$TAG" \
        EXPLAIN_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME" \
        EXPLAIN_TMP_ROOT="$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME/tmp" \
        "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/merge_explain_outputs.py"
  fi
fi

if contains_stage "analyze"; then
  run_stage "explain-analysis" \
    env \
      DATASET="$DATASET" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      TAG="$TAG" \
      ANALYZE_MODE="explain" \
      EXPLAIN_OUTPUT_DIR="$EXPLAIN_OUTPUT_ROOT/$EXPLAIN_OUTPUT_NAME" \
      "$ANALYSIS_PYTHON_BIN" "$SCRIPT_DIR/analyze_generation_outputs.py"
fi

echo
stage_efficiency_finish "completed"
echo "module6 explain pipeline completed successfully"
