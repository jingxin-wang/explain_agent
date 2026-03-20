#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODULE1_ROOT="$ROOT_DIR/code/module1"
SASREC_ROOT="$MODULE1_ROOT/SASRec/SASRec.pytorch"
PREPROCESS_DIR="$SASREC_ROOT/preprocess"
PYTHON_DIR="$SASREC_ROOT/python"
MF_ROOT="$MODULE1_ROOT/mf"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"

PYTHON_BIN="${PYTHON_BIN:-python}"

DATASET="${DATASET:-Video_Games}"
STAGES="${STAGES:-transfer train recommend publish}"
REC_MODEL="${REC_MODEL:-sasrec}"

INPUT_CSV="${INPUT_CSV:-$ROOT_DIR/code/preprocess/outputs/$DATASET/interact.csv}"
OUTPUT_TXT="${OUTPUT_TXT:-$PYTHON_DIR/data/$DATASET.txt}"

TRAIN_DIR="${TRAIN_DIR:-lr0.0005}"
BATCH_SIZE="${BATCH_SIZE:-64}"
LR="${LR:-0.0005}"
MAXLEN="${MAXLEN:-200}"
HIDDEN_UNITS="${HIDDEN_UNITS:-50}"
NUM_BLOCKS="${NUM_BLOCKS:-2}"
NUM_HEADS="${NUM_HEADS:-1}"
DROPOUT_RATE="${DROPOUT_RATE:-0.1}"
L2_EMB="${L2_EMB:-0.0}"
NUM_EPOCHS="${NUM_EPOCHS:-100}"
DEVICE="${DEVICE:-cuda}"
NORM_FIRST="${NORM_FIRST:-0}"

TOPK="${TOPK:-10}"
PUBLISH_AS_DEFAULT="${PUBLISH_AS_DEFAULT:-auto}"

PUBLISH_TO_MODULE3="${PUBLISH_TO_MODULE3:-1}"
PUBLISH_TO_MODULE6="${PUBLISH_TO_MODULE6:-1}"
MODULE3_DATA_DIR="${MODULE3_DATA_DIR:-$ROOT_DIR/code/module3/data/$DATASET}"
MODULE6_DATA_DIR="${MODULE6_DATA_DIR:-$ROOT_DIR/code/module6/explain/data/$DATASET}"

normalize_rec_model() {
  local value
  value="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$value" in
    sasrec|mf) printf '%s' "$value" ;;
    *)
      echo "unsupported REC_MODEL: $1" >&2
      exit 1
      ;;
  esac
}


REC_MODEL="$(normalize_rec_model "$REC_MODEL")"
MF_OUTPUT_DIR="${MF_OUTPUT_DIR:-$MF_ROOT/output/${DATASET}_${TRAIN_DIR}}"

if [[ -z "${STATE_DICT_PATH:-}" ]]; then
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    STATE_DICT_PATH="$PYTHON_DIR/${DATASET}_${TRAIN_DIR}/SASRec.epoch=${NUM_EPOCHS}.lr=${LR}.layer=${NUM_BLOCKS}.head=${NUM_HEADS}.hidden=${HIDDEN_UNITS}.maxlen=${MAXLEN}.pth"
  else
    STATE_DICT_PATH="$MF_OUTPUT_DIR/MF.epoch=${NUM_EPOCHS}.lr=${LR}.dim=${HIDDEN_UNITS}.npz"
  fi
fi

if [[ -z "${RECOMMEND_OUTPUT_FILE:-}" ]]; then
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    RECOMMEND_OUTPUT_FILE="$PYTHON_DIR/${DATASET}_top${TOPK}.txt"
  else
    RECOMMEND_OUTPUT_FILE="$PYTHON_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt"
  fi
fi

if [[ -z "${RECOMMEND_SCORE_OUTPUT_FILE:-}" ]]; then
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    RECOMMEND_SCORE_OUTPUT_FILE="$PYTHON_DIR/${DATASET}_top${TOPK}_scores.csv"
  else
    RECOMMEND_SCORE_OUTPUT_FILE=""
  fi
fi

