#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF_PATH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
SCRIPT_DIR="$ROOT_DIR/code/module6/explain"
MODULE6_ROOT="$ROOT_DIR/code/module6"

cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
REC_MODEL="${REC_MODEL:-sasrec}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-5}"
TARGET_KINDS="${TARGET_KINDS:-history_only user_interest item_feature joint}"
EVAL_LAYOUT="${EVAL_LAYOUT:-merged}"
STAGES="${STAGES:-evaluate compare}"

OUT_ROOT="${OUT_ROOT:-}"
EVAL_ROOT="${EVAL_ROOT:-}"
PSEUDO_GOLD_OUTPUT_DIR="${PSEUDO_GOLD_OUTPUT_DIR:-}"
PSEUDO_GOLD_OUTPUT_FILE="${PSEUDO_GOLD_OUTPUT_FILE:-pseudo_gold_joint_gen.csv}"
REFERENCE_COL="${REFERENCE_COL:-pseudo_gold}"

METRIC_GROUPS="${METRIC_GROUPS:-lexical llm semantic other mismatch}"
COMPARE_GROUPS="${COMPARE_GROUPS:-lexical llm semantic other mismatch}"
MODELS_CSV="${MODELS_CSV:-}"
FAST_EVAL="${FAST_EVAL:-1}"

LLM_MODEL_PATH="${LLM_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
LLM_INFER_BACKEND="${LLM_INFER_BACKEND:-vllm}"
VLLM_GPU_MEMORY_UTILIZATION="${VLLM_GPU_MEMORY_UTILIZATION:-0.85}"
VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-4096}"
VLLM_MAX_NUM_SEQS="${VLLM_MAX_NUM_SEQS:-256}"
VLLM_MAX_NEW_TOKENS_LLM="${VLLM_MAX_NEW_TOKENS_LLM:-64}"
LLM_BATCH_SIZE="${LLM_BATCH_SIZE:-256}"

DEVICE="${DEVICE:-cuda:0}"
BART_REPO_PATH="${BART_REPO_PATH:-$SCRIPT_DIR/evaluate/BARTScore}"
BART_CHECKPOINT="${BART_CHECKPOINT:-facebook/bart-large-cnn}"
BERT_LANG="${BERT_LANG:-en}"
BLEURT_CHECKPOINT="${BLEURT_CHECKPOINT:-lucadiliello/BLEURT-20-D12}"
BLEURT_BACKEND="${BLEURT_BACKEND:-pytorch}"
BATCH_SIZE_BART="${BATCH_SIZE_BART:-32}"
BATCH_SIZE_BERT="${BATCH_SIZE_BERT:-32}"
BATCH_SIZE_BLEURT="${BATCH_SIZE_BLEURT:-64}"
GPTSCORE_CHECKPOINT="${GPTSCORE_CHECKPOINT:-google/flan-t5-base}"
GPTSCORE_BATCH_SIZE="${GPTSCORE_BATCH_SIZE:-4}"
GPTSCORE_ASPECT="${GPTSCORE_ASPECT:-quality}"
MAX_SAMPLES="${MAX_SAMPLES:-0}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$SELF_PATH" \
  "bash shell/module6-evaluate.sh" \
  DATASET REC_MODEL USER_TOP_PCT RECOMMENDED_ITEM_TOPK TAG MAX_SAMPLES; then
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
TAG="${TAG:-top${RECOMMENDED_ITEM_TOPK}}"
OUT_ROOT="${OUT_ROOT:-$SCRIPT_DIR/outputs/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL}"
EVAL_ROOT="${EVAL_ROOT:-$SCRIPT_DIR/evaluate-result/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL}"
PSEUDO_GOLD_OUTPUT_DIR="${PSEUDO_GOLD_OUTPUT_DIR:-$SCRIPT_DIR/outputs/$DATASET/$USER_TOP_PCT_TAG/$TAG/$REC_MODEL/pseudo-gold}"
MODULE6_EVALUATE_ANALYSIS_DIR="${MODULE6_EVALUATE_ANALYSIS_DIR:-$EVAL_ROOT/analysis}"

stage_efficiency_init "$MODULE6_EVALUATE_ANALYSIS_DIR" "module6-evaluate"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
stage_efficiency_add_metadata "user_top_pct" "$USER_TOP_PCT"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "tag" "$TAG"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "eval_layout" "$EVAL_LAYOUT"
stage_efficiency_add_metadata "metric_groups" "$METRIC_GROUPS"
stage_efficiency_add_metadata "compare_groups" "$COMPARE_GROUPS"
stage_efficiency_add_metadata "eval_root" "$EVAL_ROOT"
stage_efficiency_add_metadata "models_csv" "$MODELS_CSV"


if [[ "$FAST_EVAL" == "1" ]]; then
  VLLM_MAX_NUM_SEQS="384"
  VLLM_MAX_NEW_TOKENS_LLM="48"
  LLM_BATCH_SIZE="384"
  GPTSCORE_CHECKPOINT="google/flan-t5-base"
  GPTSCORE_BATCH_SIZE="12"
