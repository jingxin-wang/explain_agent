#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODULE1_ROOT="$ROOT_DIR/code/module1"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-10}"
FINAL_TOPK="${FINAL_TOPK:-10}"
LAMBDA_BASE="${LAMBDA_BASE:-0.65}"
RERANK_NAME="${RERANK_NAME:-evidence}"
STAGES="${STAGES:-rerank publish}"
LIMIT_TO_INTEREST_USERS="${LIMIT_TO_INTEREST_USERS:-0}"
LLM_REFINE_TOPK="${LLM_REFINE_TOPK:-0}"
LLM_WEIGHT="${LLM_WEIGHT:-0.4}"
LLM_INFER_BACKEND="${LLM_INFER_BACKEND:-api}"
LLM_PORT="${LLM_PORT:-8016}"
LLM_MODEL_NAME="${LLM_MODEL_NAME:-review_summary_agent}"
LLM_MODEL_PATH="${LLM_MODEL_PATH:-}"
LLM_TENSOR_PARALLEL_SIZE="${LLM_TENSOR_PARALLEL_SIZE:-1}"
LLM_GPU_MEMORY_UTILIZATION="${LLM_GPU_MEMORY_UTILIZATION:-0.85}"
LLM_MAX_MODEL_LEN="${LLM_MAX_MODEL_LEN:-4096}"
LLM_MAX_NUM_SEQS="${LLM_MAX_NUM_SEQS:-64}"
LLM_DTYPE="${LLM_DTYPE:-auto}"
LLM_MAX_NEW_TOKENS="${LLM_MAX_NEW_TOKENS:-32}"
LLM_BATCH_SIZE="${LLM_BATCH_SIZE:-16}"

RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module6/explain/data/$DATASET/${DATASET}_top${RECOMMENDED_ITEM_TOPK}.txt}"
RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module6/explain/data/$DATASET/${DATASET}_top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
RERANK_OUTPUT_DIR="${RERANK_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/rerank}"
RERANK_OUTPUT_FILE="${RERANK_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}.txt}"
DETAILS_OUTPUT_FILE="${DETAILS_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}_details.csv}"
METRICS_OUTPUT_FILE="${METRICS_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}_metrics.json}"

PUBLISH_TO_MODULE3="${PUBLISH_TO_MODULE3:-0}"
PUBLISH_TO_MODULE6="${PUBLISH_TO_MODULE6:-1}"
PUBLISH_AS_DEFAULT="${PUBLISH_AS_DEFAULT:-1}"
MODULE3_DATA_DIR="${MODULE3_DATA_DIR:-$ROOT_DIR/code/module3/data/$DATASET}"
MODULE6_DATA_DIR="${MODULE6_DATA_DIR:-$ROOT_DIR/code/module6/explain/data/$DATASET}"

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"

MODULE1_RERANK_ANALYSIS_DIR="${MODULE1_RERANK_ANALYSIS_DIR:-$RERANK_OUTPUT_DIR/analysis}"
stage_efficiency_init "$MODULE1_RERANK_ANALYSIS_DIR" "module1-rerank"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"
stage_efficiency_add_metadata "recommendation_score_file" "$RECOMMENDATION_SCORE_FILE"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "final_topk" "$FINAL_TOPK"
stage_efficiency_add_metadata "lambda_base" "$LAMBDA_BASE"
stage_efficiency_add_metadata "limit_to_interest_users" "$LIMIT_TO_INTEREST_USERS"
stage_efficiency_add_metadata "llm_refine_topk" "$LLM_REFINE_TOPK"
stage_efficiency_add_metadata "llm_weight" "$LLM_WEIGHT"
stage_efficiency_add_metadata "llm_infer_backend" "$LLM_INFER_BACKEND"
stage_efficiency_add_metadata "rerank_output_file" "$RERANK_OUTPUT_FILE"
stage_efficiency_add_metadata "publish_as_default" "$PUBLISH_AS_DEFAULT"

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
  echo "recommendation_file=${RECOMMENDATION_FILE}"
  echo "recommendation_score_file=${RECOMMENDATION_SCORE_FILE}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}