MODEL_SPECIFIC_OUTPUT_FILE="${MODEL_SPECIFIC_OUTPUT_FILE:-$PYTHON_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt}"
MODEL_SPECIFIC_SCORE_OUTPUT_FILE="${MODEL_SPECIFIC_SCORE_OUTPUT_FILE:-$PYTHON_DIR/${DATASET}_${REC_MODEL}_top${TOPK}_scores.csv}"
MODULE1_ANALYSIS_DIR="${MODULE1_ANALYSIS_DIR:-$MODULE1_ROOT/output/$DATASET/$REC_MODEL/analysis}"

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"
stage_efficiency_init "$MODULE1_ANALYSIS_DIR" "module1"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
stage_efficiency_add_metadata "input_csv" "$INPUT_CSV"
stage_efficiency_add_metadata "train_dir" "$TRAIN_DIR"
stage_efficiency_add_metadata "recommend_topk" "$TOPK"
stage_efficiency_add_metadata "state_dict_path" "$STATE_DICT_PATH"
stage_efficiency_add_metadata "recommend_output_file" "$RECOMMEND_OUTPUT_FILE"
stage_efficiency_add_metadata "recommend_score_output_file" "$RECOMMEND_SCORE_OUTPUT_FILE"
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
  echo "stages=${STAGES}"
  echo "time=$(date '+%F %T')"
  stage_efficiency_run "$stage_name" "$@"
  echo "finished ${stage_name} at $(date '+%F %T')"
}


run_transfer() {
  run_stage "module1:data-transfer" \
    "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
      --dataset "$DATASET" \
      --input_csv "$INPUT_CSV" \
      --output_txt "$OUTPUT_TXT"
}


run_train() {
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    local args=(
      --dataset "$DATASET"
      --train_dir "$TRAIN_DIR"
      --batch_size "$BATCH_SIZE"
      --lr "$LR"
      --maxlen "$MAXLEN"
      --hidden_units "$HIDDEN_UNITS"
      --num_blocks "$NUM_BLOCKS"
      --num_epochs "$NUM_EPOCHS"
      --num_heads "$NUM_HEADS"
      --dropout_rate "$DROPOUT_RATE"
      --l2_emb "$L2_EMB"
      --device "$DEVICE"
    )
    local args_str
    if [[ "$NORM_FIRST" == "1" ]]; then
      args+=(--norm_first)
    fi
    printf -v args_str '%q ' "${args[@]}"
    run_stage "module1:train" \
      bash -lc "cd '$PYTHON_DIR' && exec '$PYTHON_BIN' main.py ${args_str}"
    return 0
  fi

  run_stage "module1:train" \
    "$PYTHON_BIN" "$MF_ROOT/train.py" \
      --dataset "$DATASET" \
      --input_txt "$OUTPUT_TXT" \
      --output_dir "$MF_OUTPUT_DIR" \
      --checkpoint_path "$STATE_DICT_PATH" \
      --train_dir "$TRAIN_DIR" \
      --batch_size "$BATCH_SIZE" \
      --lr "$LR" \
      --hidden_units "$HIDDEN_UNITS" \
      --num_epochs "$NUM_EPOCHS" \
      --l2_emb "$L2_EMB"
}


run_recommend() {
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    local args=(
      --dataset "$DATASET"
      --device "$DEVICE"
      --topk "$TOPK"
      --state_dict_path "$STATE_DICT_PATH"
      --output_file "$RECOMMEND_OUTPUT_FILE"
      --score_output_file "$RECOMMEND_SCORE_OUTPUT_FILE"
      --maxlen "$MAXLEN"
      --hidden_units "$HIDDEN_UNITS"
      --num_blocks "$NUM_BLOCKS"
      --num_heads "$NUM_HEADS"
      --dropout_rate "$DROPOUT_RATE"
    )
    local args_str
    if [[ "$NORM_FIRST" == "1" ]]; then
      args+=(--norm_first)
    fi
    printf -v args_str '%q ' "${args[@]}"
    run_stage "module1:recommend" \
      bash -lc "cd '$PYTHON_DIR' && exec '$PYTHON_BIN' recommend.py ${args_str}"
    return 0
  fi

  run_stage "module1:recommend" \
    "$PYTHON_BIN" "$MF_ROOT/recommend.py" \
      --dataset "$DATASET" \
      --input_txt "$OUTPUT_TXT" \
      --state_dict_path "$STATE_DICT_PATH" \
      --output_file "$RECOMMEND_OUTPUT_FILE" \
      --topk "$TOPK"
}