fi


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


contains_metric_group() {
  local group="$1"
  [[ " $METRIC_GROUPS " == *" $group "* ]]
}


contains_compare_group() {
  local group="$1"
  [[ " $COMPARE_GROUPS " == *" $group "* ]]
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
  echo "metric_groups=${METRIC_GROUPS}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


build_models_csv() {
  local eval_layout="$1"
  shift
  local target_kinds_args=("$@")
  local names=()
  if [[ "$eval_layout" == "merged" || "$eval_layout" == "both" ]]; then
    names+=("ours")
  fi
  if [[ "$eval_layout" == "split" || "$eval_layout" == "both" ]]; then
    local target_kind
    for target_kind in "${target_kinds_args[@]}"; do
      names+=("$(target_kind_dirname "$target_kind")")
    done
  fi
  local joined
  joined="$(IFS=,; echo "${names[*]}")"
  printf '%s' "$joined"
}


common_model_parent_from_csv() {
  local models_csv="$1"
  local IFS=','
  read -r -a model_items <<< "$models_csv"
  local common_parent=""
  local seen_any=0
  local model_item parent

  for model_item in "${model_items[@]}"; do
    model_item="${model_item#"${model_item%%[![:space:]]*}"}"
    model_item="${model_item%"${model_item##*[![:space:]]}"}"
    [[ -z "$model_item" ]] && continue

    if [[ "$model_item" != */* ]]; then
      printf '%s' ""
      return 0
    fi

    parent="${model_item%/*}"
    if [[ "$seen_any" -eq 0 ]]; then
      common_parent="$parent"
      seen_any=1
      continue
    fi

    while [[ -n "$common_parent" ]]; do
      if [[ "$parent" == "$common_parent" || "$parent" == "$common_parent/"* ]]; then
        break
      fi
      if [[ "$common_parent" != */* ]]; then
        common_parent=""
        break
      fi
      common_parent="${common_parent%/*}"
      if [[ "$common_parent" == "$parent" ]]; then
        break
      fi
    done

    if [[ -z "$common_parent" ]]; then
      printf '%s' ""
      return 0
    fi
  done

  printf '%s' "$common_parent"
}


require_file() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo "required file not found: $path" >&2
    exit 1
  fi
}


echo "module6 evaluate pipeline start"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
echo "rec_model=$REC_MODEL"
if [[ -n "${MULTI_RUN_INDEX:-}" && -n "${MULTI_RUN_TOTAL:-}" ]]; then
  echo "multi_run=${MULTI_RUN_INDEX}/${MULTI_RUN_TOTAL}"
fi
echo "user_top_pct=$USER_TOP_PCT"
echo "recommended_item_topk=$RECOMMENDED_ITEM_TOPK"
echo "target_kinds=$TARGET_KINDS"
echo "eval_layout=$EVAL_LAYOUT"
echo "stages=$STAGES"
echo "tag=$TAG"
echo "out_root=$OUT_ROOT"
echo "eval_root=$EVAL_ROOT"
echo "metric_groups=$METRIC_GROUPS"
echo "compare_groups=$COMPARE_GROUPS"
echo "models_csv=${MODELS_CSV:-<auto>}"
echo "fast_eval=$FAST_EVAL"
echo "llm_batch_size=$LLM_BATCH_SIZE"
echo "llm_max_num_seqs=$VLLM_MAX_NUM_SEQS"
echo "llm_max_new_tokens=$VLLM_MAX_NEW_TOKENS_LLM"
echo "gptscore_checkpoint=$GPTSCORE_CHECKPOINT"
echo "gptscore_batch_size=$GPTSCORE_BATCH_SIZE"

read -r -a target_kinds_args <<< "$TARGET_KINDS"
if [[ -z "$MODELS_CSV" ]]; then
  MODELS_CSV="$(build_models_csv "$EVAL_LAYOUT" "${target_kinds_args[@]}")"
fi
stage_efficiency_add_metadata "models_csv_resolved" "$MODELS_CSV"
COMPARE_PARENT_DIR="${COMPARE_PARENT_DIR:-$(common_model_parent_from_csv "$MODELS_CSV")}"
COMPARE_OUTPUT_BASE="${COMPARE_OUTPUT_BASE:-$EVAL_ROOT}"
if [[ -n "$COMPARE_PARENT_DIR" ]]; then
  COMPARE_OUTPUT_BASE="$COMPARE_OUTPUT_BASE/$COMPARE_PARENT_DIR"
fi
stage_efficiency_add_metadata "compare_parent_dir" "$COMPARE_PARENT_DIR"
stage_efficiency_add_metadata "compare_output_base" "$COMPARE_OUTPUT_BASE"
REFERENCE_FILE="${REFERENCE_FILE:-$PSEUDO_GOLD_OUTPUT_DIR/$PSEUDO_GOLD_OUTPUT_FILE}"

require_file "$REFERENCE_FILE"

if contains_stage "evaluate" && contains_metric_group "lexical"; then
  run_stage "evaluate:lexical" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group lexical \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"
fi

if contains_stage "evaluate" && contains_metric_group "llm"; then
  run_stage "evaluate:llm" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group llm \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES" \
      --llm_infer_backend "$LLM_INFER_BACKEND" \
      --vllm_model_path "$LLM_MODEL_PATH" \
      --vllm_gpu_memory_utilization "$VLLM_GPU_MEMORY_UTILIZATION" \
      --vllm_max_model_len "$VLLM_MAX_MODEL_LEN" \
      --vllm_max_num_seqs "$VLLM_MAX_NUM_SEQS" \
      --vllm_max_new_tokens "$VLLM_MAX_NEW_TOKENS_LLM" \
      --llm_batch_size "$LLM_BATCH_SIZE"
fi

if contains_stage "evaluate" && contains_metric_group "semantic"; then
  run_stage "evaluate:semantic-core" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group semantic_core \
      --enable_bertscore \
      --enable_bartscore \
      --bart_repo_path "$BART_REPO_PATH" \
      --bart_checkpoint "$BART_CHECKPOINT" \
      --bert_lang "$BERT_LANG" \
      --batch_size_bart "$BATCH_SIZE_BART" \
      --batch_size_bert "$BATCH_SIZE_BERT" \
      --device "$DEVICE" \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"

  run_stage "evaluate:bleurt" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group bleurt \
      --enable_bleurt \
      --bleurt_checkpoint "$BLEURT_CHECKPOINT" \
      --bleurt_backend "$BLEURT_BACKEND" \
      --batch_size_bleurt "$BATCH_SIZE_BLEURT" \
      --device "$DEVICE" \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"

  run_stage "evaluate:gptscore" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group gptscore \
      --gptscore_checkpoint "$GPTSCORE_CHECKPOINT" \
      --gptscore_batch_size "$GPTSCORE_BATCH_SIZE" \
      --gptscore_aspect "$GPTSCORE_ASPECT" \
      --device "$DEVICE" \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"
fi

if contains_stage "evaluate" && contains_metric_group "other"; then
  run_stage "evaluate:other" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group other \
      --models "$MODELS_CSV" \
      --reference_col "$REFERENCE_COL" \
      --reference_file "$REFERENCE_FILE" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"
fi

if contains_stage "evaluate" && contains_metric_group "mismatch"; then
  run_stage "evaluate:mismatch" \
    "$PYTHON_BIN" "$SCRIPT_DIR/batch_eval_metric_group.py" \
      --dataset "$DATASET" \
      --metric_group mismatch \
      --models "$MODELS_CSV" \
      --out_root "$OUT_ROOT" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --max_samples "$MAX_SAMPLES"
fi

if contains_stage "compare" && contains_compare_group "lexical"; then
  run_stage "compare:lexical" \
    "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
      --dataset "$DATASET" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --metric_group lexical \
      --models "$MODELS_CSV" \
      --output_csv "$COMPARE_OUTPUT_BASE/compare/lexical/model_quality_comparison.csv" \
      --output_plot_dir "$COMPARE_OUTPUT_BASE/compare/lexical"
fi

if contains_stage "compare" && contains_compare_group "llm"; then
  run_stage "compare:llm" \
    "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
      --dataset "$DATASET" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --metric_group llm \
      --models "$MODELS_CSV" \
      --output_csv "$COMPARE_OUTPUT_BASE/compare/llm/model_quality_comparison.csv" \
      --output_plot_dir "$COMPARE_OUTPUT_BASE/compare/llm"
fi

if contains_stage "compare" && contains_compare_group "semantic"; then
  run_stage "compare:semantic" \
    "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
      --dataset "$DATASET" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --metric_group semantic \
      --models "$MODELS_CSV" \
      --output_csv "$COMPARE_OUTPUT_BASE/compare/semantic/model_quality_comparison.csv" \
      --output_plot_dir "$COMPARE_OUTPUT_BASE/compare/semantic"
fi

if contains_stage "compare" && contains_compare_group "other"; then
  run_stage "compare:other" \
    "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
      --dataset "$DATASET" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --metric_group other \
      --models "$MODELS_CSV" \
      --output_csv "$COMPARE_OUTPUT_BASE/compare/other/model_quality_comparison.csv" \
      --output_plot_dir "$COMPARE_OUTPUT_BASE/compare/other"
fi

if contains_stage "compare" && contains_compare_group "mismatch"; then
  run_stage "compare:mismatch" \
    "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
      --dataset "$DATASET" \
      --eval_root "$EVAL_ROOT" \
      --subset_tag "$TAG" \
      --metric_group mismatch \
      --models "$MODELS_CSV" \
      --output_csv "$COMPARE_OUTPUT_BASE/compare/mismatch/model_quality_comparison.csv" \
      --output_plot_dir "$COMPARE_OUTPUT_BASE/compare/mismatch"
fi

echo
stage_efficiency_finish "completed"
echo "module6 evaluate pipeline completed successfully"
