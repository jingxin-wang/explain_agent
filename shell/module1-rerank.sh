#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODULE1_ROOT="$ROOT_DIR/code/module1"
MULTI_RUN_HELPER="$ROOT_DIR/shell/_multi_run.sh"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"
PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
REC_MODEL="${REC_MODEL:-sasrec}"
USER_TOP_PCT="${USER_TOP_PCT:-1}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-10}"
FINAL_TOPK="${FINAL_TOPK:-}"
LAMBDA_BASE="${LAMBDA_BASE:-0.65}"
STAGES="${STAGES:-rerank publish plot}"
LIMIT_TO_INTEREST_USERS="${LIMIT_TO_INTEREST_USERS:-1}"
LLM_REFINE_TOPK="${LLM_REFINE_TOPK:-}"
LLM_WEIGHT="${LLM_WEIGHT:-0/0.1/0.2/0.3/0.4/0.5/0.6/0.7/0.8/0.9/1.0}"
BEST_WEIGHT_BY="${BEST_WEIGHT_BY:-ndcg}"
EMBEDDING_MODEL_PATH="${EMBEDDING_MODEL_PATH:-}"
EMBEDDING_DEVICE="${EMBEDDING_DEVICE:-cpu}"
LLM_INFER_BACKEND="${LLM_INFER_BACKEND:-vllm}"
LLM_PORT="${LLM_PORT:-8016}"
LLM_MODEL_NAME="${LLM_MODEL_NAME:-review_summary_agent}"
LLM_MODEL_PATH="${LLM_MODEL_PATH:-Qwen/Qwen2.5-14B-Instruct-AWQ}"
LLM_TENSOR_PARALLEL_SIZE="${LLM_TENSOR_PARALLEL_SIZE:-1}"
LLM_GPU_MEMORY_UTILIZATION="${LLM_GPU_MEMORY_UTILIZATION:-0.85}"
LLM_MAX_MODEL_LEN="${LLM_MAX_MODEL_LEN:-4096}"
LLM_MAX_NUM_SEQS="${LLM_MAX_NUM_SEQS:-64}"
LLM_DTYPE="${LLM_DTYPE:-auto}"
LLM_MAX_NEW_TOKENS="${LLM_MAX_NEW_TOKENS:-32}"
LLM_BATCH_SIZE="${LLM_BATCH_SIZE:-16}"
PLOT_PYTHON_BIN="${PLOT_PYTHON_BIN:-$PYTHON_BIN}"
PLOT_MPLCONFIGDIR="${PLOT_MPLCONFIGDIR:-/tmp/mpl_plot}"
PLOT_OUTPUT_FILE="${PLOT_OUTPUT_FILE:-}"
PLOT_BEST_OUTPUT_FILE="${PLOT_BEST_OUTPUT_FILE:-}"

# shellcheck source=/dev/null
source "$MULTI_RUN_HELPER"

if multi_run_maybe_expand \
  "$ROOT_DIR/shell/module1-rerank.sh" \
  "bash shell/module1-rerank.sh" \
  DATASET REC_MODEL USER_TOP_PCT RECOMMENDED_ITEM_TOPK FINAL_TOPK LLM_REFINE_TOPK; then
  exit 0
fi

format_user_top_pct() {
  local value="$1"
  if [[ "$value" =~ ^[0-9]+$ ]]; then
    printf '%s.0' "$value"
    return 0
  fi
  printf '%s' "$value"
}

first_existing_path() {
  local fallback="${1:-}"
  shift || true
  local candidate
  for candidate in "$@"; do
    if [[ -n "$candidate" && -f "$candidate" ]]; then
      printf '%s' "$candidate"
      return 0
    fi
  done
  printf '%s' "$fallback"
}

derive_final_topk() {
  local recommended_topk="$1"
  if (( recommended_topk <= 10 )); then
    echo 1
  elif (( recommended_topk <= 50 )); then
    echo 5
  else
    echo 10
  fi
}

derive_llm_refine_topk() {
  local recommended_topk="$1"
  if (( recommended_topk <= 10 )); then
    if (( recommended_topk < 5 )); then
      echo "$recommended_topk"
    else
      echo 5
    fi
  else
    if (( recommended_topk < 10 )); then
      echo "$recommended_topk"
    else
      echo 10
    fi
  fi
}

if [[ -z "$FINAL_TOPK" ]]; then
  FINAL_TOPK="$(derive_final_topk "$RECOMMENDED_ITEM_TOPK")"
fi

if [[ -z "$LLM_REFINE_TOPK" ]]; then
  LLM_REFINE_TOPK="$(derive_llm_refine_topk "$RECOMMENDED_ITEM_TOPK")"
