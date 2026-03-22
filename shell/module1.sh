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
RECOMMEND_DIR=""

INPUT_CSV="${INPUT_CSV:-$ROOT_DIR/code/module1/data/$DATASET/interact.csv}"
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

PUBLISH_TO_MODULE3="${PUBLISH_TO_MODULE3:-1}"
MODULE3_DATA_DIR="${MODULE3_DATA_DIR:-$ROOT_DIR/code/module3/data/$DATASET}"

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

TOPK_LIST_RAW="$TOPK"
TOPK_LIST_STR="${TOPK_LIST_RAW//\// }"
TOPK_LIST_STR="${TOPK_LIST_STR//,/ }"
read -r -a TOPK_LIST <<< "$TOPK_LIST_STR"
if [[ ${#TOPK_LIST[@]} -eq 0 ]]; then
  echo "TOPK must not be empty" >&2
  exit 1
fi
for topk_value in "${TOPK_LIST[@]}"; do
  if [[ ! "$topk_value" =~ ^[0-9]+$ ]] || [[ "$topk_value" -le 0 ]]; then
    echo "invalid TOPK value: $topk_value" >&2
    exit 1
  fi
done
TOPK="${TOPK_LIST[0]}"

TOPK_LIST_SORTED_STR="$(printf '%s\n' "${TOPK_LIST[@]}" | awk '!seen[$0]++' | sort -n | tr '\n' ' ')"
read -r -a TOPK_LIST_SORTED <<< "$TOPK_LIST_SORTED_STR"
MAX_TOPK="${TOPK_LIST_SORTED[$((${#TOPK_LIST_SORTED[@]} - 1))]}"

default_recommend_output_file() {
  local topk="$1"
  printf '%s' "$RECOMMEND_DIR/top${topk}.txt"
}

default_recommend_score_output_file() {
  local topk="$1"
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    printf '%s' "$RECOMMEND_DIR/top${topk}_scores.csv"
  else
    printf '%s' ""
  fi
}

default_model_specific_output_file() {
  local topk="$1"
  printf '%s' "$RECOMMEND_DIR/top${topk}.txt"
}

default_model_specific_score_output_file() {
  local topk="$1"
  printf '%s' "$RECOMMEND_DIR/top${topk}_scores.csv"
}

RECOMMEND_OUTPUT_FILE_TEMPLATE="${RECOMMEND_OUTPUT_FILE:-}"
RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE="${RECOMMEND_SCORE_OUTPUT_FILE:-}"
MODEL_SPECIFIC_OUTPUT_FILE_TEMPLATE="${MODEL_SPECIFIC_OUTPUT_FILE:-}"
MODEL_SPECIFIC_SCORE_OUTPUT_FILE_TEMPLATE="${MODEL_SPECIFIC_SCORE_OUTPUT_FILE:-}"

if [[ ${#TOPK_LIST[@]} -gt 1 ]]; then
  if [[ -n "$RECOMMEND_OUTPUT_FILE_TEMPLATE" || -n "$RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE" || -n "$MODEL_SPECIFIC_OUTPUT_FILE_TEMPLATE" || -n "$MODEL_SPECIFIC_SCORE_OUTPUT_FILE_TEMPLATE" ]]; then
    echo "custom output file env vars are not supported when TOPK contains multiple values; please rely on default output naming" >&2
    exit 1
  fi
fi

update_topk_outputs() {
  local current_topk="$1"
  TOPK="$current_topk"
  if [[ -n "$RECOMMEND_OUTPUT_FILE_TEMPLATE" ]]; then
    RECOMMEND_OUTPUT_FILE="$RECOMMEND_OUTPUT_FILE_TEMPLATE"
  else
    RECOMMEND_OUTPUT_FILE="$(default_recommend_output_file "$current_topk")"
  fi

  if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE" ]]; then
    RECOMMEND_SCORE_OUTPUT_FILE="$RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE"
  else
    RECOMMEND_SCORE_OUTPUT_FILE="$(default_recommend_score_output_file "$current_topk")"
  fi

  if [[ -n "$MODEL_SPECIFIC_OUTPUT_FILE_TEMPLATE" ]]; then
    MODEL_SPECIFIC_OUTPUT_FILE="$MODEL_SPECIFIC_OUTPUT_FILE_TEMPLATE"
  else
    MODEL_SPECIFIC_OUTPUT_FILE="$(default_model_specific_output_file "$current_topk")"
  fi

  if [[ -n "$MODEL_SPECIFIC_SCORE_OUTPUT_FILE_TEMPLATE" ]]; then
    MODEL_SPECIFIC_SCORE_OUTPUT_FILE="$MODEL_SPECIFIC_SCORE_OUTPUT_FILE_TEMPLATE"
  else
    MODEL_SPECIFIC_SCORE_OUTPUT_FILE="$(default_model_specific_score_output_file "$current_topk")"
  fi
}


REC_MODEL="$(normalize_rec_model "$REC_MODEL")"
if [[ "$REC_MODEL" == "sasrec" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$PYTHON_DIR/recommend/$DATASET/$REC_MODEL}"
else
  RECOMMEND_DIR="${RECOMMEND_DIR:-$MF_ROOT/recommend/$DATASET}"
fi
MF_OUTPUT_DIR="${MF_OUTPUT_DIR:-$MF_ROOT/output/${DATASET}_${TRAIN_DIR}}"

if [[ -z "${STATE_DICT_PATH:-}" ]]; then
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    STATE_DICT_PATH="$PYTHON_DIR/${DATASET}_${TRAIN_DIR}/SASRec.epoch=${NUM_EPOCHS}.lr=${LR}.layer=${NUM_BLOCKS}.head=${NUM_HEADS}.hidden=${HIDDEN_UNITS}.maxlen=${MAXLEN}.pth"
  else
    STATE_DICT_PATH="$MF_OUTPUT_DIR/MF.epoch=${NUM_EPOCHS}.lr=${LR}.dim=${HIDDEN_UNITS}.npz"
  fi
fi

update_topk_outputs "$TOPK"
MODULE1_ANALYSIS_DIR="${MODULE1_ANALYSIS_DIR:-$MODULE1_ROOT/output/$DATASET/$REC_MODEL/analysis}"

# shellcheck source=/dev/null
source "$STAGE_EFFICIENCY_HELPER"
stage_efficiency_init "$MODULE1_ANALYSIS_DIR" "module1"
stage_efficiency_add_metadata "dataset" "$DATASET"
stage_efficiency_add_metadata "stages" "$STAGES"
stage_efficiency_add_metadata "rec_model" "$REC_MODEL"
stage_efficiency_add_metadata "input_csv" "$INPUT_CSV"
stage_efficiency_add_metadata "train_dir" "$TRAIN_DIR"
stage_efficiency_add_metadata "recommend_topk" "$TOPK_LIST_RAW"
stage_efficiency_add_metadata "state_dict_path" "$STATE_DICT_PATH"
stage_efficiency_add_metadata "recommend_output_file" "${RECOMMEND_OUTPUT_FILE_TEMPLATE:-$RECOMMEND_OUTPUT_FILE}"
stage_efficiency_add_metadata "recommend_score_output_file" "${RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE:-$RECOMMEND_SCORE_OUTPUT_FILE}"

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
    local stage_name="module1:recommend-top${TOPK}"
    if [[ "$NORM_FIRST" == "1" ]]; then
      args+=(--norm_first)
    fi
    printf -v args_str '%q ' "${args[@]}"
    run_stage "$stage_name" \
      bash -lc "cd '$PYTHON_DIR' && exec '$PYTHON_BIN' recommend.py ${args_str}"
    return 0
  fi

  run_stage "module1:recommend-top${TOPK}" \
    "$PYTHON_BIN" "$MF_ROOT/recommend.py" \
      --dataset "$DATASET" \
      --input_txt "$OUTPUT_TXT" \
      --state_dict_path "$STATE_DICT_PATH" \
      --output_file "$RECOMMEND_OUTPUT_FILE" \
      --topk "$TOPK"
}


derive_recommendation_txt() {
  local src_file="$1"
  local dst_file="$2"
  local keep_topk="$3"
  mkdir -p "$(dirname "$dst_file")"
  awk -v keep_topk="$keep_topk" '
    BEGIN { FS="\t"; OFS="\t" }
    {
      user_id = $1
      item_count = split($2, items, " ")
      limit = (item_count < keep_topk ? item_count : keep_topk)
      out = ""
      for (i = 1; i <= limit; i++) {
        out = out (i == 1 ? "" : " ") items[i]
      }
      print user_id, out
    }
  ' "$src_file" > "$dst_file"
}


derive_recommendation_scores_csv() {
  local src_file="$1"
  local dst_file="$2"
  local keep_topk="$3"
  mkdir -p "$(dirname "$dst_file")"
  awk -F',' -v OFS=',' -v keep_topk="$keep_topk" '
    NR == 1 {
      print "user_id","item_id","score","rank"
      next
    }
    {
      user_id = $1
      seen[user_id]++
      if (seen[user_id] <= keep_topk) {
        print $1, $2, $3, seen[user_id]
      }
    }
  ' "$src_file" > "$dst_file"
}


run_derive_topk() {
  local source_topk="$1"
  local target_topk="$2"
  local source_rec_file="$3"
  local source_score_file="$4"

  local prev_topk="$TOPK"
  local prev_rec_file="$RECOMMEND_OUTPUT_FILE"
  local prev_score_file="$RECOMMEND_SCORE_OUTPUT_FILE"
  local prev_model_output="$MODEL_SPECIFIC_OUTPUT_FILE"
  local prev_model_score_output="$MODEL_SPECIFIC_SCORE_OUTPUT_FILE"

  update_topk_outputs "$target_topk"

  run_stage "module1:derive-top${target_topk}-from-top${source_topk}" bash -lc "
    set -euo pipefail
    $(printf 'SRC_REC=%q\n' "$source_rec_file")
    $(printf 'DST_REC=%q\n' "$RECOMMEND_OUTPUT_FILE")
    $(printf 'SRC_SCORE=%q\n' "$source_score_file")
    $(printf 'DST_SCORE=%q\n' "$RECOMMEND_SCORE_OUTPUT_FILE")
    $(printf 'KEEP_TOPK=%q\n' "$target_topk")
    mkdir -p \"\$(dirname \"$RECOMMEND_OUTPUT_FILE\")\"
    awk -v keep_topk=\"$target_topk\" '
      BEGIN { FS=\"\\t\"; OFS=\"\\t\" }
      {
        user_id = \$1
        item_count = split(\$2, items, \" \")
        limit = (item_count < keep_topk ? item_count : keep_topk)
        out = \"\"
        for (i = 1; i <= limit; i++) {
          out = out (i == 1 ? \"\" : \" \") items[i]
        }
        print user_id, out
      }
    ' \"$source_rec_file\" > \"$RECOMMEND_OUTPUT_FILE\"
    if [[ -n \"$source_score_file\" && -f \"$source_score_file\" && -n \"$RECOMMEND_SCORE_OUTPUT_FILE\" ]]; then
      mkdir -p \"\$(dirname \"$RECOMMEND_SCORE_OUTPUT_FILE\")\"
      awk -F',' -v OFS=',' -v keep_topk=\"$target_topk\" '
        NR == 1 {
          print \"user_id\",\"item_id\",\"score\",\"rank\"
          next
        }
        {
          user_id = \$1
          seen[user_id]++
          if (seen[user_id] <= keep_topk) {
            print \$1, \$2, \$3, seen[user_id]
          }
        }
      ' \"$source_score_file\" > \"$RECOMMEND_SCORE_OUTPUT_FILE\"
    fi
  "

  TOPK="$prev_topk"
  RECOMMEND_OUTPUT_FILE="$prev_rec_file"
  RECOMMEND_SCORE_OUTPUT_FILE="$prev_score_file"
  MODEL_SPECIFIC_OUTPUT_FILE="$prev_model_output"
  MODEL_SPECIFIC_SCORE_OUTPUT_FILE="$prev_model_score_output"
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

  if [[ "$PUBLISH_TO_MODULE3" == "1" ]]; then
    local module3_model_dir="$MODULE3_DATA_DIR/$REC_MODEL"
    mkdir -p "$module3_model_dir"
    cp "$source_file" "$module3_model_dir/top${TOPK}.txt"
    echo "[publish] copied to module3: $module3_model_dir/top${TOPK}.txt"
    if [[ -n "$RECOMMEND_SCORE_OUTPUT_FILE" && -f "$RECOMMEND_SCORE_OUTPUT_FILE" ]]; then
      cp "$RECOMMEND_SCORE_OUTPUT_FILE" "$module3_model_dir/top${TOPK}_scores.csv"
      echo "[publish] copied score file to module3: $module3_model_dir/top${TOPK}_scores.csv"
    fi
  fi

}


run_publish() {
  run_stage "module1:publish-top${TOPK}" run_publish_impl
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
echo "recommend_topk=$TOPK_LIST_RAW"
echo "recommend_output_file=${RECOMMEND_OUTPUT_FILE_TEMPLATE:-$RECOMMEND_OUTPUT_FILE}"
echo "model_specific_output_file=${MODEL_SPECIFIC_OUTPUT_FILE_TEMPLATE:-$MODEL_SPECIFIC_OUTPUT_FILE}"

if contains_stage "transfer"; then
  run_transfer
fi

if contains_stage "train"; then
  run_train
fi

if contains_stage "recommend"; then
  if [[ ${#TOPK_LIST_SORTED[@]} -gt 1 ]]; then
    update_topk_outputs "$MAX_TOPK"
    run_recommend
    max_recommend_output_file="$RECOMMEND_OUTPUT_FILE"
    max_recommend_score_output_file="$RECOMMEND_SCORE_OUTPUT_FILE"
    for topk_value in "${TOPK_LIST_SORTED[@]}"; do
      if [[ "$topk_value" == "$MAX_TOPK" ]]; then
        continue
      fi
      run_derive_topk "$MAX_TOPK" "$topk_value" "$max_recommend_output_file" "$max_recommend_score_output_file"
    done
  else
    for topk_value in "${TOPK_LIST[@]}"; do
      update_topk_outputs "$topk_value"
      run_recommend
    done
  fi
fi

if contains_stage "publish"; then
  for topk_value in "${TOPK_LIST_SORTED[@]}"; do
    update_topk_outputs "$topk_value"
    run_publish
  done
fi

echo
stage_efficiency_finish "completed"
echo "module1 pipeline completed successfully"
