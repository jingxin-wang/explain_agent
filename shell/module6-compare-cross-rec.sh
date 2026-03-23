#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT_DIR="$ROOT_DIR/code/module6/explain"

PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Industrial_and_Scientific}"
USER_TOP_PCT="${USER_TOP_PCT:-0.5}"
RECOMMENDED_ITEM_TOPK="${RECOMMENDED_ITEM_TOPK:-5}"
REC_MODELS="${REC_MODELS:-sasrec mf}"
ABLATION_DIR="${ABLATION_DIR:-finetune-ablation}"
VARIANTS="${VARIANTS:-no-finetune with-finetune}"
COMPARE_GROUPS="${COMPARE_GROUPS:-lexical llm semantic other mismatch}"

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

EVAL_ROOT="${EVAL_ROOT:-$SCRIPT_DIR/evaluate-result/$DATASET/$USER_TOP_PCT_TAG/$TAG}"
COMPARE_ROOT="${COMPARE_ROOT:-$EVAL_ROOT/compare/cross-rec/$ABLATION_DIR}"

read -r -a rec_model_args <<< "$REC_MODELS"
read -r -a variant_args <<< "$VARIANTS"
models_csv=""
for rec_model in "${rec_model_args[@]}"; do
  for variant in "${variant_args[@]}"; do
    if [[ -n "$models_csv" ]]; then
      models_csv+=","
    fi
    models_csv+="${rec_model}/${ABLATION_DIR}/${variant}"
  done
done

echo "cross-rec compare start"
echo "dataset=$DATASET"
echo "user_top_pct=$USER_TOP_PCT"
echo "tag=$TAG"
echo "eval_root=$EVAL_ROOT"
echo "compare_root=$COMPARE_ROOT"
echo "rec_models=$REC_MODELS"
echo "ablation_dir=$ABLATION_DIR"
echo "variants=$VARIANTS"
echo "models_csv=$models_csv"
echo "compare_groups=$COMPARE_GROUPS"

for metric_group in $COMPARE_GROUPS; do
  echo
  echo "==================== compare:${metric_group} ===================="
  "$PYTHON_BIN" "$SCRIPT_DIR/compare_model_quality.py" \
    --dataset "$DATASET" \
    --eval_root "$EVAL_ROOT" \
    --metric_group "$metric_group" \
    --models "$models_csv" \
    --output_csv "$COMPARE_ROOT/$metric_group/model_quality_comparison.csv" \
    --output_plot_dir "$COMPARE_ROOT/$metric_group"
done

echo
echo "cross-rec compare completed"
