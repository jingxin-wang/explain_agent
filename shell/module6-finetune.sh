#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module6/explain"
MODULE6_ROOT="$ROOT_DIR/code/module6"
EXPLAIN_DIR="$SCRIPT_DIR"
LLAMA_FACTORY_DIR="$MODULE6_ROOT/LLaMA-Factory"

cd "$EXPLAIN_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"
LLAMAFACTORY_BIN="${LLAMAFACTORY_BIN:-llamafactory-cli}"
ANALYSIS_PYTHON_BIN="${ANALYSIS_PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
REC_MODEL="${REC_MODEL:-sasrec}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
SUBSET_STRATEGY="${SUBSET_STRATEGY:-hybrid}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-5}"
TARGET_KINDS="${TARGET_KINDS:-history_only user_interest item_feature joint}"
SFT_PROMPT_STYLE="${SFT_PROMPT_STYLE:-specialized}"
INTEREST_SELECTOR="${INTEREST_SELECTOR:-embedding_llm}"
SELECTED_INTEREST_TOPK="${SELECTED_INTEREST_TOPK:-}"
EMBEDDING_CANDIDATE_POOL="${EMBEDDING_CANDIDATE_POOL:-}"
EMBEDDING_MODEL_PATH="${EMBEDDING_MODEL_PATH:-}"
EMBEDDING_DEVICE="${EMBEDDING_DEVICE:-cuda}"
SELECTED_INTEREST_MIN_SCORE="${SELECTED_INTEREST_MIN_SCORE:-0.0}"
MAX_USER_INTEREST_CHARS="${MAX_USER_INTEREST_CHARS:-1024}"

TEACHER_MODEL_PATH="${TEACHER_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
SELECTOR_TEACHER_MODEL_PATH="${SELECTOR_TEACHER_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
BASE_MODEL_PATH="${BASE_MODEL_PATH:-meta-llama/Meta-Llama-3.1-8B-Instruct}"

VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS_SFT="${VLLM_MAX_NUM_SEQS_SFT:-128}"
VLLM_MAX_NEW_TOKENS_SFT="${VLLM_MAX_NEW_TOKENS_SFT:-2048}"
LLM_BATCH_SIZE_SFT="${LLM_BATCH_SIZE_SFT:-256}"
SELECTOR_VLLM_MAX_NEW_TOKENS="${SELECTOR_VLLM_MAX_NEW_TOKENS:-64}"
SELECTOR_VLLM_BATCH_SIZE="${SELECTOR_VLLM_BATCH_SIZE:-64}"

RUN_EXPORT="${RUN_EXPORT:-1}"
STAGES="${STAGES:-build-sft-data finetune}"
EXPORT_SIZE="${EXPORT_SIZE:-5}"
EXPORT_DEVICE="${EXPORT_DEVICE:-cpu}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module6-finetune.sh" \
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


resolve_interest_selector_defaults "$DATASET"
USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"
TAG="${TAG:-top${RECOMMENDED_ITEM_TOPK}}"
RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$EXPLAIN_DIR/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
SFT_OUTPUT_DIR="${SFT_OUTPUT_DIR:-$LLAMA_FACTORY_DIR/data/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL}"
MODULE6_FINETUNE_ANALYSIS_DIR="${MODULE6_FINETUNE_ANALYSIS_DIR:-$SFT_OUTPUT_DIR/analysis}"

stage_efficiency_init "$MODULE6_FINETUNE_ANALYSIS_DIR" "module6-finetune"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "tag" "$TAG"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "interest_selector" "$INTEREST_SELECTOR"
stage_efficiency_add_metadata "selected_interest_topk" "$SELECTED_INTEREST_TOPK"
stage_efficiency_add_metadata "embedding_candidate_pool" "$EMBEDDING_CANDIDATE_POOL"
stage_efficiency_add_metadata "sft_output_dir" "$SFT_OUTPUT_DIR"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"


dataset_slug() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]'
}


percent_tag() {
  local value="$1"
  printf '%s' "$value" | tr '.' 'p'
}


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
  slug="$(dataset_slug "$DATASET")"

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
      echo "[skip-empty] target_kind=$target_kind dataset_file=$dataset_file" >&2
    fi
  done

  printf '%s\n' "${available[@]}"
}