run_publish_impl() {
  local source_file="$RECOMMEND_OUTPUT_FILE"
  if [[ ! -f "$source_file" ]]; then
    echo "recommendation output not found: $source_file" >&2
    exit 1
  fi

  if [[ "$source_file" != "$MODEL_SPECIFIC_OUTPUT_FILE" ]]; then
    mkdir -p "$(dirname "$MODEL_SPECIFIC_OUTPUT_FILE")"
    cp "$source_file" "$MODEL_SPECIFIC_OUTPUT_FILE"
    echo "[publish] copied model-specific output: $MODEL_SPECIFIC_OUTPUT_FILE"
  fi
  if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" && "$RECOMMEND_SCORE_OUTPUT_FILE" != "$MODEL_SPECIFIC_SCORE_OUTPUT_FILE" ]]; then
    mkdir -p "$(dirname "$MODEL_SPECIFIC_SCORE_OUTPUT_FILE")"
    cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$MODEL_SPECIFIC_SCORE_OUTPUT_FILE"
    echo "[publish] copied model-specific score output: $MODEL_SPECIFIC_SCORE_OUTPUT_FILE"
  fi

  local publish_default="$PUBLISH_AS_DEFAULT"
  if [[ "$publish_default" == "auto" ]]; then
    if [[ "$REC_MODEL" == "sasrec" ]]; then
      publish_default="1"
    else
      publish_default="0"
    fi
  fi

  if [[ "$PUBLISH_TO_MODULE3" == "1" ]]; then
    mkdir -p "$MODULE3_DATA_DIR"
    cp "$source_file" "$MODULE3_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt"
    echo "[publish] copied to module3: $MODULE3_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt"
    if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" ]]; then
      cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$MODULE3_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}_scores.csv"
      echo "[publish] copied score file to module3: $MODULE3_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}_scores.csv"
    fi
    if [[ "$publish_default" == "1" ]]; then
      cp "$source_file" "$MODULE3_DATA_DIR/${DATASET}_top${TOPK}.txt"
      echo "[publish] copied default alias to module3: $MODULE3_DATA_DIR/${DATASET}_top${TOPK}.txt"
      if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" ]]; then
        cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$MODULE3_DATA_DIR/${DATASET}_top${TOPK}_scores.csv"
        echo "[publish] copied default score alias to module3: $MODULE3_DATA_DIR/${DATASET}_top${TOPK}_scores.csv"
      fi
    fi
  fi

  if [[ "$PUBLISH_TO_MODULE6" == "1" ]]; then
    mkdir -p "$MODULE6_DATA_DIR"
    cp "$source_file" "$MODULE6_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt"
    echo "[publish] copied to module6: $MODULE6_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}.txt"
    if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" ]]; then
      cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$MODULE6_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}_scores.csv"
      echo "[publish] copied score file to module6: $MODULE6_DATA_DIR/${DATASET}_${REC_MODEL}_top${TOPK}_scores.csv"
    fi
    if [[ "$publish_default" == "1" ]]; then
      cp "$source_file" "$MODULE6_DATA_DIR/${DATASET}_top${TOPK}.txt"
      echo "[publish] copied default alias to module6: $MODULE6_DATA_DIR/${DATASET}_top${TOPK}.txt"
      if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" ]]; then
        cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$MODULE6_DATA_DIR/${DATASET}_top${TOPK}_scores.csv"
        echo "[publish] copied default score alias to module6: $MODULE6_DATA_DIR/${DATASET}_top${TOPK}_scores.csv"
      fi
    fi
  fi
}


run_publish() {
  run_stage "module1:publish" run_publish_impl
}


echo "module1 pipeline start"
echo "root_dir=$ROOT_DIR"
echo "python=$PYTHON_BIN"
echo "dataset=$DATASET"
echo "stages=$STAGES"
echo "rec_model=$REC_MODEL"
echo "input_csv=$INPUT_CSV"
echo "output_txt=$OUTPUT_TXT"
echo "train_dir=$TRAIN_DIR"
echo "state_dict_path=$STATE_DICT_PATH"
echo "recommend_output_file=$RECOMMEND_OUTPUT_FILE"
echo "model_specific_output_file=$MODEL_SPECIFIC_OUTPUT_FILE"
echo "publish_as_default=$PUBLISH_AS_DEFAULT"

if contains_stage "transfer"; then
  run_transfer
fi

if contains_stage "train"; then
  run_train
fi

if contains_stage "recommend"; then
  run_recommend
fi

if contains_stage "publish"; then
  run_publish
fi

echo
stage_efficiency_finish "completed"
echo "module1 pipeline completed successfully"