fi

USER_TOP_PCT_TAG="$(format_user_top_pct "$USER_TOP_PCT")"

if [[ "$REC_MODEL" == "sasrec" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/SASRec/SASRec.pytorch/python/recommend/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/SASRec/SASRec.pytorch/python/recommend/$DATASET/$REC_MODEL/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/SASRec/SASRec.pytorch/python/recommend/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "bert4rec" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/bert4rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/bert4rec/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/bert4rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "gru4rec" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/gru4rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/gru4rec/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/gru4rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/fencr/recommend/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/fencr/recommend/$DATASET/$REC_MODEL/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/fencr/recommend/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "narre" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/narre/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/narre/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/narre/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "peter" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/peter/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/peter/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/peter/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "pepler" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/pepler/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/pepler/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/pepler/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "xrec" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/xrec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/xrec/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$ROOT_DIR/code/module1/xrec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv}"
elif [[ "$REC_MODEL" == "s3rec" ]]; then
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$(first_existing_path \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt" \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}.txt" \
    "$ROOT_DIR/code/module1/s3rec/legacy_recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt" \
    "$ROOT_DIR/code/module1/s3rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt")}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$(first_existing_path \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${FINAL_TOPK}.txt" \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${FINAL_TOPK}.txt" \
    "$ROOT_DIR/code/module1/s3rec/legacy_recommend/$DATASET/top${FINAL_TOPK}.txt" \
    "$ROOT_DIR/code/module1/s3rec/recommend/$DATASET/top${FINAL_TOPK}.txt")}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-$(first_existing_path \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}_scores.csv" \
    "$ROOT_DIR/code/module3/data/$DATASET/$REC_MODEL/top${RECOMMENDED_ITEM_TOPK}_scores.csv" \
    "$ROOT_DIR/code/module1/s3rec/legacy_recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv" \
    "$ROOT_DIR/code/module1/s3rec/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}_scores.csv")}"
else
  RECOMMENDATION_FILE="${RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/mf/recommend/$DATASET/top${RECOMMENDED_ITEM_TOPK}.txt}"
  DIRECT_RECOMMENDATION_FILE="${DIRECT_RECOMMENDATION_FILE:-$ROOT_DIR/code/module1/mf/recommend/$DATASET/top${FINAL_TOPK}.txt}"
  RECOMMENDATION_SCORE_FILE="${RECOMMENDATION_SCORE_FILE:-}"
fi
RERANK_OUTPUT_DIR="${RERANK_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/$REC_MODEL/$USER_TOP_PCT_TAG/rerank}"
RERANK_BASENAME="${RERANK_BASENAME:-top${RECOMMENDED_ITEM_TOPK}_to_${FINAL_TOPK}}"
RERANK_OUTPUT_FILE="${RERANK_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}.txt}"
VANILLA_OUTPUT_FILE="${VANILLA_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_vanilla.txt}"
COARSE_OUTPUT_FILE="${COARSE_OUTPUT_FILE:-${EMBEDDING_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_coarse.txt}}"
DETAILS_OUTPUT_FILE="${DETAILS_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}.csv}"
METRICS_OUTPUT_FILE="${METRICS_OUTPUT_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_metrics.json}"
LLM_WEIGHT_SUMMARY_FILE="${LLM_WEIGHT_SUMMARY_FILE:-$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_llm_weight_summary.csv}"

PUBLISH_TO_MODULE6="${PUBLISH_TO_MODULE6:-1}"
PUBLISH_FULL_WITH_FALLBACK="${PUBLISH_FULL_WITH_FALLBACK:-0}"
MODULE6_DATA_DIR="${MODULE6_DATA_DIR:-$ROOT_DIR/code/module6/explain/data/$DATASET/$REC_MODEL}"

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"