resolve_default_train_yaml() {
  local dataset_name="$1"
  local target_kind="$2"
  local rec_model="$3"
  local user_top_pct_tag="$4"
  local topk="$5"
  local slug
  slug="$(dataset_slug "$dataset_name")"

  local simple_prefix="$target_kind"
  case "$target_kind" in
    history_only|history-only) simple_prefix="history_only" ;;
    user_interest) simple_prefix="user_interest" ;;
    item_feature) simple_prefix="item_feature" ;;
    joint) simple_prefix="user_interest_and_item_feature" ;;
  esac

  local candidates=(
    "$LLAMA_FACTORY_DIR/examples/train_lora/${slug}_${user_top_pct_tag}_top${topk}_${rec_model}_${simple_prefix}.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/${simple_prefix}_${slug}_${rec_model}_${user_top_pct_tag}_top${topk}.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/${simple_prefix}_${slug}_${user_top_pct_tag}_top${topk}.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${simple_prefix}_${slug}_${rec_model}_${user_top_pct_tag}_top${topk}_lora_sft.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${simple_prefix}_${slug}_${user_top_pct_tag}_top${topk}_lora_sft.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${slug}_${rec_model}_${user_top_pct_tag}_top${topk}_lora_sft.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${slug}_${user_top_pct_tag}_top${topk}_lora_sft.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${simple_prefix}_${slug}_${user_top_pct_tag}_lora_sft.yaml"
    "$LLAMA_FACTORY_DIR/examples/train_lora/explain_agent_${simple_prefix}_${slug}_lora_sft.yaml"
  )

  local candidate
  for candidate in "${candidates[@]}"; do
    if [[ -f "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done

  return 1
}


run_stage() {
  local stage_name="$1"
  shift
  echo
  echo "==================== ${stage_name} ===================="
  echo "dataset=${DATASET}"
  echo "rec_model=${REC_MODEL}"
  echo "target_kinds=${TARGET_KINDS}"
  echo "tag=${TAG}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_build_sft_data() {
  local target_kinds_args=()
  read -r -a target_kinds_args <<< "$TARGET_KINDS"

  run_stage "build-sft-data" \
    "$PYTHON_BIN" "$EXPLAIN_DIR/build_explain_sft_data.py" \
      --dataset "$DATASET" \
      --target_kinds "${target_kinds_args[@]}" \
      --user_top_pct "$USER_TOP_PCT" \
      --subset_strategy "$SUBSET_STRATEGY" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --recommendation_file "$RECOMMENDATION_FILE" \
      --text_infer_backend vllm \
      --sft_prompt_style "$SFT_PROMPT_STYLE" \
      --interest_selector "$INTEREST_SELECTOR" \
      --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
      --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
      --embedding_model_path "$EMBEDDING_MODEL_PATH" \
      --embedding_device "$EMBEDDING_DEVICE" \
      --selected_interest_min_score "$SELECTED_INTEREST_MIN_SCORE" \
      --max_user_interest_chars "$MAX_USER_INTEREST_CHARS" \
      --vllm_model_path "$TEACHER_MODEL_PATH" \
      --selector_vllm_model_path "$SELECTOR_TEACHER_MODEL_PATH" \
      --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
      --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
      --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS_SFT" \
      --vllm_max_new_tokens "$VLLM_MAX_NEW_TOKENS_SFT" \
      --selector_vllm_max_new_tokens "$SELECTOR_VLLM_MAX_NEW_TOKENS" \
      --selector_vllm_batch_size "$SELECTOR_VLLM_BATCH_SIZE" \
      --llm_batch_size "$LLM_BATCH_SIZE_SFT" \
      --output_dir "$SFT_OUTPUT_DIR"

  run_stage "post-analysis" \
    env \
      DATASET="$DATASET" \
      REC_MODEL="$REC_MODEL" \
      USER_TOP_PCT="$USER_TOP_PCT" \
      RECOMMENDED_ITEM_TOPK="$RECOMMENDED_ITEM_TOPK" \
      SFT_OUTPUT_DIR="$SFT_OUTPUT_DIR" \
      "$ANALYSIS_PYTHON_BIN" "$EXPLAIN_DIR/analyze_sft_data.py"

  mapfile -t target_kinds_args < <(resolve_available_target_kinds "${target_kinds_args[@]}")
  if [[ "${#target_kinds_args[@]}" -eq 0 ]]; then
    echo "[build-sft-data] no non-empty target kinds found under $SFT_OUTPUT_DIR"
    return 0
  fi

  ensure_llamafactory_configs "${target_kinds_args[@]}"
}


ensure_llamafactory_configs() {
  local target_kinds_args=("$@")

  run_stage "ensure-llamafactory-configs" \
    "$PYTHON_BIN" "$EXPLAIN_DIR/ensure_llamafactory_sft_configs.py" \
      --llama_factory_dir "$LLAMA_FACTORY_DIR" \
      --dataset "$DATASET" \
      --rec_model "$REC_MODEL" \
      --user_top_pct "$USER_TOP_PCT_TAG" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --tag "$TAG" \
      --base_model_path "$BASE_MODEL_PATH" \
      --target_kinds "${target_kinds_args[@]}"
}


run_finetune() {
  local target_kinds_args=()
  read -r -a target_kinds_args <<< "$TARGET_KINDS"
  mapfile -t target_kinds_args < <(resolve_available_target_kinds "${target_kinds_args[@]}")

  if [[ "${#target_kinds_args[@]}" -eq 0 ]]; then
    echo "[finetune] no non-empty target kinds found under $SFT_OUTPUT_DIR"
    return 0
  fi

  local user_top_pct_tag
  user_top_pct_tag="$(percent_tag "$USER_TOP_PCT_TAG")"

  ensure_llamafactory_configs "${target_kinds_args[@]}"

  local target_kind
  for target_kind in "${target_kinds_args[@]}"; do
    local target_dirname
    target_dirname="$(target_kind_dirname "$target_kind")"

    local default_lora_output_dir
    default_lora_output_dir="$LLAMA_FACTORY_DIR/models/explain_agent/$target_dirname/$DATASET/$REC_MODEL/$USER_TOP_PCT_TAG/$TAG/lora"

    local default_merged_output_dir
    default_merged_output_dir="$LLAMA_FACTORY_DIR/models/explain_agent/$target_dirname/$DATASET/$REC_MODEL/$USER_TOP_PCT_TAG/$TAG/merged"

    local lora_output_dir="${LORA_OUTPUT_DIR:-$default_lora_output_dir}"
    local merged_output_dir="${MERGED_OUTPUT_DIR:-$default_merged_output_dir}"

    local train_yaml="${TRAIN_YAML:-}"
    if [[ -z "$train_yaml" ]]; then
      if ! train_yaml="$(resolve_default_train_yaml "$DATASET" "$target_kind" "$REC_MODEL" "$user_top_pct_tag" "$RECOMMENDED_ITEM_TOPK")"; then
        echo "cannot find a default train yaml for DATASET=$DATASET TARGET_KIND=$target_kind USER_TOP_PCT=$USER_TOP_PCT RECOMMENDED_ITEM_TOPK=$RECOMMENDED_ITEM_TOPK" >&2
        echo "please set TRAIN_YAML explicitly, or add the yaml for this target kind." >&2
        exit 1
      fi
    fi

    run_stage "finetune:${target_kind}" \
      env USE_TF=0 "$LLAMAFACTORY_BIN" train "$train_yaml"

    if [[ "$RUN_EXPORT" == "1" ]]; then
      run_stage "export-merged:${target_kind}" \
        env USE_TF=0 "$LLAMAFACTORY_BIN" export \
          --model_name_or_path "$BASE_MODEL_PATH" \
          --adapter_name_or_path "$lora_output_dir" \
          --template llama3 \
          --trust_remote_code true \
          --export_dir "$merged_output_dir" \
          --export_size "$EXPORT_SIZE" \
          --export_device "$EXPORT_DEVICE" \
          --export_legacy_format false
    fi
  done
}


echo "module6 staged pipeline start"
echo "module6_root=$MODULE6_ROOT"
echo "python=$PYTHON_BIN"
echo "llamafactory=$LLAMAFACTORY_BIN"
echo "analysis_python=$ANALYSIS_PYTHON_BIN"
echo "dataset=$DATASET"
echo "rec_model=$REC_MODEL"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "user_top_pct=$USER_TOP_PCT"
echo "recommended_item_topk=$RECOMMENDED_ITEM_TOPK"
echo "target_kinds=$TARGET_KINDS"
echo "interest_selector=$INTEREST_SELECTOR"
echo "selected_interest_topk=$SELECTED_INTEREST_TOPK"
echo "embedding_candidate_pool=$EMBEDDING_CANDIDATE_POOL"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "teacher_model=$TEACHER_MODEL_PATH"
echo "selector_teacher_model=$SELECTOR_TEACHER_MODEL_PATH"
echo "base_model=$BASE_MODEL_PATH"
echo "stages=$STAGES"

require_dir "$EXPLAIN_DIR"
require_dir "$LLAMA_FACTORY_DIR"

for stage in $STAGES; do
  case "$stage" in
    build-sft-data)
      run_build_sft_data
      ;;
    finetune)
      run_finetune
      ;;
    *)
      echo "unsupported stage: $stage" >&2
      exit 1
      ;;
  esac
done

echo
stage_efficiency_finish "completed"
echo "module6 staged pipeline completed successfully"
