#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PREPROCESS_DIR="$ROOT_DIR/code/preprocess"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"

PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
DATASET_TYPE="${DATASET_TYPE:-amazon}"
STAGES="${STAGES:-prepare publish}"

INTER_PATH="${INTER_PATH:-}"
META_PATH="${META_PATH:-}"
REVIEW_PATH="${REVIEW_PATH:-}"
OFFERING_PATH="${OFFERING_PATH:-}"
BUSINESS_PATH="${BUSINESS_PATH:-}"
PHOTO_PATH="${PHOTO_PATH:-}"
PHOTOS_DIR="${PHOTOS_DIR:-}"
MAX_PHOTOS_PER_BUSINESS="${MAX_PHOTOS_PER_BUSINESS:-5}"

OUTPUT_DIR="${OUTPUT_DIR:-$PREPROCESS_DIR/outputs/$DATASET}"
PREPROCESS_ANALYSIS_DIR="${PREPROCESS_ANALYSIS_DIR:-$OUTPUT_DIR/analysis}"

PUBLISH_TO_MODULE2="${PUBLISH_TO_MODULE2:-1}"
PUBLISH_TO_MODULE3="${PUBLISH_TO_MODULE3:-1}"
PUBLISH_TO_MODULE6="${PUBLISH_TO_MODULE6:-1}"
PUBLISH_TO_MODULE1="${PUBLISH_TO_MODULE1:-1}"

MODULE1_DATA_DIR="${MODULE1_DATA_DIR:-$ROOT_DIR/code/module1/data/$DATASET}"
MODULE2_DATA_DIR="${MODULE2_DATA_DIR:-$ROOT_DIR/code/module2/data/$DATASET}"
MODULE3_DATA_DIR="${MODULE3_DATA_DIR:-$ROOT_DIR/code/module3/data/$DATASET}"
MODULE6_DATA_DIR="${MODULE6_DATA_DIR:-$ROOT_DIR/code/module6/explain/data/$DATASET}"

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"
stage_efficiency_init "$PREPROCESS_ANALYSIS_DIR" "preprocess"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "dataset_type" "$DATASET_TYPE"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "output_dir" "$OUTPUT_DIR"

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
  echo "dataset_type=${DATASET_TYPE}"
  echo "stages=${STAGES}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_prepare_amazon() {
  local args=(
    --dataset "$DATASET"
  )
  local args_str
  if [[ -n "$INTER_PATH" ]]; then
    args+=(--inter_path "$INTER_PATH")
  fi
  if [[ -n "$META_PATH" ]]; then
    args+=(--meta_path "$META_PATH")
  fi
  printf -v args_str '%q ' "${args[@]}"

  run_stage "preprocess:amazon-prepare" \
    bash -lc "cd '$PREPROCESS_DIR' && exec '$PYTHON_BIN' amazon_prepare_data.py ${args_str}"
}


run_prepare_tripadvisor() {
  local args=(
    --dataset "$DATASET"
  )
  local args_str
  if [[ -n "$REVIEW_PATH" ]]; then
    args+=(--review_path "$REVIEW_PATH")
  fi
  if [[ -n "$OFFERING_PATH" ]]; then
    args+=(--offering_path "$OFFERING_PATH")
  fi
  printf -v args_str '%q ' "${args[@]}"

  run_stage "preprocess:tripadvisor-prepare" \
    bash -lc "cd '$PREPROCESS_DIR' && exec '$PYTHON_BIN' tripadvisor_prepare_data.py ${args_str}"
}


run_prepare_yelp() {
  local args=(
    --max_photos_per_business "$MAX_PHOTOS_PER_BUSINESS"
  )
  local args_str
  if [[ -n "$REVIEW_PATH" ]]; then
    args+=(--review_path "$REVIEW_PATH")
  fi
  if [[ -n "$BUSINESS_PATH" ]]; then
    args+=(--business_path "$BUSINESS_PATH")
  fi
  if [[ -n "$PHOTO_PATH" ]]; then
    args+=(--photo_path "$PHOTO_PATH")
  fi
  if [[ -n "$PHOTOS_DIR" ]]; then
    args+=(--photos_dir "$PHOTOS_DIR")
  fi
  printf -v args_str '%q ' "${args[@]}"

  run_stage "preprocess:yelp-prepare" \
    bash -lc "cd '$PREPROCESS_DIR' && exec '$PYTHON_BIN' yelp_prepare_data.py ${args_str}"
}


require_file() {
  local path="$1"
  if [[ ! -f "$path" ]]; then
    echo "required file not found: $path" >&2
    exit 1
  fi
}


copy_preprocess_outputs() {
  local dest_dir="$1"
  mkdir -p "$dest_dir"
  cp "$OUTPUT_DIR/interact.csv" "$dest_dir/interact.csv"
  cp "$OUTPUT_DIR/history.csv" "$dest_dir/history.csv"
  cp "$OUTPUT_DIR/meta_item.csv" "$dest_dir/meta_item.csv"
  cp "$OUTPUT_DIR/all_review_no_line.csv" "$dest_dir/review.csv"
}


run_publish_impl() {
  require_file "$OUTPUT_DIR/interact.csv"
  require_file "$OUTPUT_DIR/history.csv"
  require_file "$OUTPUT_DIR/meta_item.csv"
  require_file "$OUTPUT_DIR/all_review_no_line.csv"

  if [[ "$PUBLISH_TO_MODULE1" == "1" ]]; then
    copy_preprocess_outputs "$MODULE1_DATA_DIR"
    echo "[publish] copied to module1: $MODULE1_DATA_DIR"
  fi

  if [[ "$PUBLISH_TO_MODULE2" == "1" ]]; then
    copy_preprocess_outputs "$MODULE2_DATA_DIR"
    echo "[publish] copied to module2: $MODULE2_DATA_DIR"
  fi

  if [[ "$PUBLISH_TO_MODULE3" == "1" ]]; then
    copy_preprocess_outputs "$MODULE3_DATA_DIR"
    echo "[publish] copied to module3: $MODULE3_DATA_DIR"
  fi

  if [[ "$PUBLISH_TO_MODULE6" == "1" ]]; then
    copy_preprocess_outputs "$MODULE6_DATA_DIR"
    echo "[publish] copied to module6: $MODULE6_DATA_DIR"
  fi
}


run_publish() {
  run_stage "preprocess:publish" run_publish_impl
}


echo "preprocess pipeline start"
echo "root_dir=$ROOT_DIR"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
echo "dataset_type=$DATASET_TYPE"
echo "stages=$STAGES"
echo "output_dir=$OUTPUT_DIR"

if contains_stage "prepare"; then
  case "$DATASET_TYPE" in
    amazon)
      run_prepare_amazon
      ;;
    tripadvisor)
      run_prepare_tripadvisor
      ;;
    yelp)
      run_prepare_yelp
      ;;
    *)
      echo "unsupported DATASET_TYPE: $DATASET_TYPE" >&2
      echo "supported values: amazon / tripadvisor / yelp" >&2
      exit 1
      ;;
  esac
fi

if contains_stage "publish"; then
  run_publish
fi

echo
stage_efficiency_finish "completed"
echo "preprocess pipeline completed successfully"