MODULE1_RERANK_ANALYSIS_DIR="${MODULE1_RERANK_ANALYSIS_DIR:-$RERANK_OUTPUT_DIR/analysis}"
stage_efficiency_init "$MODULE1_RERANK_ANALYSIS_DIR" "module1-rerank"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "recommendation_file" "$RECOMMENDATION_FILE"
stage_efficiency_add_metadata "direct_recommendation_file" "$DIRECT_RECOMMENDATION_FILE"
stage_efficiency_add_metadata "recommendation_score_file" "$RECOMMENDATION_SCORE_FILE"
stage_efficiency_add_metadata "recommended_item_topk" "$RECOMMENDED_ITEM_TOPK"
stage_efficiency_add_metadata "final_topk" "$FINAL_TOPK"
stage_efficiency_add_metadata "lambda_base" "$LAMBDA_BASE"
stage_efficiency_add_metadata "embedding_model_path" "$EMBEDDING_MODEL_PATH"
stage_efficiency_add_metadata "embedding_device" "$EMBEDDING_DEVICE"
stage_efficiency_add_metadata "limit_to_interest_users" "$LIMIT_TO_INTEREST_USERS"
stage_efficiency_add_metadata "llm_refine_topk" "$LLM_REFINE_TOPK"
stage_efficiency_add_metadata "llm_weight" "$LLM_WEIGHT"
stage_efficiency_add_metadata "best_weight_by" "$BEST_WEIGHT_BY"
stage_efficiency_add_metadata "llm_infer_backend" "$LLM_INFER_BACKEND"
stage_efficiency_add_metadata "rerank_output_file" "$RERANK_OUTPUT_FILE"
stage_efficiency_add_metadata "publish_full_with_fallback" "$PUBLISH_FULL_WITH_FALLBACK"

split_values() {
  local raw="$1"
  raw="${raw//,/ }"
  raw="${raw//\// }"
  read -r -a __split_result <<< "$raw"
  printf '%s\n' "${__split_result[@]}"
}

LLM_WEIGHT_VALUES=()
while IFS= read -r __v; do
  [[ -n "$__v" ]] && LLM_WEIGHT_VALUES+=("$__v")
done < <(split_values "$LLM_WEIGHT")