run_rerank() {
  run_stage "module1-rerank:rerank" \
    "$PYTHON_BIN" "$MODULE1_ROOT/rerank_explainable.py" \
      --dataset "$DATASET" \
      --recommendation_file "$RECOMMENDATION_FILE" \
      --recommendation_score_file "$RECOMMENDATION_SCORE_FILE" \
      --output_file "$RERANK_OUTPUT_FILE" \
      --details_output_file "$DETAILS_OUTPUT_FILE" \
      --metrics_output_file "$METRICS_OUTPUT_FILE" \
      --user_top_pct "$USER_TOP_PCT" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --final_topk "$FINAL_TOPK" \
      --lambda_base "$LAMBDA_BASE" \
      --llm_refine_topk "$LLM_REFINE_TOPK" \
      --llm_weight "$LLM_WEIGHT" \
      --llm_infer_backend "$LLM_INFER_BACKEND" \
      --llm_port "$LLM_PORT" \
      --llm_model_name "$LLM_MODEL_NAME" \
      --llm_model_path "$LLM_MODEL_PATH" \
      --llm_tensor_parallel_size "$LLM_TENSOR_PARALLEL_SIZE" \
      --llm_gpu_memory_utilization "$LLM_GPU_MEMORY_UTILIZATION" \
      --llm_max_model_len "$LLM_MAX_MODEL_LEN" \
      --llm_max_num_seqs "$LLM_MAX_NUM_SEQS" \
      --llm_dtype "$LLM_DTYPE" \
      --llm_max_new_tokens "$LLM_MAX_NEW_TOKENS" \
      --llm_batch_size "$LLM_BATCH_SIZE" \
      $([[ "$LIMIT_TO_INTEREST_USERS" == "1" ]] && printf '%s' "--limit_to_interest_users")
}

run_publish_impl() {
  if [[ ! -f "$RERANK_OUTPUT_FILE" ]]; then
    echo "reranked recommendation output not found: $RERANK_OUTPUT_FILE" >&2
    exit 1
  fi

  if [[ "$PUBLISH_TO_MODULE3" == "1" ]]; then
    mkdir -p "$MODULE3_DATA_DIR"
    cp "$RERANK_OUTPUT_FILE" "$MODULE3_DATA_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}.txt"
    echo "[publish] copied to module3: $MODULE3_DATA_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}.txt"
    if [[ "$PUBLISH_AS_DEFAULT" == "1" ]]; then
      cp "$RERANK_OUTPUT_FILE" "$MODULE3_DATA_DIR/${DATASET}_top${FINAL_TOPK}.txt"
      echo "[publish] copied default alias to module3: $MODULE3_DATA_DIR/${DATASET}_top${FINAL_TOPK}.txt"
    fi
  fi

  if [[ "$PUBLISH_TO_MODULE6" == "1" ]]; then
    mkdir -p "$MODULE6_DATA_DIR"
    cp "$RERANK_OUTPUT_FILE" "$MODULE6_DATA_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}.txt"
    echo "[publish] copied to module6: $MODULE6_DATA_DIR/${DATASET}_${RERANK_NAME}_top${FINAL_TOPK}.txt"
    if [[ "$PUBLISH_AS_DEFAULT" == "1" ]]; then
      cp "$RERANK_OUTPUT_FILE" "$MODULE6_DATA_DIR/${DATASET}_top${FINAL_TOPK}.txt"
      echo "[publish] copied default alias to module6: $MODULE6_DATA_DIR/${DATASET}_top${FINAL_TOPK}.txt"
    fi
  fi
}

run_publish() {
  run_stage "module1-rerank:publish" run_publish_impl
}

if contains_stage "rerank"; then
  run_rerank
fi

if contains_stage "publish"; then
  run_publish
fi

echo
echo "module1-rerank completed"
echo "dataset=$DATASET"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "rerank_output_file=$RERANK_OUTPUT_FILE"
echo "metrics_output_file=$METRICS_OUTPUT_FILE"