if [[ ${#LLM_WEIGHT_VALUES[@]} -eq 0 ]]; then
  LLM_WEIGHT_VALUES=("$LLM_WEIGHT")
fi

MULTI_LLM_WEIGHT=0
if [[ ${#LLM_WEIGHT_VALUES[@]} -gt 1 ]]; then
  MULTI_LLM_WEIGHT=1
fi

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
  echo "direct_recommendation_file=${DIRECT_RECOMMENDATION_FILE}"
  echo "recommendation_score_file=${RECOMMENDATION_SCORE_FILE}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}

run_single_rerank_for_weight() {
  local llm_weight_list_arg=""
  local extra_args=()
  if [[ "$MULTI_LLM_WEIGHT" == "1" ]]; then
    llm_weight_list_arg="$(IFS=,; echo "${LLM_WEIGHT_VALUES[*]}")"
    extra_args=(--llm_weight_list "$llm_weight_list_arg")
  fi

  run_stage "module1-rerank:rerank" \
    "$PYTHON_BIN" "$MODULE1_ROOT/rerank_explainable.py" \
      --dataset "$DATASET" \
      --rec_model "$REC_MODEL" \
      --recommendation_file "$RECOMMENDATION_FILE" \
      --direct_recommendation_file "$DIRECT_RECOMMENDATION_FILE" \
      --recommendation_score_file "$RECOMMENDATION_SCORE_FILE" \
      --output_file "$RERANK_OUTPUT_FILE" \
      --vanilla_output_file "$VANILLA_OUTPUT_FILE" \
      --coarse_output_file "$COARSE_OUTPUT_FILE" \
      --details_output_file "$DETAILS_OUTPUT_FILE" \
      --metrics_output_file "$METRICS_OUTPUT_FILE" \
      --user_top_pct "$USER_TOP_PCT" \
      --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
      --final_topk "$FINAL_TOPK" \
      --lambda_base "$LAMBDA_BASE" \
      --embedding_model_path "$EMBEDDING_MODEL_PATH" \
      --embedding_device "$EMBEDDING_DEVICE" \
      --llm_refine_topk "$LLM_REFINE_TOPK" \
      --llm_weight "${LLM_WEIGHT_VALUES[0]}" \
      "${extra_args[@]}" \
      --best_weight_by "$BEST_WEIGHT_BY" \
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

write_llm_weight_summary() {
  if [[ "$MULTI_LLM_WEIGHT" != "1" || ! -f "$METRICS_OUTPUT_FILE" ]]; then
    return 0
  fi

  mkdir -p "$(dirname "$LLM_WEIGHT_SUMMARY_FILE")"
  "$PYTHON_BIN" - <<'PY' "$METRICS_OUTPUT_FILE" "$LLM_WEIGHT_SUMMARY_FILE"
import json, sys
metrics_path, out_path = sys.argv[1], sys.argv[2]
with open(metrics_path, "r", encoding="utf-8") as f:
    data = json.load(f)
weights = data.get("weights", {})
with open(out_path, "w", encoding="utf-8") as out:
    out.write("llm_weight,users_before,hr_before,ndcg_before,mrr_before,users_after,hr_after,ndcg_after,mrr_after\n")
    for weight, pair in weights.items():
        before = pair.get("before", {})
        after = pair.get("after", {})
        row = [
            str(weight),
            str(before.get("users", "")),
            str(before.get("hr", "")),
            str(before.get("ndcg", "")),
            str(before.get("mrr", "")),
            str(after.get("users", "")),
            str(after.get("hr", "")),
            str(after.get("ndcg", "")),
            str(after.get("mrr", "")),
        ]
        out.write(",".join(row) + "\n")
PY
  echo "[summary] llm weight metrics summary written to: $LLM_WEIGHT_SUMMARY_FILE"
}

run_rerank() {
  run_single_rerank_for_weight
  write_llm_weight_summary
}

run_publish_impl() {
  if [[ ! -f "$RERANK_OUTPUT_FILE" ]]; then
    echo "reranked recommendation output not found: $RERANK_OUTPUT_FILE" >&2
    exit 1
  fi

  local target_name="top${FINAL_TOPK}.txt"
  local base_target_name="top${FINAL_TOPK}_base.txt"
  local publish_source="$RERANK_OUTPUT_FILE"
  local base_publish_source="$DIRECT_RECOMMENDATION_FILE"
  if [[ ! -f "$base_publish_source" ]]; then
    base_publish_source="$RECOMMENDATION_FILE"
  fi

  if [[ "$LIMIT_TO_INTEREST_USERS" == "1" ]]; then
    local merged_publish_file="$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_publish_merged.txt"
    local merged_base_publish_file="$RERANK_OUTPUT_DIR/${RERANK_BASENAME}_publish_base.txt"
    "$PYTHON_BIN" - <<'PY' "$ROOT_DIR" "$DATASET" "$USER_TOP_PCT" "$FINAL_TOPK" "$base_publish_source" "$RERANK_OUTPUT_FILE" "$merged_publish_file" "$merged_base_publish_file" "$PUBLISH_FULL_WITH_FALLBACK"
import csv
import math
import os
import sys

root_dir, dataset, user_top_pct, final_topk, base_recommendation_file, rerank_file, output_file, base_output_file, publish_full_with_fallback = sys.argv[1:]
final_topk = int(final_topk)
module1_dir = os.path.join(root_dir, "code", "module1")
if module1_dir not in sys.path:
    sys.path.append(module1_dir)

from rerank_explainable import _default_user_interest_paths, _load_user_interest_map, _read_recommendation_map, _write_recommendation_map

user_interest_paths = _default_user_interest_paths(dataset, user_top_pct)
user_interest_map = _load_user_interest_map(user_interest_paths, 1024) if user_interest_paths else {}
interested_users = set(user_interest_map.keys())

base_map = _read_recommendation_map(base_recommendation_file)
base_map = {uid: items[:final_topk] for uid, items in base_map.items()}
rerank_map = _read_recommendation_map(rerank_file)

def spread_select(sorted_ids, keep_n):
    if keep_n <= 0 or len(sorted_ids) <= keep_n:
        return list(sorted_ids)
    positions = [round(i * (len(sorted_ids) - 1) / max(1, keep_n - 1)) for i in range(keep_n)]
    out, seen = [], set()
    for pos in positions:
        cur_id = sorted_ids[pos]
        if cur_id not in seen:
            out.append(cur_id)
            seen.add(cur_id)
    if len(out) < keep_n:
        for cur_id in sorted_ids:
            if cur_id not in seen:
                out.append(cur_id)
                seen.add(cur_id)
                if len(out) == keep_n:
                    break
    return out

def select_ids(all_ids, keep_n, activity_map, strategy="hybrid"):
    sorted_ids = sorted(all_ids)
    if keep_n >= len(sorted_ids):
        return set(sorted_ids)
    if strategy == "range":
        return set(sorted_ids[:keep_n])
    if strategy == "spread":
        return set(spread_select(sorted_ids, keep_n))
    coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
    spread_selected = spread_select(sorted_ids, coverage_n)
    selected = set(spread_selected)
    remaining_ranked = sorted(
        (cur_id for cur_id in sorted_ids if cur_id not in selected),
        key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id),
    )
    need = keep_n - len(selected)
    for cur_id in remaining_ranked[:need]:
        selected.add(cur_id)
    if len(selected) < keep_n:
        for cur_id in sorted_ids:
            if cur_id not in selected:
                selected.add(cur_id)
                if len(selected) == keep_n:
                    break
    return selected

interact_path = os.path.join(root_dir, "code", "module1", "data", dataset, "interact.csv")
user_activity = {}
with open(interact_path, "r", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        try:
            uid = int(row["user_id"])
        except Exception:
            continue
        user_activity[uid] = user_activity.get(uid, 0) + 1

all_user_ids = sorted(user_activity.keys())
pct_value = float(user_top_pct)
keep_users = len(all_user_ids) if pct_value >= 100 else math.ceil(len(all_user_ids) * max(0.0, pct_value) / 100.0)
subset_user_ids = select_ids(all_user_ids, keep_users, user_activity, "hybrid")
subset_users = sorted(subset_user_ids)

if str(publish_full_with_fallback).strip() == "1":
    merged_map = dict(base_map)
    merged_base_map = dict(base_map)
else:
    merged_map = {uid: base_map[uid] for uid in subset_users if uid in base_map}
    merged_base_map = dict(merged_map)

replaced = 0
for user_id, items in rerank_map.items():
    if user_id in subset_user_ids and user_id in interested_users:
        merged_map[user_id] = items[:final_topk]
        replaced += 1

os.makedirs(os.path.dirname(output_file), exist_ok=True)
_write_recommendation_map(output_file, merged_map)
os.makedirs(os.path.dirname(base_output_file), exist_ok=True)
_write_recommendation_map(base_output_file, merged_base_map)
print(f"[publish-merge] subset_users={len(subset_user_ids)}, interested_users={len(interested_users)}, reranked_users={len(rerank_map)}, replaced_users={replaced}, total_users={len(merged_map)}")
print(f"[publish-merge] wrote merged publish file to {output_file}")
print(f"[publish-merge] wrote base publish file to {base_output_file}")
PY
    publish_source="$merged_publish_file"
    base_publish_source="$merged_base_publish_file"
  fi

  if [[ "$PUBLISH_TO_MODULE6" == "1" ]]; then
    mkdir -p "$MODULE6_DATA_DIR"
    cp "$publish_source" "$MODULE6_DATA_DIR/$target_name"
    echo "[publish] copied to module6: $MODULE6_DATA_DIR/$target_name"
    cp "$base_publish_source" "$MODULE6_DATA_DIR/$base_target_name"
    echo "[publish] copied base to module6: $MODULE6_DATA_DIR/$base_target_name"
  fi
}

run_publish() {
  run_stage "module1-rerank:publish" run_publish_impl
}

run_plot_impl() {
  if [[ ! -f "$METRICS_OUTPUT_FILE" ]]; then
    echo "rerank metrics file not found: $METRICS_OUTPUT_FILE" >&2
    exit 1
  fi

  local plot_cmd=(
    "$PLOT_PYTHON_BIN" "$MODULE1_ROOT/plot_rerank_metric_compare.py"
      --dataset "$DATASET"
      --rec_model "$REC_MODEL"
      --rerank_metrics_file "$METRICS_OUTPUT_FILE"
  )
  if [[ -n "$PLOT_OUTPUT_FILE" ]]; then
    plot_cmd+=(--output "$PLOT_OUTPUT_FILE")
  fi

  env MPLCONFIGDIR="$PLOT_MPLCONFIGDIR" "${plot_cmd[@]}"

  if [[ "$MULTI_LLM_WEIGHT" == "1" ]]; then
    local best_plot_cmd=(
      "$PLOT_PYTHON_BIN" "$MODULE1_ROOT/plot_rerank_metric_compare.py"
        --dataset "$DATASET"
        --rec_model "$REC_MODEL"
        --rerank_metrics_file "$METRICS_OUTPUT_FILE"
        --llm_weight best
        --best_by "$BEST_WEIGHT_BY"
    )
    if [[ -n "$PLOT_BEST_OUTPUT_FILE" ]]; then
      best_plot_cmd+=(--output "$PLOT_BEST_OUTPUT_FILE")
    fi
    env MPLCONFIGDIR="$PLOT_MPLCONFIGDIR" "${best_plot_cmd[@]}"
  fi
}

run_plot() {
  run_stage "module1-rerank:plot" run_plot_impl
}

if contains_stage "rerank"; then
  run_rerank
fi

if contains_stage "publish"; then
  run_publish
fi

if contains_stage "plot"; then
  run_plot
fi

echo
echo "module1-rerank completed"
echo "dataset=$DATASET"
echo "recommendation_file=$RECOMMENDATION_FILE"
echo "direct_recommendation_file=$DIRECT_RECOMMENDATION_FILE"
echo "vanilla_output_file=$VANILLA_OUTPUT_FILE"
echo "coarse_output_file=$COARSE_OUTPUT_FILE"
echo "rerank_output_file=$RERANK_OUTPUT_FILE"
echo "metrics_output_file=$METRICS_OUTPUT_FILE"
