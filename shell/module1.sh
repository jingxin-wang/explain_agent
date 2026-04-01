#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODULE1_ROOT="$ROOT_DIR/code/module1"
SASREC_ROOT="$MODULE1_ROOT/SASRec/SASRec.pytorch"
PREPROCESS_DIR="$SASREC_ROOT/preprocess"
PYTHON_DIR="$SASREC_ROOT/python"
S3REC_MODULE_ROOT="$MODULE1_ROOT/s3rec"
MF_ROOT="$MODULE1_ROOT/mf"
BERT4REC_MODULE_ROOT="$MODULE1_ROOT/bert4rec"
GRU4REC_MODULE_ROOT="$MODULE1_ROOT/gru4rec"
FENCR_MODULE_ROOT="$MODULE1_ROOT/fencr"
NON_PERSONALIZED_MODULE_ROOT="$MODULE1_ROOT/non_personalized"
NARRE_MODULE_ROOT="$MODULE1_ROOT/narre"
PETER_MODULE_ROOT="$MODULE1_ROOT/peter"
PEPLER_MODULE_ROOT="$MODULE1_ROOT/pepler"
XREC_MODULE_ROOT="$MODULE1_ROOT/xrec"
COLLM_MODULE_ROOT="$MODULE1_ROOT/collm"
PLEASER_MODULE_ROOT="$MODULE1_ROOT/pleaser"
GREFER_MODULE_ROOT="$MODULE1_ROOT/grefer"
BERT4REC_BASELINE_ROOT="$ROOT_DIR/comparison/recommendation_accuracy_baselines/traditional_recommendation/BERT4Rec"
GRU4REC_BASELINE_ROOT="$ROOT_DIR/comparison/recommendation_accuracy_baselines/traditional_recommendation/GRU4Rec"
FENCR_BASELINE_ROOT="$ROOT_DIR/comparison/traditional_explainable_recommendation/FencrCode"
TRAD_EXREC_ROOT="$ROOT_DIR/comparison/traditional_explainable_recommendation"
NARRE_BASELINE_ROOT="$TRAD_EXREC_ROOT/NARRE"
PETER_BASELINE_ROOT="$TRAD_EXREC_ROOT/PETER"
PEPLER_BASELINE_ROOT="$TRAD_EXREC_ROOT/PEPLER"
XREC_BASELINE_ROOT="$ROOT_DIR/comparison/llm_based_explainable_recommendation/XRec"
COLLM_BASELINE_ROOT="$ROOT_DIR/comparison/recommendation_accuracy_baselines/llm_based_recommendation/CoLLM"
PLEASER_BASELINE_ROOT="$ROOT_DIR/comparison/recommendation_accuracy_baselines/llm_based_recommendation/PLEASER"
GREFER_BASELINE_ROOT="$ROOT_DIR/comparison/llm_based_explainable_recommendation/G-Refer"
NARRE_PREPARE_SCRIPT="$TRAD_EXREC_ROOT/prepare_industrial_scientific_for_narre.py"
PETER_PEPLER_PREPARE_SCRIPT="$TRAD_EXREC_ROOT/prepare_industrial_scientific_for_peter_pepler.py"
STAGE_EFFICIENCY_HELPER="$ROOT_DIR/shell/_stage_efficiency.sh"

PYTHON_BIN="${PYTHON_BIN:-python}"
DEFAULT_GRU4REC_PYTHON="/home/jingxin-wang/miniconda3/envs/gru4rec_legacy/bin/python"
DEFAULT_FENCR_PYTHON="/home/jingxin-wang/miniconda3/envs/explain_agent_vllm_try/bin/python"
DEFAULT_PETER_PEPLER_PYTHON="/home/jingxin-wang/miniconda3/envs/explain_agent_recommend_sasrec/bin/python"
DEFAULT_XREC_PYTHON="/home/jingxin-wang/miniconda3/envs/explain_agent_vllm_try/bin/python"
DEFAULT_COLLM_PYTHON="/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python"
DEFAULT_PLEASER_PYTHON="/home/jingxin-wang/miniconda3/envs/explain_agent_vllm_try/bin/python"
DEFAULT_GREFER_PYTHON="/home/jingxin-wang/miniconda3/envs/g-refer-py310/bin/python"

DATASET="${DATASET:-Video_Games}"
STAGES="${STAGES:-transfer train recommend publish}"
REC_MODEL="${REC_MODEL:-sasrec}"
S3REC_MODE="${S3REC_MODE:-module1_full}"
RECOMMEND_DIR="${RECOMMEND_DIR:-}"

INPUT_CSV="${INPUT_CSV:-$ROOT_DIR/code/module1/data/$DATASET/interact.csv}"
OUTPUT_TXT="${OUTPUT_TXT:-$PYTHON_DIR/data/$DATASET.txt}"
SAMPLE_FILE="${SAMPLE_FILE:-$PYTHON_DIR/data/${DATASET}_sample.txt}"
NUM_SAMPLED_NEGATIVES="${NUM_SAMPLED_NEGATIVES:-100}"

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
SEED="${SEED:-42}"

S3REC_LEGACY_MIN_INTERACTIONS="${S3REC_LEGACY_MIN_INTERACTIONS:-6}"
S3REC_LEGACY_NEGATIVE_COUNT="${S3REC_LEGACY_NEGATIVE_COUNT:-100}"
S3REC_LEGACY_PREPARE_SEED="${S3REC_LEGACY_PREPARE_SEED:-20260329}"
S3REC_LEGACY_PRETRAIN_EPOCHS="${S3REC_LEGACY_PRETRAIN_EPOCHS:-1}"
S3REC_LEGACY_PRETRAIN_BATCH_SIZE="${S3REC_LEGACY_PRETRAIN_BATCH_SIZE:-128}"
S3REC_LEGACY_HIDDEN_UNITS="${S3REC_LEGACY_HIDDEN_UNITS:-64}"
S3REC_LEGACY_NUM_BLOCKS="${S3REC_LEGACY_NUM_BLOCKS:-2}"
S3REC_LEGACY_NUM_HEADS="${S3REC_LEGACY_NUM_HEADS:-2}"
S3REC_LEGACY_DROPOUT_RATE="${S3REC_LEGACY_DROPOUT_RATE:-0.5}"
S3REC_LEGACY_MAXLEN="${S3REC_LEGACY_MAXLEN:-50}"
S3REC_LEGACY_LR="${S3REC_LEGACY_LR:-0.001}"
S3REC_LEGACY_BATCH_SIZE="${S3REC_LEGACY_BATCH_SIZE:-256}"
S3REC_LEGACY_NUM_EPOCHS="${S3REC_LEGACY_NUM_EPOCHS:-20}"

BERT4REC_PYTHON_BIN="${BERT4REC_PYTHON_BIN:-$PYTHON_BIN}"
BERT4REC_DATA_DIR="${BERT4REC_DATA_DIR:-$BERT4REC_BASELINE_ROOT/data}"
BERT4REC_OUTPUT_BASE_DIR="${BERT4REC_OUTPUT_BASE_DIR:-$BERT4REC_BASELINE_ROOT/output}"
BERT4REC_CONFIG_DIR="${BERT4REC_CONFIG_DIR:-$BERT4REC_BASELINE_ROOT/bert_train}"
BERT4REC_MASK_PROB="${BERT4REC_MASK_PROB:-1.0}"
BERT4REC_PROP_SLIDING_WINDOW="${BERT4REC_PROP_SLIDING_WINDOW:-0.5}"
BERT4REC_MASKED_LM_PROB="${BERT4REC_MASKED_LM_PROB:-0.2}"
BERT4REC_DUPE_FACTOR="${BERT4REC_DUPE_FACTOR:-5}"
BERT4REC_MAX_PREDICTIONS_PER_SEQ="${BERT4REC_MAX_PREDICTIONS_PER_SEQ:-10}"
BERT4REC_POOL_SIZE="${BERT4REC_POOL_SIZE:-10}"
BERT4REC_NUM_TRAIN_STEPS="${BERT4REC_NUM_TRAIN_STEPS:-500}"
BERT4REC_NUM_WARMUP_STEPS="${BERT4REC_NUM_WARMUP_STEPS:-100}"
BERT4REC_SAVE_CHECKPOINTS_STEPS="${BERT4REC_SAVE_CHECKPOINTS_STEPS:-500}"
FENCR_PYTHON_BIN="${FENCR_PYTHON_BIN:-$DEFAULT_FENCR_PYTHON}"
FENCR_MODEL_ROOT="${FENCR_MODEL_ROOT:-$FENCR_BASELINE_ROOT/model}"
FENCR_MAX_EPOCHS="${FENCR_MAX_EPOCHS:-200}"
FENCR_MIN_EPOCHS="${FENCR_MIN_EPOCHS:-1}"
FENCR_BATCH_SIZE="${FENCR_BATCH_SIZE:-128}"
FENCR_EVAL_BATCH_SIZE="${FENCR_EVAL_BATCH_SIZE:-16}"
FENCR_LR="${FENCR_LR:-0.001}"
FENCR_L2="${FENCR_L2:-1e-6}"
FENCR_ES_PATIENCE="${FENCR_ES_PATIENCE:-20}"
FENCR_VAL_SAMPLE_N="${FENCR_VAL_SAMPLE_N:-1000}"
FENCR_TEST_SAMPLE_N="${FENCR_TEST_SAMPLE_N:-1000}"
FENCR_VAL_METRICS="${FENCR_VAL_METRICS:-ndcg@10}"
FENCR_TEST_METRICS="${FENCR_TEST_METRICS:-hit@1.5.10,ndcg@5.10,mrr@10,precision@5.10,recall@5.10}"
FENCR_VEC_SIZE="${FENCR_VEC_SIZE:-64}"
FENCR_NUM_WORKERS="${FENCR_NUM_WORKERS:-0}"
FENCR_LATENT_DIM="${FENCR_LATENT_DIM:-1}"
FENCR_BUCKET_SIZE="${FENCR_BUCKET_SIZE:-0}"
FENCR_LAYERS="${FENCR_LAYERS:-[16]}"
FENCR_ATT_SIZE="${FENCR_ATT_SIZE:-16}"
FENCR_R_LOGIC="${FENCR_R_LOGIC:-1e-8}"
FENCR_OUTPUT_STRATEGY="${FENCR_OUTPUT_STRATEGY:-adaptive_sigmoid_ui}"
FENCR_LOSS_SUM="${FENCR_LOSS_SUM:-1}"
FENCR_ADAPTIVE_LOSS="${FENCR_ADAPTIVE_LOSS:-1}"
FENCR_HIDDEN_SIZE="${FENCR_HIDDEN_SIZE:-64}"
FENCR_ENABLE_F="${FENCR_ENABLE_F:-ui}"
PETER_PEPLER_PYTHONPATH="${PETER_PEPLER_PYTHONPATH:-/home/jingxin-wang/miniconda3/envs/explain_agent_recommend_sasrec/lib/python3.10/site-packages:/home/jingxin-wang/miniconda3/envs/g-refer-py310/lib/python3.10/site-packages}"
NARRE_DATA_DIR="${NARRE_DATA_DIR:-$TRAD_EXREC_ROOT/data/${DATASET}_narre}"
NARRE_CHECKPOINT_DIR="${NARRE_CHECKPOINT_DIR:-$NARRE_BASELINE_ROOT/output/$DATASET}"
NARRE_MODULE1_OUTPUT_DIR="${NARRE_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/narre}"
NARRE_SUMMARY_FILE="${NARRE_SUMMARY_FILE:-$NARRE_MODULE1_OUTPUT_DIR/training_summary.json}"
NARRE_EVAL_RESULTS_FILE="${NARRE_EVAL_RESULTS_FILE:-$NARRE_MODULE1_OUTPUT_DIR/eval_results.txt}"
NARRE_NUM_EPOCHS="${NARRE_NUM_EPOCHS:-40}"
NARRE_BATCH_SIZE="${NARRE_BATCH_SIZE:-128}"
NARRE_LOG_INTERVAL="${NARRE_LOG_INTERVAL:-100}"
PETER_PEPLER_DATA_DIR="${PETER_PEPLER_DATA_DIR:-$TRAD_EXREC_ROOT/data/${DATASET}_peter_pepler}"
PETER_CHECKPOINT_DIR="${PETER_CHECKPOINT_DIR:-$PETER_BASELINE_ROOT/output/$DATASET}"
PETER_MODULE1_OUTPUT_DIR="${PETER_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/peter}"
PETER_SUMMARY_FILE="${PETER_SUMMARY_FILE:-$PETER_MODULE1_OUTPUT_DIR/training_summary.json}"
PETER_EVAL_RESULTS_FILE="${PETER_EVAL_RESULTS_FILE:-$PETER_MODULE1_OUTPUT_DIR/eval_results.txt}"
PETER_NUM_EPOCHS="${PETER_NUM_EPOCHS:-100}"
PETER_BATCH_SIZE="${PETER_BATCH_SIZE:-256}"
PETER_LOG_INTERVAL="${PETER_LOG_INTERVAL:-50}"
PETER_WORDS="${PETER_WORDS:-15}"
PETER_ENABLE_MASK="${PETER_ENABLE_MASK:-1}"
PEPLER_CHECKPOINT_DIR="${PEPLER_CHECKPOINT_DIR:-$PEPLER_BASELINE_ROOT/output/$DATASET}"
PEPLER_MODULE1_OUTPUT_DIR="${PEPLER_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/pepler}"
PEPLER_SUMMARY_FILE="${PEPLER_SUMMARY_FILE:-$PEPLER_MODULE1_OUTPUT_DIR/training_summary.json}"
PEPLER_EVAL_RESULTS_FILE="${PEPLER_EVAL_RESULTS_FILE:-$PEPLER_MODULE1_OUTPUT_DIR/eval_results.txt}"
PEPLER_NUM_EPOCHS="${PEPLER_NUM_EPOCHS:-100}"
PEPLER_BATCH_SIZE="${PEPLER_BATCH_SIZE:-32}"
PEPLER_LOG_INTERVAL="${PEPLER_LOG_INTERVAL:-100}"
PEPLER_WORDS="${PEPLER_WORDS:-20}"
PEPLER_MODEL_NAME_OR_PATH="${PEPLER_MODEL_NAME_OR_PATH:-$PEPLER_BASELINE_ROOT/gpt2_local}"
PEPLER_REG_VARIANT="${PEPLER_REG_VARIANT:-mf}"
if [[ -x "$DEFAULT_XREC_PYTHON" ]]; then
  XREC_PYTHON_BIN="${XREC_PYTHON_BIN:-$DEFAULT_XREC_PYTHON}"
else
  XREC_PYTHON_BIN="${XREC_PYTHON_BIN:-$PYTHON_BIN}"
fi
XREC_DATASET="${XREC_DATASET:-$(printf '%s' "$DATASET" | tr '[:upper:]' '[:lower:]' | tr '[:space:]' '_' | tr '-' '_' )_module1}"
XREC_DATASET_DIR="${XREC_DATASET_DIR:-$XREC_BASELINE_ROOT/data/$XREC_DATASET}"
XREC_CHECKPOINT_DIR="${XREC_CHECKPOINT_DIR:-$XREC_BASELINE_ROOT/output/$XREC_DATASET}"
XREC_MODULE1_OUTPUT_DIR="${XREC_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/xrec}"
XREC_SUMMARY_FILE="${XREC_SUMMARY_FILE:-$XREC_MODULE1_OUTPUT_DIR/training_summary.json}"
XREC_EVAL_RESULTS_FILE="${XREC_EVAL_RESULTS_FILE:-$XREC_MODULE1_OUTPUT_DIR/eval_results.txt}"
XREC_BATCH_SIZE="${XREC_BATCH_SIZE:-1024}"
XREC_LR="${XREC_LR:-0.001}"
XREC_WEIGHT_DECAY="${XREC_WEIGHT_DECAY:-1e-6}"
XREC_NUM_EPOCHS="${XREC_NUM_EPOCHS:-300}"
XREC_NUM_LAYERS="${XREC_NUM_LAYERS:-4}"
XREC_EMBEDDING_DIM="${XREC_EMBEDDING_DIM:-64}"
if [[ -x "$DEFAULT_COLLM_PYTHON" ]]; then
  COLLM_PYTHON_BIN="${COLLM_PYTHON_BIN:-$DEFAULT_COLLM_PYTHON}"
else
  COLLM_PYTHON_BIN="${COLLM_PYTHON_BIN:-$PYTHON_BIN}"
fi
COLLM_STAGE1_CONFIG_PATH="${COLLM_STAGE1_CONFIG_PATH:-$COLLM_BASELINE_ROOT/train_configs/collm_qwen_industrial_stage1.yaml}"
COLLM_STAGE2_CONFIG_PATH="${COLLM_STAGE2_CONFIG_PATH:-$COLLM_BASELINE_ROOT/train_configs/collm_qwen_industrial_stage2.yaml}"
COLLM_CONFIG_PATH="${COLLM_CONFIG_PATH:-$COLLM_STAGE2_CONFIG_PATH}"
COLLM_SASREC_OUTPUT_DIR="${COLLM_SASREC_OUTPUT_DIR:-$COLLM_BASELINE_ROOT/pretrain_model/sasrec/industrial_sasrec}"
COLLM_SASREC_STATE_DICT_PATH="${COLLM_SASREC_STATE_DICT_PATH:-$COLLM_SASREC_OUTPUT_DIR/model_best.pth}"
COLLM_STAGE1_OUTPUT_DIR="${COLLM_STAGE1_OUTPUT_DIR:-$COLLM_BASELINE_ROOT/output_industrial_stage1}"
COLLM_STAGE1_STATE_DICT_PATH="${COLLM_STAGE1_STATE_DICT_PATH:-$COLLM_STAGE1_OUTPUT_DIR/checkpoint_best.pth}"
COLLM_STAGE2_OUTPUT_DIR="${COLLM_STAGE2_OUTPUT_DIR:-$COLLM_BASELINE_ROOT/output_industrial_stage2}"
COLLM_STAGE2_STATE_DICT_PATH="${COLLM_STAGE2_STATE_DICT_PATH:-$COLLM_STAGE2_OUTPUT_DIR/checkpoint_best.pth}"
COLLM_MODULE1_OUTPUT_DIR="${COLLM_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/collm}"
COLLM_SUMMARY_FILE="${COLLM_SUMMARY_FILE:-$COLLM_MODULE1_OUTPUT_DIR/training_summary.json}"
COLLM_EVAL_RESULTS_FILE="${COLLM_EVAL_RESULTS_FILE:-$COLLM_MODULE1_OUTPUT_DIR/eval_results.txt}"
COLLM_BATCH_SIZE="${COLLM_BATCH_SIZE:-16}"
COLLM_LOG_EVERY="${COLLM_LOG_EVERY:-200}"
COLLM_TEST_USER_SAMPLE_RATIO="${COLLM_TEST_USER_SAMPLE_RATIO:-1.0}"
if [[ -x "$DEFAULT_PLEASER_PYTHON" ]]; then
  PLEASER_PYTHON_BIN="${PLEASER_PYTHON_BIN:-$DEFAULT_PLEASER_PYTHON}"
else
  PLEASER_PYTHON_BIN="${PLEASER_PYTHON_BIN:-$PYTHON_BIN}"
fi
PLEASER_SAVE_DIR_NAME="${PLEASER_SAVE_DIR_NAME:-output_industrial_rec_gpu_inline}"
PLEASER_CHECKPOINT_DIR="${PLEASER_CHECKPOINT_DIR:-$PLEASER_BASELINE_ROOT/$PLEASER_SAVE_DIR_NAME}"
PLEASER_CHECKPOINT_PATH="${PLEASER_CHECKPOINT_PATH:-$PLEASER_CHECKPOINT_DIR/model-best.ckpt}"
PLEASER_MODULE1_OUTPUT_DIR="${PLEASER_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/pleaser}"
PLEASER_SUMMARY_FILE="${PLEASER_SUMMARY_FILE:-$PLEASER_MODULE1_OUTPUT_DIR/training_summary.json}"
PLEASER_EVAL_RESULTS_FILE="${PLEASER_EVAL_RESULTS_FILE:-$PLEASER_MODULE1_OUTPUT_DIR/eval_results.txt}"
PLEASER_MAX_EPOCHS="${PLEASER_MAX_EPOCHS:-50}"
PLEASER_TRAIN_BATCHSIZE="${PLEASER_TRAIN_BATCHSIZE:-32}"
PLEASER_EVAL_BATCHSIZE="${PLEASER_EVAL_BATCHSIZE:-32}"
PLEASER_DATALOADER_WORKERS="${PLEASER_DATALOADER_WORKERS:-4}"
PLEASER_LEARNING_RATE="${PLEASER_LEARNING_RATE:-5e-4}"
PLEASER_MIN_LEARNING_RATE="${PLEASER_MIN_LEARNING_RATE:-5e-5}"
PLEASER_WEIGHT_DECAY="${PLEASER_WEIGHT_DECAY:-0.1}"
PLEASER_WARMUP_RATIO="${PLEASER_WARMUP_RATIO:-0.1}"
PLEASER_PATIENCE="${PLEASER_PATIENCE:-3}"
PLEASER_TITLE_SEQ="${PLEASER_TITLE_SEQ:-15}"
PLEASER_RANDOM_SEED="${PLEASER_RANDOM_SEED:-72}"
PLEASER_TITLE_BATCH_SIZE="${PLEASER_TITLE_BATCH_SIZE:-256}"
PLEASER_LIMIT_USERS="${PLEASER_LIMIT_USERS:--1}"
PLEASER_LIMIT_TRAIN_BATCHES="${PLEASER_LIMIT_TRAIN_BATCHES:-1.0}"
PLEASER_LIMIT_VAL_BATCHES="${PLEASER_LIMIT_VAL_BATCHES:-1.0}"
if [[ -x "$DEFAULT_GREFER_PYTHON" ]]; then
  GREFER_PYTHON_BIN="${GREFER_PYTHON_BIN:-$DEFAULT_GREFER_PYTHON}"
else
  GREFER_PYTHON_BIN="${GREFER_PYTHON_BIN:-$PYTHON_BIN}"
fi
GREFER_DATASET_NAME="${GREFER_DATASET_NAME:-amazon}"
GREFER_DATA_DIR="${GREFER_DATA_DIR:-$GREFER_BASELINE_ROOT/data/$GREFER_DATASET_NAME}"
GREFER_GRAPH_DATASET_DIR="${GREFER_GRAPH_DATASET_DIR:-$GREFER_BASELINE_ROOT/PaGE-Link/datasets}"
GREFER_PATH_RETRIEVER_ROOT="${GREFER_PATH_RETRIEVER_ROOT:-$GREFER_BASELINE_ROOT/path_retriever}"
GREFER_CHECKPOINT_DIR="${GREFER_CHECKPOINT_DIR:-$GREFER_PATH_RETRIEVER_ROOT/saved_models/module1_${DATASET}_full}"
GREFER_CHECKPOINT_PATH="${GREFER_CHECKPOINT_PATH:-$GREFER_CHECKPOINT_DIR/${GREFER_DATASET_NAME}_model_trn.pth}"
GREFER_MODULE1_OUTPUT_DIR="${GREFER_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/grefer}"
GREFER_SUMMARY_FILE="${GREFER_SUMMARY_FILE:-$GREFER_MODULE1_OUTPUT_DIR/training_summary.json}"
GREFER_EVAL_RESULTS_FILE="${GREFER_EVAL_RESULTS_FILE:-$GREFER_MODULE1_OUTPUT_DIR/eval_results.txt}"
GREFER_TEXT_ENCODER="${GREFER_TEXT_ENCODER:-SentenceBert}"
GREFER_EMB_DIM="${GREFER_EMB_DIM:-128}"
GREFER_HIDDEN_DIM="${GREFER_HIDDEN_DIM:-128}"
GREFER_OUT_DIM="${GREFER_OUT_DIM:-128}"
GREFER_LR="${GREFER_LR:-0.01}"
GREFER_NUM_EPOCHS="${GREFER_NUM_EPOCHS:-200}"
GREFER_EVAL_INTERVAL="${GREFER_EVAL_INTERVAL:-1}"
GREFER_LINK_PRED_OP="${GREFER_LINK_PRED_OP:-dot}"
GREFER_LIMIT_USERS="${GREFER_LIMIT_USERS:--1}"
GREFER_LOG_EVERY="${GREFER_LOG_EVERY:-1000}"

if [[ -x "$DEFAULT_GRU4REC_PYTHON" ]]; then
  GRU4REC_PYTHON_BIN="${GRU4REC_PYTHON_BIN:-$DEFAULT_GRU4REC_PYTHON}"
else
  GRU4REC_PYTHON_BIN="${GRU4REC_PYTHON_BIN:-$PYTHON_BIN}"
fi
if [[ -x "$DEFAULT_PETER_PEPLER_PYTHON" ]]; then
  PETER_PEPLER_PYTHON_BIN="${PETER_PEPLER_PYTHON_BIN:-$DEFAULT_PETER_PEPLER_PYTHON}"
else
  PETER_PEPLER_PYTHON_BIN="${PETER_PEPLER_PYTHON_BIN:-$PYTHON_BIN}"
fi
GRU4REC_PREPARED_ROOT="${GRU4REC_PREPARED_ROOT:-$ROOT_DIR/comparison/recommendation_accuracy_baselines/prepared_data/$DATASET}"
GRU4REC_DATA_DIR="${GRU4REC_DATA_DIR:-$GRU4REC_PREPARED_ROOT/GRU4Rec}"
GRU4REC_TRAIN_FILE="${GRU4REC_TRAIN_FILE:-$GRU4REC_DATA_DIR/train.tsv}"
GRU4REC_VALID_FILE="${GRU4REC_VALID_FILE:-$GRU4REC_DATA_DIR/valid.tsv}"
GRU4REC_TEST_FILE="${GRU4REC_TEST_FILE:-$GRU4REC_DATA_DIR/test.tsv}"
GRU4REC_SEQUENCE_FILE="${GRU4REC_SEQUENCE_FILE:-$GRU4REC_PREPARED_ROOT/$DATASET.txt}"
GRU4REC_SAMPLE_FILE="${GRU4REC_SAMPLE_FILE:-$GRU4REC_PREPARED_ROOT/${DATASET}_sample.txt}"
GRU4REC_OUTPUT_DIR="${GRU4REC_OUTPUT_DIR:-$GRU4REC_MODULE_ROOT/output/${DATASET}_${TRAIN_DIR}}"
GRU4REC_SUMMARY_FILE="${GRU4REC_SUMMARY_FILE:-$GRU4REC_OUTPUT_DIR/training_summary.json}"
GRU4REC_FORCE_CPU="${GRU4REC_FORCE_CPU:-1}"
GRU4REC_DISABLE_CUSTOM_OPT="${GRU4REC_DISABLE_CUSTOM_OPT:-1}"
GRU4REC_HIDDEN_UNITS="${GRU4REC_HIDDEN_UNITS:-64}"
GRU4REC_NUM_EPOCHS="${GRU4REC_NUM_EPOCHS:-10}"
GRU4REC_BATCH_SIZE="${GRU4REC_BATCH_SIZE:-128}"
GRU4REC_LR="${GRU4REC_LR:-0.05}"
GRU4REC_SAMPLE_STORE_SIZE="${GRU4REC_SAMPLE_STORE_SIZE:-1000000}"
GRU4REC_DROPOUT_P_EMBED="${GRU4REC_DROPOUT_P_EMBED:-0.2}"
GRU4REC_DROPOUT_P_HIDDEN="${GRU4REC_DROPOUT_P_HIDDEN:-0.0}"
GRU4REC_MOMENTUM="${GRU4REC_MOMENTUM:-0.0}"
GRU4REC_N_SAMPLE="${GRU4REC_N_SAMPLE:-2048}"
GRU4REC_SAMPLE_ALPHA="${GRU4REC_SAMPLE_ALPHA:-0.5}"
GRU4REC_BPREG="${GRU4REC_BPREG:-0.0}"
GRU4REC_LOGQ="${GRU4REC_LOGQ:-1.0}"
GRU4REC_LOSS="${GRU4REC_LOSS:-cross-entropy}"
GRU4REC_FINAL_ACT="${GRU4REC_FINAL_ACT:-softmax}"
GRU4REC_CONSTRAINED_EMBEDDING="${GRU4REC_CONSTRAINED_EMBEDDING:-True}"
GRU4REC_EMBEDDING="${GRU4REC_EMBEDDING:-0}"
GRU4REC_ADAPT="${GRU4REC_ADAPT:-adagrad}"

TOPK="${TOPK:-10}"

PUBLISH_TO_MODULE3="${PUBLISH_TO_MODULE3:-1}"
MODULE3_DATA_DIR="${MODULE3_DATA_DIR:-$ROOT_DIR/code/module3/data/$DATASET}"

resolve_gpu_id() {
  if [[ "$DEVICE" == "cpu" ]]; then
    printf '%s' "0"
  elif [[ "$DEVICE" == cuda:* ]]; then
    printf '%s' "${DEVICE#cuda:}"
  else
    printf '%s' "0"
  fi
}

grefer_cuda_supported() {
  if [[ "$DEVICE" == "cpu" ]]; then
    return 1
  fi
  "$GREFER_PYTHON_BIN" - <<'PY' >/dev/null 2>&1
import sys
try:
    import dgl
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("torch cuda unavailable")
    g = dgl.heterograph({('user', 'likes', 'item'): ([0], [0])}, num_nodes_dict={'user': 1, 'item': 1})
    g = g.to('cuda:0')
except Exception:
    sys.exit(1)
sys.exit(0)
PY
}

grefer_torch_cuda_supported() {
  if [[ "$DEVICE" == "cpu" ]]; then
    return 1
  fi
  "$GREFER_PYTHON_BIN" - <<'PY' >/dev/null 2>&1
import sys
try:
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("torch cuda unavailable")
    x = torch.tensor([1.0], device="cuda:0")
    y = (x + 1).item()
    if y <= 0:
        raise RuntimeError("unexpected cuda result")
except Exception:
    sys.exit(1)
sys.exit(0)
PY
}

default_fencr_dataset() {
  case "$1" in
    Industrial_and_Scientific)
      printf '%s' "industrial_and_scientific-module1"
      ;;
    *)
      printf '%s' "$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr '_' '-')-5-1"
      ;;
  esac
}

LEGACY_GPU_ID="$(resolve_gpu_id)"
if [[ "$DEVICE" == "cpu" ]]; then
  BERT4REC_CUDA_VISIBLE_DEVICES=""
else
  BERT4REC_CUDA_VISIBLE_DEVICES="$LEGACY_GPU_ID"
fi
if grefer_torch_cuda_supported; then
  GREFER_CONVERTER_DEVICE="cuda"
else
  GREFER_CONVERTER_DEVICE="cpu"
fi
if grefer_cuda_supported; then
  GREFER_EFFECTIVE_DEVICE="cuda"
  GREFER_DEVICE_ID="$LEGACY_GPU_ID"
else
  GREFER_EFFECTIVE_DEVICE="cpu"
  GREFER_DEVICE_ID="-1"
fi

normalize_rec_model() {
  local value
  value="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$value" in
    sasrec|s3rec|mf|bert4rec|gru4rec|fencr|bpr|random|popularity|narre|peter|pepler|xrec|collm|pleaser) printf '%s' "$value" ;;
    grefer|g_refer|g-refer) printf '%s' "grefer" ;;
    *)
      echo "unsupported REC_MODEL: $1" >&2
      exit 1
      ;;
  esac
}

normalize_s3rec_mode() {
  local value
  value="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
  case "$value" in
    module1_full|legacy_sampled)
      printf '%s' "$value"
      ;;
    legacy_full)
      echo "[module1] S3REC_MODE=legacy_full is deprecated; using legacy_sampled instead" >&2
      printf '%s' "legacy_sampled"
      ;;
    *)
      echo "unsupported S3REC_MODE: $1" >&2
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
  if [[ "$REC_MODEL" == "sasrec" || "$REC_MODEL" == "s3rec" || "$REC_MODEL" == "bert4rec" || "$REC_MODEL" == "gru4rec" || "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" || "$REC_MODEL" == "narre" || "$REC_MODEL" == "peter" || "$REC_MODEL" == "pepler" || "$REC_MODEL" == "xrec" || "$REC_MODEL" == "grefer" ]]; then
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
FENCR_DATASET="${FENCR_DATASET:-$(default_fencr_dataset "$DATASET")}"
if [[ "$REC_MODEL" == "bpr" ]]; then
  FENCR_INTERNAL_MODEL_NAME="${FENCR_INTERNAL_MODEL_NAME:-RecModel}"
else
  FENCR_INTERNAL_MODEL_NAME="${FENCR_INTERNAL_MODEL_NAME:-FENCR}"
fi
FENCR_DATASET_DIR="${FENCR_DATASET_DIR:-$FENCR_BASELINE_ROOT/dataset/$FENCR_DATASET}"
FENCR_MODEL_DIR="${FENCR_MODEL_DIR:-$FENCR_MODEL_ROOT/$FENCR_DATASET/$FENCR_INTERNAL_MODEL_NAME}"
FENCR_MODULE1_OUTPUT_DIR="${FENCR_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/$REC_MODEL}"
FENCR_SUMMARY_FILE="${FENCR_SUMMARY_FILE:-$FENCR_MODULE1_OUTPUT_DIR/training_summary.json}"
FENCR_EVAL_RESULTS_FILE="${FENCR_EVAL_RESULTS_FILE:-$FENCR_MODULE1_OUTPUT_DIR/eval_results.txt}"
FENCR_LOG_COPY_FILE="${FENCR_LOG_COPY_FILE:-$FENCR_MODULE1_OUTPUT_DIR/log.txt}"
FENCR_METRICS_COPY_FILE="${FENCR_METRICS_COPY_FILE:-$FENCR_MODULE1_OUTPUT_DIR/metrics.csv}"
FENCR_HPARAMS_COPY_FILE="${FENCR_HPARAMS_COPY_FILE:-$FENCR_MODULE1_OUTPUT_DIR/hparams.yaml}"
if [[ "$REC_MODEL" == "s3rec" ]]; then
  S3REC_MODE="$(normalize_s3rec_mode "$S3REC_MODE")"
fi
if [[ "$REC_MODEL" == "sasrec" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$PYTHON_DIR/recommend/$DATASET/$REC_MODEL}"
elif [[ "$REC_MODEL" == "s3rec" ]]; then
  if [[ "$S3REC_MODE" == "legacy_sampled" ]]; then
    RECOMMEND_DIR="${RECOMMEND_DIR:-$S3REC_MODULE_ROOT/legacy_recommend/$DATASET}"
  else
    RECOMMEND_DIR="${RECOMMEND_DIR:-$S3REC_MODULE_ROOT/recommend/$DATASET}"
  fi
elif [[ "$REC_MODEL" == "bert4rec" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$BERT4REC_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "gru4rec" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$GRU4REC_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$FENCR_MODULE_ROOT/recommend/$DATASET/$REC_MODEL}"
elif [[ "$REC_MODEL" == "narre" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$NARRE_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "peter" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$PETER_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "pepler" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$PEPLER_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "xrec" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$XREC_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "collm" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$COLLM_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "pleaser" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$PLEASER_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "grefer" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$GREFER_MODULE_ROOT/recommend/$DATASET}"
elif [[ "$REC_MODEL" == "random" || "$REC_MODEL" == "popularity" ]]; then
  RECOMMEND_DIR="${RECOMMEND_DIR:-$NON_PERSONALIZED_MODULE_ROOT/recommend/$DATASET/$REC_MODEL}"
else
  RECOMMEND_DIR="${RECOMMEND_DIR:-$MF_ROOT/recommend/$DATASET}"
fi
MF_OUTPUT_DIR="${MF_OUTPUT_DIR:-$MF_ROOT/output/${DATASET}_${TRAIN_DIR}}"
S3REC_LEGACY_DATA_DIR="${S3REC_LEGACY_DATA_DIR:-$S3REC_MODULE_ROOT/legacy_data/$DATASET}"
S3REC_LEGACY_OUTPUT_DIR="${S3REC_LEGACY_OUTPUT_DIR:-$S3REC_MODULE_ROOT/legacy_output/${DATASET}_${TRAIN_DIR}}"
S3REC_LEGACY_PRETRAIN_STATE_DICT_PATH="${S3REC_LEGACY_PRETRAIN_STATE_DICT_PATH:-$S3REC_LEGACY_OUTPUT_DIR/${DATASET}-epochs-${S3REC_LEGACY_PRETRAIN_EPOCHS}.pt}"
S3REC_LEGACY_SUMMARY_FILE="${S3REC_LEGACY_SUMMARY_FILE:-$S3REC_LEGACY_OUTPUT_DIR/Finetune_sample-${DATASET}-${S3REC_LEGACY_PRETRAIN_EPOCHS}.summary.json}"
BERT4REC_SIGNATURE_CORE="${BERT4REC_SIGNATURE_CORE:-is-mp${BERT4REC_MASK_PROB}-sw${BERT4REC_PROP_SLIDING_WINDOW}-mlp${BERT4REC_MASKED_LM_PROB}-df${BERT4REC_DUPE_FACTOR}-mpps${BERT4REC_MAX_PREDICTIONS_PER_SEQ}-msl${MAXLEN}}"
BERT4REC_SIGNATURE="${BERT4REC_SIGNATURE:--${BERT4REC_SIGNATURE_CORE}}"
BERT4REC_RUN_SIGNATURE="${BERT4REC_RUN_SIGNATURE:-${BERT4REC_SIGNATURE}-${HIDDEN_UNITS}}"
BERT4REC_CONFIG_PATH="${BERT4REC_CONFIG_PATH:-$BERT4REC_CONFIG_DIR/bert_config_${DATASET}_${HIDDEN_UNITS}.json}"
BERT4REC_DATA_FILE_PREFIX="${BERT4REC_DATA_FILE_PREFIX:-${BERT4REC_DATA_DIR%/}/${DATASET}${BERT4REC_SIGNATURE}}"
BERT4REC_CHECKPOINT_BASE="${BERT4REC_CHECKPOINT_BASE:-$BERT4REC_OUTPUT_BASE_DIR/$DATASET}"
BERT4REC_CHECKPOINT_DIR="${BERT4REC_CHECKPOINT_DIR:-${BERT4REC_CHECKPOINT_BASE}${BERT4REC_RUN_SIGNATURE}}"
BERT4REC_SUMMARY_FILE="${BERT4REC_SUMMARY_FILE:-$BERT4REC_CHECKPOINT_DIR/training_summary.json}"
BERT4REC_EVAL_RESULTS_FILE="${BERT4REC_EVAL_RESULTS_FILE:-$BERT4REC_CHECKPOINT_DIR/eval_results.txt}"
BERT4REC_MODULE1_OUTPUT_DIR="${BERT4REC_MODULE1_OUTPUT_DIR:-$MODULE1_ROOT/output/$DATASET/$REC_MODEL}"
BERT4REC_MODULE1_SUMMARY_FILE="${BERT4REC_MODULE1_SUMMARY_FILE:-$BERT4REC_MODULE1_OUTPUT_DIR/training_summary.json}"
BERT4REC_MODULE1_EVAL_RESULTS_FILE="${BERT4REC_MODULE1_EVAL_RESULTS_FILE:-$BERT4REC_MODULE1_OUTPUT_DIR/eval_results.txt}"

if [[ -z "${STATE_DICT_PATH:-}" ]]; then
  if [[ "$REC_MODEL" == "sasrec" ]]; then
    STATE_DICT_PATH="$PYTHON_DIR/${DATASET}_${TRAIN_DIR}/SASRec.best.lr=${LR}.layer=${NUM_BLOCKS}.head=${NUM_HEADS}.hidden=${HIDDEN_UNITS}.maxlen=${MAXLEN}.pth"
  elif [[ "$REC_MODEL" == "s3rec" ]]; then
    if [[ "$S3REC_MODE" == "legacy_sampled" ]]; then
      STATE_DICT_PATH="$S3REC_LEGACY_OUTPUT_DIR/Finetune_sample-${DATASET}-${S3REC_LEGACY_PRETRAIN_EPOCHS}.pt"
    else
      STATE_DICT_PATH="$S3REC_MODULE_ROOT/output/${DATASET}_${TRAIN_DIR}/S3Rec.epoch=${NUM_EPOCHS}.lr=${LR}.layer=${NUM_BLOCKS}.head=${NUM_HEADS}.hidden=${HIDDEN_UNITS}.maxlen=${MAXLEN}.pt"
    fi
  elif [[ "$REC_MODEL" == "bert4rec" ]]; then
    STATE_DICT_PATH="$BERT4REC_CHECKPOINT_DIR"
  elif [[ "$REC_MODEL" == "gru4rec" ]]; then
    STATE_DICT_PATH="$GRU4REC_OUTPUT_DIR/gru4rec.hidden=${GRU4REC_HIDDEN_UNITS}.epoch=${GRU4REC_NUM_EPOCHS}.lr=${GRU4REC_LR}.pickle"
  elif [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
    STATE_DICT_PATH="$FENCR_MODEL_DIR"
  elif [[ "$REC_MODEL" == "narre" ]]; then
    STATE_DICT_PATH="$NARRE_CHECKPOINT_DIR/model.pt"
  elif [[ "$REC_MODEL" == "peter" ]]; then
    STATE_DICT_PATH="$PETER_CHECKPOINT_DIR/model.pt"
  elif [[ "$REC_MODEL" == "pepler" ]]; then
    STATE_DICT_PATH="$PEPLER_CHECKPOINT_DIR/model.pt"
  elif [[ "$REC_MODEL" == "xrec" ]]; then
    STATE_DICT_PATH="$XREC_CHECKPOINT_DIR/lightgcn.pt"
  elif [[ "$REC_MODEL" == "collm" ]]; then
    STATE_DICT_PATH="$COLLM_STAGE2_STATE_DICT_PATH"
  elif [[ "$REC_MODEL" == "pleaser" ]]; then
    STATE_DICT_PATH="$PLEASER_CHECKPOINT_PATH"
  elif [[ "$REC_MODEL" == "grefer" ]]; then
    STATE_DICT_PATH="$GREFER_CHECKPOINT_PATH"
  elif [[ "$REC_MODEL" == "random" || "$REC_MODEL" == "popularity" ]]; then
    STATE_DICT_PATH="$MODULE1_ROOT/output/$DATASET/$REC_MODEL"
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
stage_efficiency_add_metadata "s3rec_mode" "$S3REC_MODE"
stage_efficiency_add_metadata "sample_file" "$SAMPLE_FILE"
stage_efficiency_add_metadata "num_sampled_negatives" "$NUM_SAMPLED_NEGATIVES"
stage_efficiency_add_metadata "recommend_output_file" "${RECOMMEND_OUTPUT_FILE_TEMPLATE:-$RECOMMEND_OUTPUT_FILE}"
stage_efficiency_add_metadata "recommend_score_output_file" "${RECOMMEND_SCORE_OUTPUT_FILE_TEMPLATE:-$RECOMMEND_SCORE_OUTPUT_FILE}"
stage_efficiency_add_metadata "grefer_converter_device" "$GREFER_CONVERTER_DEVICE"
stage_efficiency_add_metadata "grefer_effective_device" "$GREFER_EFFECTIVE_DEVICE"

contains_stage() {
  local stage="$1"
  [[ " $STAGES " == *" $stage "* ]]
}

require_industrial_explainable_dataset() {
  if [[ "$DATASET" != "Industrial_and_Scientific" ]]; then
    echo "$REC_MODEL is currently wired only for DATASET=Industrial_and_Scientific" >&2
    exit 1
  fi
}

sync_module1_eval_outputs() {
  local source_dir="$1"
  local target_dir="$2"
  local label="$3"
  run_stage "module1:${label}-sync-output" bash -lc "
    set -euo pipefail
    mkdir -p $(printf '%q' "$target_dir")
    cp $(printf '%q' "$source_dir/training_summary.json") $(printf '%q' "$target_dir/training_summary.json")
    cp $(printf '%q' "$source_dir/eval_results.txt") $(printf '%q' "$target_dir/eval_results.txt")
    echo '[${label}-sync-output] summary -> '$(printf '%q' "$target_dir/training_summary.json")
    echo '[${label}-sync-output] eval -> '$(printf '%q' "$target_dir/eval_results.txt")
  "
}

sync_collm_checkpoint() {
  local base_dir="$1"
  local stable_path="$2"
  local label="$3"
  run_stage "module1:${label}-sync-checkpoint" bash -lc "
    set -euo pipefail
    base_dir=$(printf '%q' "$base_dir")
    stable_path=$(printf '%q' "$stable_path")
    latest_checkpoint=\$(find \"\$base_dir\" -maxdepth 2 -name 'checkpoint_best.pth' -printf '%T@ %p\n' | sort -nr | awk 'NR==1 {print \$2}')
    if [[ -z \"\$latest_checkpoint\" ]]; then
      echo 'no checkpoint_best.pth found under '"\$base_dir" >&2
      exit 1
    fi
    mkdir -p \"\$(dirname \"\$stable_path\")\"
    cp \"\$latest_checkpoint\" \"\$stable_path\"
    echo '[${label}-sync-checkpoint] source -> '\"\$latest_checkpoint\"
    echo '[${label}-sync-checkpoint] stable -> '\"\$stable_path\"
  "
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
  if [[ "$REC_MODEL" == "xrec" ]]; then
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:xrec-prepare" \
      "$PYTHON_BIN" "$XREC_MODULE_ROOT/prepare_module1_dataset.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_dir "$XREC_DATASET_DIR"
    return 0
  fi

  if [[ "$REC_MODEL" == "collm" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"
    return 0
  fi

  if [[ "$REC_MODEL" == "pleaser" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"
    return 0
  fi

  if [[ "$REC_MODEL" == "grefer" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:grefer-prepare-tabular" \
      bash -lc "cd '$GREFER_BASELINE_ROOT' && exec '$GREFER_PYTHON_BIN' prepare_industrial_amazon.py"

    if [[ "$DEVICE" != "$GREFER_CONVERTER_DEVICE" ]]; then
      echo "[grefer-transfer] requested DEVICE=$DEVICE but PyTorch CUDA runtime is unavailable in $GREFER_PYTHON_BIN; falling back to $GREFER_CONVERTER_DEVICE for converter"
    fi

    local split
    for split in trn val tst; do
      local grefer_total_csv="$GREFER_DATA_DIR/total_${split}.csv"
      local grefer_split_pkl="$GREFER_DATA_DIR/${split}.pkl"
      local grefer_data_pt="$GREFER_DATA_DIR/data_${split}.pt"
      local grefer_graph_bin="$GREFER_DATA_DIR/${split}_graph.bin"
      local grefer_pagelink_graph="$GREFER_GRAPH_DATASET_DIR/${GREFER_DATASET_NAME}_${split}.bin"
      local grefer_needs_convert=0
      local grefer_needs_graph=0

      if [[ ! -f "$grefer_data_pt" || "$grefer_total_csv" -nt "$grefer_data_pt" || "$grefer_split_pkl" -nt "$grefer_data_pt" || "$GREFER_DATA_DIR/user_profile.json" -nt "$grefer_data_pt" || "$GREFER_DATA_DIR/item_profile.json" -nt "$grefer_data_pt" ]]; then
        grefer_needs_convert=1
      fi

      if [[ ! -f "$grefer_graph_bin" || ! -f "$grefer_pagelink_graph" || "$grefer_data_pt" -nt "$grefer_graph_bin" || "$grefer_data_pt" -nt "$grefer_pagelink_graph" || "$grefer_split_pkl" -nt "$grefer_graph_bin" || "$grefer_split_pkl" -nt "$grefer_pagelink_graph" ]]; then
        grefer_needs_graph=1
      fi

      if [[ "$grefer_needs_convert" == "1" ]]; then
        run_stage "module1:grefer-convert-${split}" \
          bash -lc "cd '$GREFER_BASELINE_ROOT' && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") exec '$GREFER_PYTHON_BIN' code/converter.py \
            --dataset $(printf '%q' "$GREFER_DATASET_NAME") \
            --split $(printf '%q' "$split") \
            --text_encoder $(printf '%q' "$GREFER_TEXT_ENCODER") \
            --device $(printf '%q' "$GREFER_CONVERTER_DEVICE")"
      else
        echo "[grefer-transfer] reuse encoded data: $grefer_data_pt"
      fi

      if [[ "$grefer_needs_graph" == "1" ]]; then
        run_stage "module1:grefer-dgl-${split}" \
          bash -lc "cd '$GREFER_BASELINE_ROOT' && exec '$GREFER_PYTHON_BIN' code/dgl_extractor.py \
            --dataset $(printf '%q' "$GREFER_DATASET_NAME") \
            --split $(printf '%q' "$split")"
      else
        echo "[grefer-transfer] reuse graph data: $grefer_graph_bin"
      fi
    done
    return 0
  fi

  if [[ "$REC_MODEL" == "narre" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:narre-prepare" \
      "$PETER_PEPLER_PYTHON_BIN" "$NARRE_PREPARE_SCRIPT" \
        --dataset "$DATASET" \
        --module1-input-txt "$OUTPUT_TXT" \
        --output-dir "$NARRE_DATA_DIR"
    return 0
  fi

  if [[ "$REC_MODEL" == "peter" || "$REC_MODEL" == "pepler" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:${REC_MODEL}-prepare" \
      "$PETER_PEPLER_PYTHON_BIN" "$PETER_PEPLER_PREPARE_SCRIPT" \
        --dataset "$DATASET" \
        --module1-input-txt "$OUTPUT_TXT" \
        --output-dir "$PETER_PEPLER_DATA_DIR"
    return 0
  fi

  if [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
    require_industrial_explainable_dataset
    local meta_item_csv="$ROOT_DIR/code/module1/data/$DATASET/meta_item.csv"
    if [[ ! -f "$meta_item_csv" ]]; then
      echo "fencr meta item file not found: $meta_item_csv" >&2
      exit 1
    fi
    run_stage "module1:data-transfer" \
      "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --output_txt "$OUTPUT_TXT"

    run_stage "module1:prepare-sample-file" \
      "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$SAMPLE_FILE" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:${REC_MODEL}-prepare" \
      "$PYTHON_BIN" "$FENCR_MODULE_ROOT/prepare_module1_dataset.py" \
        --interact_csv "$INPUT_CSV" \
        --sample_file "$SAMPLE_FILE" \
        --output_dir "$FENCR_DATASET_DIR" \
        --negative_count "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"

    run_stage "module1:${REC_MODEL}-transfer" bash -lc "
      set -euo pipefail
      echo '[fencr-transfer] using existing prepared data: $(printf '%q' "$FENCR_DATASET_DIR")'
      echo '[fencr-transfer] internal model: $(printf '%q' "$FENCR_INTERNAL_MODEL_NAME")'
      exec $(printf '%q' "$PYTHON_BIN") $(printf '%q' "$FENCR_MODULE_ROOT/prepare_side_info.py") \
        --dataset_dir $(printf '%q' "$FENCR_DATASET_DIR") \
        --meta_item_csv $(printf '%q' "$meta_item_csv")
    "
    return 0
  fi

  if [[ "$REC_MODEL" == "gru4rec" ]]; then
    if [[ ! -f "$GRU4REC_TRAIN_FILE" || ! -f "$GRU4REC_TEST_FILE" || ! -f "$GRU4REC_SAMPLE_FILE" ]]; then
      if [[ "$DATASET" != "Industrial_and_Scientific" ]]; then
        echo "gru4rec prepared data missing and auto-prepare is only configured for DATASET=Industrial_and_Scientific" >&2
        exit 1
      fi
      run_stage "module1:gru4rec-prepare" \
        "$PYTHON_BIN" "$ROOT_DIR/comparison/recommendation_accuracy_baselines/prepare_industrial_scientific.py" \
          --negative-count "$NUM_SAMPLED_NEGATIVES" \
          --seed "$SEED"
    else
      run_stage "module1:gru4rec-transfer" bash -lc "
        set -euo pipefail
        echo '[gru4rec-transfer] using existing prepared data: $(printf '%q' "$GRU4REC_DATA_DIR")'
      "
    fi
    return 0
  fi

  if [[ "$REC_MODEL" == "s3rec" && "$S3REC_MODE" == "legacy_sampled" ]]; then
    run_stage "module1:s3rec-legacy-prepare" \
      "$PYTHON_BIN" "$S3REC_MODULE_ROOT/legacy_prepare.py" \
        --dataset "$DATASET" \
        --input_csv "$INPUT_CSV" \
        --meta_csv "$ROOT_DIR/code/module1/data/$DATASET/meta_item.csv" \
        --output_dir "$S3REC_LEGACY_DATA_DIR" \
        --min_interactions "$S3REC_LEGACY_MIN_INTERACTIONS" \
        --negative_count "$S3REC_LEGACY_NEGATIVE_COUNT" \
        --seed "$S3REC_LEGACY_PREPARE_SEED"
    return 0
  fi

  run_stage "module1:data-transfer" \
    "$PYTHON_BIN" "$PREPROCESS_DIR/data_transfer.py" \
      --dataset "$DATASET" \
      --input_csv "$INPUT_CSV" \
      --output_txt "$OUTPUT_TXT"

  run_stage "module1:prepare-sample-file" \
    "$PYTHON_BIN" "$MODULE1_ROOT/prepare_sample_file.py" \
      --input_txt "$OUTPUT_TXT" \
      --output_file "$SAMPLE_FILE" \
      --negative_count "$NUM_SAMPLED_NEGATIVES" \
      --seed "$SEED"

  if [[ "$REC_MODEL" == "bert4rec" ]]; then
    run_stage "module1:bert4rec-transfer" bash -lc "
      set -euo pipefail
      mkdir -p $(printf '%q' "$BERT4REC_DATA_DIR")
      cp $(printf '%q' "$OUTPUT_TXT") $(printf '%q' "$BERT4REC_DATA_DIR/$DATASET.txt")
      cp $(printf '%q' "$SAMPLE_FILE") $(printf '%q' "$BERT4REC_DATA_DIR/${DATASET}_sample.txt")
    "
  fi
}

run_pretrain() {
  if [[ "$REC_MODEL" == "s3rec" && "$S3REC_MODE" == "legacy_sampled" ]]; then
    run_stage "module1:s3rec-legacy-pretrain" \
      "$PYTHON_BIN" "$S3REC_MODULE_ROOT/legacy_pretrain.py" \
        --dataset "$DATASET" \
        --data_dir "$S3REC_LEGACY_DATA_DIR" \
        --output_dir "$S3REC_LEGACY_OUTPUT_DIR" \
        --hidden_size "$S3REC_LEGACY_HIDDEN_UNITS" \
        --num_hidden_layers "$S3REC_LEGACY_NUM_BLOCKS" \
        --num_attention_heads "$S3REC_LEGACY_NUM_HEADS" \
        --attention_probs_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
        --hidden_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
        --max_seq_length "$S3REC_LEGACY_MAXLEN" \
        --lr "$S3REC_LEGACY_LR" \
        --batch_size "$S3REC_LEGACY_BATCH_SIZE" \
        --epochs 200 \
        --seed "$SEED" \
        --pre_epochs "$S3REC_LEGACY_PRETRAIN_EPOCHS" \
        --pre_batch_size "$S3REC_LEGACY_PRETRAIN_BATCH_SIZE" \
        --gpu_id "$LEGACY_GPU_ID" \
        $([[ "$DEVICE" == "cpu" ]] && printf '%s' "--no_cuda")
    return 0
  fi

  echo "pretrain stage is not configured for REC_MODEL=$REC_MODEL"
}


run_train() {
  if [[ "$REC_MODEL" == "random" || "$REC_MODEL" == "popularity" ]]; then
    local baseline_output_dir="$MODULE1_ROOT/output/$DATASET/$REC_MODEL"
    run_stage "module1:${REC_MODEL}-train" \
      "$PYTHON_BIN" "$NON_PERSONALIZED_MODULE_ROOT/train.py" \
        --dataset "$DATASET" \
        --rec_model "$REC_MODEL" \
        --input_txt "$OUTPUT_TXT" \
        --sample_file "$SAMPLE_FILE" \
        --summary_file "$baseline_output_dir/training_summary.json" \
        --eval_results_file "$baseline_output_dir/eval_results.txt" \
        --num_eval_negatives "$NUM_SAMPLED_NEGATIVES" \
        --eval_topk 10 \
        --seed "$SEED"
    return 0
  fi

  if [[ "$REC_MODEL" == "xrec" ]]; then
    run_stage "module1:xrec-train" \
      bash -lc "cd '$XREC_BASELINE_ROOT/encoder' && mkdir -p $(printf '%q' "$XREC_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 exec '$XREC_PYTHON_BIN' train_encoder.py \
        --dataset $(printf '%q' "$XREC_DATASET") \
        --batch_size $(printf '%q' "$XREC_BATCH_SIZE") \
        --lr $(printf '%q' "$XREC_LR") \
        --weight_decay $(printf '%q' "$XREC_WEIGHT_DECAY") \
        --n_epochs $(printf '%q' "$XREC_NUM_EPOCHS") \
        --n_layers $(printf '%q' "$XREC_NUM_LAYERS") \
        --embedding_dim $(printf '%q' "$XREC_EMBEDDING_DIM") \
        --checkpoint_path $(printf '%q' "$STATE_DICT_PATH") \
        --summary_file $(printf '%q' "$XREC_CHECKPOINT_DIR/training_summary.json") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$DEVICE")"
    return 0
  fi

  if [[ "$REC_MODEL" == "collm" ]]; then
    require_industrial_explainable_dataset

    if [[ ! -f "$COLLM_SASREC_STATE_DICT_PATH" ]]; then
      run_stage "module1:collm-train-sasrec" \
        bash -lc "cd '$COLLM_BASELINE_ROOT' && mkdir -p $(printf '%q' "$COLLM_SASREC_OUTPUT_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") exec '$COLLM_PYTHON_BIN' train_industrial_sasrec.py \
          --data-dir $(printf '%q' "$COLLM_BASELINE_ROOT/data/Industrial_and_Scientific") \
          --output-dir $(printf '%q' "$COLLM_SASREC_OUTPUT_DIR") \
          --seed $(printf '%q' "$SEED")"
    else
      echo "[collm-train] reuse sasrec checkpoint: $COLLM_SASREC_STATE_DICT_PATH"
    fi

    if [[ ! -f "$COLLM_STAGE1_STATE_DICT_PATH" ]]; then
      run_stage "module1:collm-train-stage1" \
        bash -lc "cd '$COLLM_BASELINE_ROOT' && mkdir -p $(printf '%q' "$COLLM_STAGE1_OUTPUT_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") exec '$COLLM_PYTHON_BIN' train_collm_sasrec.py \
          --cfg-path $(printf '%q' "$COLLM_STAGE1_CONFIG_PATH")"
      sync_collm_checkpoint "$COLLM_STAGE1_OUTPUT_DIR" "$COLLM_STAGE1_STATE_DICT_PATH" "collm-stage1"
    else
      echo "[collm-train] reuse stage1 checkpoint: $COLLM_STAGE1_STATE_DICT_PATH"
    fi

    if [[ ! -f "$COLLM_STAGE2_STATE_DICT_PATH" ]]; then
      run_stage "module1:collm-train-stage2" \
        bash -lc "cd '$COLLM_BASELINE_ROOT' && mkdir -p $(printf '%q' "$COLLM_STAGE2_OUTPUT_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") exec '$COLLM_PYTHON_BIN' train_collm_sasrec.py \
          --cfg-path $(printf '%q' "$COLLM_STAGE2_CONFIG_PATH")"
      sync_collm_checkpoint "$COLLM_STAGE2_OUTPUT_DIR" "$COLLM_STAGE2_STATE_DICT_PATH" "collm-stage2"
    else
      echo "[collm-train] reuse stage2 checkpoint: $COLLM_STAGE2_STATE_DICT_PATH"
    fi

    run_stage "module1:collm-validate-checkpoint" \
      "$PYTHON_BIN" -c "from pathlib import Path; stage1 = Path(r'''$COLLM_STAGE1_STATE_DICT_PATH'''); stage2 = Path(r'''$COLLM_STAGE2_STATE_DICT_PATH'''); config = Path(r'''$COLLM_CONFIG_PATH'''); assert stage1.is_file(), f'missing stage1 checkpoint: {stage1}'; assert stage2.is_file(), f'missing stage2 checkpoint: {stage2}'; assert config.is_file(), f'missing config: {config}'; print(f'[collm-validate] stage1={stage1}'); print(f'[collm-validate] stage2={stage2}'); print(f'[collm-validate] config={config}')"
    return 0
  fi

  if [[ "$REC_MODEL" == "pleaser" ]]; then
    require_industrial_explainable_dataset
    if [[ ! -f "$PLEASER_CHECKPOINT_PATH" ]]; then
      local pleaser_cpu_flag=""
      if [[ "$DEVICE" == "cpu" ]]; then
        pleaser_cpu_flag="--cpu"
      fi
      run_stage "module1:pleaser-train" \
        bash -lc "cd '$PLEASER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$PLEASER_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") exec '$PLEASER_PYTHON_BIN' run_industrial_rec.py \
          --save-dir $(printf '%q' "$PLEASER_SAVE_DIR_NAME") \
          --max-epochs $(printf '%q' "$PLEASER_MAX_EPOCHS") \
          --train-batchsize $(printf '%q' "$PLEASER_TRAIN_BATCHSIZE") \
          --eval-batchsize $(printf '%q' "$PLEASER_EVAL_BATCHSIZE") \
          --dataloader-workers $(printf '%q' "$PLEASER_DATALOADER_WORKERS") \
          --learning-rate $(printf '%q' "$PLEASER_LEARNING_RATE") \
          --min-learning-rate $(printf '%q' "$PLEASER_MIN_LEARNING_RATE") \
          --weight-decay $(printf '%q' "$PLEASER_WEIGHT_DECAY") \
          --warmup-ratio $(printf '%q' "$PLEASER_WARMUP_RATIO") \
          --title-seq $(printf '%q' "$PLEASER_TITLE_SEQ") \
          --random-seed $(printf '%q' "$PLEASER_RANDOM_SEED") \
          --patience $(printf '%q' "$PLEASER_PATIENCE") \
          --limit-train-batches $(printf '%q' "$PLEASER_LIMIT_TRAIN_BATCHES") \
          --limit-val-batches $(printf '%q' "$PLEASER_LIMIT_VAL_BATCHES") \
          $pleaser_cpu_flag"
    else
      echo "[pleaser-train] reuse checkpoint: $PLEASER_CHECKPOINT_PATH"
    fi
    run_stage "module1:pleaser-validate-checkpoint" \
      "$PYTHON_BIN" -c "from pathlib import Path; checkpoint = Path(r'''$PLEASER_CHECKPOINT_PATH'''); assert checkpoint.is_file(), f'missing checkpoint: {checkpoint}'; print(f'[pleaser-validate] checkpoint={checkpoint}')"
    return 0
  fi

  if [[ "$REC_MODEL" == "grefer" ]]; then
    require_industrial_explainable_dataset
    if [[ "$DEVICE" != "$GREFER_EFFECTIVE_DEVICE" ]]; then
      echo "[grefer-train] requested DEVICE=$DEVICE but DGL CUDA is unavailable in $GREFER_PYTHON_BIN; falling back to $GREFER_EFFECTIVE_DEVICE"
    fi
    if [[ ! -f "$GREFER_CHECKPOINT_PATH" ]]; then
      run_stage "module1:grefer-train" \
        bash -lc "cd '$GREFER_PATH_RETRIEVER_ROOT' && mkdir -p $(printf '%q' "$GREFER_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") MPLCONFIGDIR=/tmp/mpl_grefer exec '$GREFER_PYTHON_BIN' train_linkpred.py \
          --dataset_dir $(printf '%q' "$GREFER_GRAPH_DATASET_DIR") \
          --dataset_name $(printf '%q' "$GREFER_DATASET_NAME") \
          --split trn \
          --device_id $(printf '%q' "$GREFER_DEVICE_ID") \
          --emb_dim $(printf '%q' "$GREFER_EMB_DIM") \
          --hidden_dim $(printf '%q' "$GREFER_HIDDEN_DIM") \
          --out_dim $(printf '%q' "$GREFER_OUT_DIM") \
          --link_pred_op $(printf '%q' "$GREFER_LINK_PRED_OP") \
          --lr $(printf '%q' "$GREFER_LR") \
          --num_epochs $(printf '%q' "$GREFER_NUM_EPOCHS") \
          --eval_interval $(printf '%q' "$GREFER_EVAL_INTERVAL") \
          --saved_model_dir $(printf '%q' "$GREFER_CHECKPOINT_DIR") \
          --save_model"
    else
      echo "[grefer-train] reuse checkpoint: $GREFER_CHECKPOINT_PATH"
    fi
    run_stage "module1:grefer-validate-checkpoint" \
      "$PYTHON_BIN" -c "from pathlib import Path; checkpoint = Path(r'''$GREFER_CHECKPOINT_PATH'''); graph_dir = Path(r'''$GREFER_GRAPH_DATASET_DIR'''); assert checkpoint.is_file(), f'missing checkpoint: {checkpoint}'; assert graph_dir.is_dir(), f'missing graph dataset dir: {graph_dir}'; print(f'[grefer-validate] checkpoint={checkpoint}'); print(f'[grefer-validate] graph_dataset_dir={graph_dir}')"
    return 0
  fi

  if [[ "$REC_MODEL" == "narre" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:narre-train" \
      bash -lc "cd '$NARRE_BASELINE_ROOT' && mkdir -p $(printf '%q' "$NARRE_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 exec '$PETER_PEPLER_PYTHON_BIN' train_module1.py \
        --dataset_path $(printf '%q' "$NARRE_DATA_DIR/dataset.pkl") \
        --output_dir $(printf '%q' "$NARRE_CHECKPOINT_DIR") \
        --epochs $(printf '%q' "$NARRE_NUM_EPOCHS") \
        --batch_size $(printf '%q' "$NARRE_BATCH_SIZE") \
        --log_interval $(printf '%q' "$NARRE_LOG_INTERVAL") \
        --device $(printf '%q' "$DEVICE") \
        --seed $(printf '%q' "$SEED")"
    return 0
  fi

  if [[ "$REC_MODEL" == "peter" ]]; then
    require_industrial_explainable_dataset
    local peter_args=(
      main.py
      --data_path "$PETER_PEPLER_DATA_DIR/reviews.pickle"
      --index_dir "$PETER_PEPLER_DATA_DIR/index"
      --checkpoint "${PETER_CHECKPOINT_DIR%/}/"
      --outf generated.txt
      --epochs "$PETER_NUM_EPOCHS"
      --batch_size "$PETER_BATCH_SIZE"
      --log_interval "$PETER_LOG_INTERVAL"
      --words "$PETER_WORDS"
    )
    local peter_args_str
    if [[ "$DEVICE" != "cpu" ]]; then
      peter_args+=(--cuda)
    fi
    if [[ "$PETER_ENABLE_MASK" == "1" ]]; then
      peter_args+=(--peter_mask)
    fi
    printf -v peter_args_str '%q ' "${peter_args[@]}"
    run_stage "module1:peter-train" \
      bash -lc "cd '$PETER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$PETER_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 exec '$PETER_PEPLER_PYTHON_BIN' ${peter_args_str}"
    return 0
  fi

  if [[ "$REC_MODEL" == "pepler" ]]; then
    require_industrial_explainable_dataset
    local pepler_variant
    pepler_variant="$(printf '%s' "$PEPLER_REG_VARIANT" | tr '[:upper:]' '[:lower:]')"
    if [[ "$pepler_variant" != "mf" && "$pepler_variant" != "mlp" ]]; then
      echo "unsupported PEPLER_REG_VARIANT: $PEPLER_REG_VARIANT (expected mf or mlp)" >&2
      exit 1
    fi
    local pepler_args=(
      reg.py
      --data_path "$PETER_PEPLER_DATA_DIR/reviews.pickle"
      --index_dir "$PETER_PEPLER_DATA_DIR/index"
      --model_name_or_path "$PEPLER_MODEL_NAME_OR_PATH"
      --checkpoint "${PEPLER_CHECKPOINT_DIR%/}/"
      --outf generated.txt
      --epochs "$PEPLER_NUM_EPOCHS"
      --batch_size "$PEPLER_BATCH_SIZE"
      --log_interval "$PEPLER_LOG_INTERVAL"
      --words "$PEPLER_WORDS"
    )
    local pepler_args_str
    if [[ "$DEVICE" != "cpu" ]]; then
      pepler_args+=(--cuda)
    fi
    if [[ "$pepler_variant" == "mf" ]]; then
      pepler_args+=(--use_mf)
    fi
    printf -v pepler_args_str '%q ' "${pepler_args[@]}"
    run_stage "module1:pepler-train" \
      bash -lc "cd '$PEPLER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$PEPLER_CHECKPOINT_DIR") && PYTHONUNBUFFERED=1 PYTHONPATH=$(printf '%q' "$PETER_PEPLER_PYTHONPATH") exec '$PETER_PEPLER_PYTHON_BIN' ${pepler_args_str}"
    return 0
  fi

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
      --sample_file "$SAMPLE_FILE"
      --checkpoint_path "$STATE_DICT_PATH"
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

  if [[ "$REC_MODEL" == "s3rec" ]]; then
    if [[ "$S3REC_MODE" == "legacy_sampled" ]]; then
      run_stage "module1:s3rec-legacy-finetune-sampled" \
        "$PYTHON_BIN" "$S3REC_MODULE_ROOT/legacy_train_sampled.py" \
          --dataset "$DATASET" \
          --data_dir "$S3REC_LEGACY_DATA_DIR" \
          --output_dir "$S3REC_LEGACY_OUTPUT_DIR" \
          --ckp "$S3REC_LEGACY_PRETRAIN_EPOCHS" \
          --hidden_size "$S3REC_LEGACY_HIDDEN_UNITS" \
          --num_hidden_layers "$S3REC_LEGACY_NUM_BLOCKS" \
          --num_attention_heads "$S3REC_LEGACY_NUM_HEADS" \
          --attention_probs_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
          --hidden_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
          --max_seq_length "$S3REC_LEGACY_MAXLEN" \
          --lr "$S3REC_LEGACY_LR" \
          --batch_size "$S3REC_LEGACY_BATCH_SIZE" \
          --epochs "$S3REC_LEGACY_NUM_EPOCHS" \
          --seed "$SEED" \
          --gpu_id "$LEGACY_GPU_ID" \
          $([[ "$DEVICE" == "cpu" ]] && printf '%s' "--no_cuda") \
          --pretrained_path "$S3REC_LEGACY_PRETRAIN_STATE_DICT_PATH" \
          --checkpoint_path "$STATE_DICT_PATH"
      return 0
    fi

    run_stage "module1:train" \
      "$PYTHON_BIN" "$S3REC_MODULE_ROOT/train.py" \
        --dataset "$DATASET" \
        --input_txt "$OUTPUT_TXT" \
        --output_dir "$S3REC_MODULE_ROOT/output/${DATASET}_${TRAIN_DIR}" \
        --checkpoint_path "$STATE_DICT_PATH" \
        --pretrained_path "${S3REC_PRETRAINED_PATH:-}" \
        --batch_size "$BATCH_SIZE" \
        --lr "$LR" \
        --maxlen "$MAXLEN" \
        --hidden_units "$HIDDEN_UNITS" \
        --num_blocks "$NUM_BLOCKS" \
        --num_heads "$NUM_HEADS" \
        --dropout_rate "$DROPOUT_RATE" \
        --num_epochs "$NUM_EPOCHS" \
        --l2_emb "$L2_EMB" \
        --device "$DEVICE" \
        --sample_file "$SAMPLE_FILE"
    return 0
  fi

  if [[ "$REC_MODEL" == "bert4rec" ]]; then
    run_stage "module1:bert4rec-write-config" \
      "$PYTHON_BIN" "$BERT4REC_MODULE_ROOT/write_config.py" \
        --input_txt "$OUTPUT_TXT" \
        --output_file "$BERT4REC_CONFIG_PATH" \
        --max_seq_length "$MAXLEN" \
        --hidden_size "$HIDDEN_UNITS" \
        --num_hidden_layers "$NUM_BLOCKS" \
        --num_attention_heads "$NUM_HEADS" \
        --dropout_rate "$DROPOUT_RATE"

    run_stage "module1:bert4rec-gen-data" \
      bash -lc "cd '$BERT4REC_BASELINE_ROOT' && exec '$BERT4REC_PYTHON_BIN' gen_data_fin.py \
        --dataset_name=$(printf '%q' "$DATASET") \
        --data_dir=$(printf '%q' "${BERT4REC_DATA_DIR%/}/") \
        --max_seq_length=$(printf '%q' "$MAXLEN") \
        --max_predictions_per_seq=$(printf '%q' "$BERT4REC_MAX_PREDICTIONS_PER_SEQ") \
        --mask_prob=$(printf '%q' "$BERT4REC_MASK_PROB") \
        --dupe_factor=$(printf '%q' "$BERT4REC_DUPE_FACTOR") \
        --masked_lm_prob=$(printf '%q' "$BERT4REC_MASKED_LM_PROB") \
        --prop_sliding_window=$(printf '%q' "$BERT4REC_PROP_SLIDING_WINDOW") \
        --signature=$(printf '%q' "$BERT4REC_SIGNATURE") \
        --pool_size=$(printf '%q' "$BERT4REC_POOL_SIZE")"

    run_stage "module1:bert4rec-train" \
      bash -lc "cd '$BERT4REC_BASELINE_ROOT' && CUDA_VISIBLE_DEVICES=$(printf '%q' "$BERT4REC_CUDA_VISIBLE_DEVICES") exec '$BERT4REC_PYTHON_BIN' run.py \
        --train_input_file=$(printf '%q' "${BERT4REC_DATA_FILE_PREFIX}.train.tfrecord") \
        --test_input_file=$(printf '%q' "${BERT4REC_DATA_FILE_PREFIX}.test.tfrecord") \
        --vocab_filename=$(printf '%q' "${BERT4REC_DATA_FILE_PREFIX}.vocab") \
        --user_history_filename=$(printf '%q' "${BERT4REC_DATA_FILE_PREFIX}.his") \
        --checkpointDir=$(printf '%q' "$BERT4REC_CHECKPOINT_BASE") \
        --signature=$(printf '%q' "$BERT4REC_RUN_SIGNATURE") \
        --do_train=True \
        --do_eval=True \
        --bert_config_file=$(printf '%q' "$BERT4REC_CONFIG_PATH") \
        --batch_size=$(printf '%q' "$BATCH_SIZE") \
        --max_seq_length=$(printf '%q' "$MAXLEN") \
        --max_predictions_per_seq=$(printf '%q' "$BERT4REC_MAX_PREDICTIONS_PER_SEQ") \
        --num_train_steps=$(printf '%q' "$BERT4REC_NUM_TRAIN_STEPS") \
        --num_warmup_steps=$(printf '%q' "$BERT4REC_NUM_WARMUP_STEPS") \
        --save_checkpoints_steps=$(printf '%q' "$BERT4REC_SAVE_CHECKPOINTS_STEPS") \
        --learning_rate=$(printf '%q' "$LR")"

    run_stage "module1:bert4rec-export-summary" \
      "$PYTHON_BIN" "$BERT4REC_MODULE_ROOT/export_summary.py" \
        --dataset "$DATASET" \
        --checkpoint_dir "$STATE_DICT_PATH" \
        --summary_file "$BERT4REC_SUMMARY_FILE"

    run_stage "module1:bert4rec-sync-output" \
      bash -lc "set -euo pipefail
        mkdir -p $(printf '%q' "$BERT4REC_MODULE1_OUTPUT_DIR")
        cp $(printf '%q' "$BERT4REC_SUMMARY_FILE") $(printf '%q' "$BERT4REC_MODULE1_SUMMARY_FILE")
        if [[ -f $(printf '%q' "$BERT4REC_EVAL_RESULTS_FILE") ]]; then
          cp $(printf '%q' "$BERT4REC_EVAL_RESULTS_FILE") $(printf '%q' "$BERT4REC_MODULE1_EVAL_RESULTS_FILE")
        fi
        echo '[bert4rec-sync-output] summary -> '$(printf '%q' "$BERT4REC_MODULE1_SUMMARY_FILE")
        if [[ -f $(printf '%q' "$BERT4REC_MODULE1_EVAL_RESULTS_FILE") ]]; then
          echo '[bert4rec-sync-output] eval -> '$(printf '%q' "$BERT4REC_MODULE1_EVAL_RESULTS_FILE")
        fi"
    return 0
  fi

  if [[ "$REC_MODEL" == "gru4rec" ]]; then
    local gru4rec_device="cpu"
    local gru4rec_visible_devices=""
    local gru4rec_theano_flags="device=cpu,floatX=float32,mode=FAST_RUN,optimizer_excluding=local_dnn_reduction:local_cudnn_maxandargmax:local_dnn_argmax"
    local gru4rec_store_flag="--sample_store_on_cpu"
    if [[ "$GRU4REC_FORCE_CPU" != "1" && "$DEVICE" != "cpu" ]]; then
      gru4rec_device="cuda${LEGACY_GPU_ID}"
      gru4rec_visible_devices="$LEGACY_GPU_ID"
      gru4rec_theano_flags="device=${gru4rec_device},floatX=float32,mode=FAST_RUN,optimizer_excluding=local_dnn_reduction:local_cudnn_maxandargmax:local_dnn_argmax"
      gru4rec_store_flag=""
    fi

    run_stage "module1:gru4rec-train" \
      bash -lc "cd '$ROOT_DIR' && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$gru4rec_visible_devices") THEANO_FLAGS=$(printf '%q' "$gru4rec_theano_flags") GRU4REC_DISABLE_CUSTOM_OPT=$(printf '%q' "$GRU4REC_DISABLE_CUSTOM_OPT") GRU4REC_DISABLE_CUSTOM_OP=$(printf '%q' "$GRU4REC_DISABLE_CUSTOM_OPT") exec '$GRU4REC_PYTHON_BIN' $(printf '%q' "$GRU4REC_MODULE_ROOT/train.py") \
        --dataset $(printf '%q' "$DATASET") \
        --train_file $(printf '%q' "$GRU4REC_TRAIN_FILE") \
        --test_file $(printf '%q' "$GRU4REC_TEST_FILE") \
        --model_path $(printf '%q' "$STATE_DICT_PATH") \
        --summary_file $(printf '%q' "$GRU4REC_SUMMARY_FILE") \
        --hidden_units $(printf '%q' "$GRU4REC_HIDDEN_UNITS") \
        --num_epochs $(printf '%q' "$GRU4REC_NUM_EPOCHS") \
        --batch_size $(printf '%q' "$GRU4REC_BATCH_SIZE") \
        --learning_rate $(printf '%q' "$GRU4REC_LR") \
        --dropout_p_embed $(printf '%q' "$GRU4REC_DROPOUT_P_EMBED") \
        --dropout_p_hidden $(printf '%q' "$GRU4REC_DROPOUT_P_HIDDEN") \
        --momentum $(printf '%q' "$GRU4REC_MOMENTUM") \
        --n_sample $(printf '%q' "$GRU4REC_N_SAMPLE") \
        --sample_alpha $(printf '%q' "$GRU4REC_SAMPLE_ALPHA") \
        --bpreg $(printf '%q' "$GRU4REC_BPREG") \
        --logq $(printf '%q' "$GRU4REC_LOGQ") \
        --loss $(printf '%q' "$GRU4REC_LOSS") \
        --final_act $(printf '%q' "$GRU4REC_FINAL_ACT") \
        --constrained_embedding $(printf '%q' "$GRU4REC_CONSTRAINED_EMBEDDING") \
        --embedding $(printf '%q' "$GRU4REC_EMBEDDING") \
        --adapt $(printf '%q' "$GRU4REC_ADAPT") \
        --sample_store_size $(printf '%q' "$GRU4REC_SAMPLE_STORE_SIZE") \
        $gru4rec_store_flag \
        --seed $(printf '%q' "$SEED")"
    return 0
  fi

  if [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
    local fencr_cuda_arg=""
    if [[ "$DEVICE" != "cpu" ]]; then
      fencr_cuda_arg="$LEGACY_GPU_ID"
    fi

    local fencr_cmd=(
      "$FENCR_PYTHON_BIN" main.py
      --model_name "$FENCR_INTERNAL_MODEL_NAME"
      --dataset "$FENCR_DATASET"
      --cuda "$fencr_cuda_arg"
      --random_seed "$SEED"
      --lr "$FENCR_LR"
      --l2 "$FENCR_L2"
      --batch_size "$FENCR_BATCH_SIZE"
      --eval_batch_size "$FENCR_EVAL_BATCH_SIZE"
      --es_patience "$FENCR_ES_PATIENCE"
      --max_epochs "$FENCR_MAX_EPOCHS"
      --min_epochs "$FENCR_MIN_EPOCHS"
      --val_metrics "$FENCR_VAL_METRICS"
      --test_metrics "$FENCR_TEST_METRICS"
      --val_sample_n "$FENCR_VAL_SAMPLE_N"
      --test_sample_n "$FENCR_TEST_SAMPLE_N"
      --vec_size "$FENCR_VEC_SIZE"
      --num_workers "$FENCR_NUM_WORKERS"
    )

    if [[ "$REC_MODEL" == "fencr" ]]; then
      fencr_cmd+=(
        --latent_dim "$FENCR_LATENT_DIM"
        --bucket_size "$FENCR_BUCKET_SIZE"
        --layers "$FENCR_LAYERS"
        --att_size "$FENCR_ATT_SIZE"
        --r_logic "$FENCR_R_LOGIC"
        --output_strategy "$FENCR_OUTPUT_STRATEGY"
        --loss_sum "$FENCR_LOSS_SUM"
        --adaptive_loss "$FENCR_ADAPTIVE_LOSS"
        --hidden_size "$FENCR_HIDDEN_SIZE"
        --enable_f "$FENCR_ENABLE_F"
      )
    fi

    local fencr_args_str
    printf -v fencr_args_str '%q ' "${fencr_cmd[@]}"

    run_stage "module1:${REC_MODEL}-train" \
      bash -lc "cd '$FENCR_BASELINE_ROOT' && PYTHONUNBUFFERED=1 exec ${fencr_args_str}"

    run_stage "module1:${REC_MODEL}-export-summary" \
      "$PYTHON_BIN" "$FENCR_MODULE_ROOT/export_summary.py" \
        --dataset "$DATASET" \
        --rec_model "$REC_MODEL" \
        --model_name "$FENCR_INTERNAL_MODEL_NAME" \
        --fencr_dataset "$FENCR_DATASET" \
        --model_root "$FENCR_MODEL_DIR" \
        --summary_file "$FENCR_SUMMARY_FILE" \
        --eval_results_file "$FENCR_EVAL_RESULTS_FILE" \
        --log_copy_file "$FENCR_LOG_COPY_FILE" \
        --metrics_copy_file "$FENCR_METRICS_COPY_FILE" \
        --hparams_copy_file "$FENCR_HPARAMS_COPY_FILE"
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
      --l2_emb "$L2_EMB" \
      --sample_file "$SAMPLE_FILE"
}


run_recommend() {
  if [[ "$REC_MODEL" == "random" || "$REC_MODEL" == "popularity" ]]; then
    run_stage "module1:${REC_MODEL}-recommend-top${TOPK}" \
      "$PYTHON_BIN" "$NON_PERSONALIZED_MODULE_ROOT/recommend.py" \
        --dataset "$DATASET" \
        --rec_model "$REC_MODEL" \
        --input_txt "$OUTPUT_TXT" \
        --sample_file "$SAMPLE_FILE" \
        --output_file "$RECOMMEND_OUTPUT_FILE" \
        --score_output_file "$RECOMMEND_SCORE_OUTPUT_FILE" \
        --topk "$TOPK" \
        --num_sampled_negatives "$NUM_SAMPLED_NEGATIVES" \
        --seed "$SEED"
    return 0
  fi

  if [[ "$REC_MODEL" == "xrec" ]]; then
    run_stage "module1:xrec-recommend-top${TOPK}" \
      bash -lc "cd '$XREC_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && exec '$XREC_PYTHON_BIN' '$XREC_MODULE_ROOT/evaluate_module1_ranking.py' \
        --dataset $(printf '%q' "$DATASET") \
        --dataset_dir $(printf '%q' "$XREC_DATASET_DIR") \
        --checkpoint_path $(printf '%q' "$STATE_DICT_PATH") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$DEVICE")"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$XREC_MODULE1_OUTPUT_DIR" "xrec"
    return 0
  fi

  if [[ "$REC_MODEL" == "collm" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:collm-recommend-top${TOPK}" \
      bash -lc "cd '$ROOT_DIR' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") MPLCONFIGDIR=/tmp/mpl_plot exec '$COLLM_PYTHON_BIN' '$COLLM_MODULE_ROOT/evaluate_module1_ranking.py' \
        --dataset $(printf '%q' "$DATASET") \
        --config $(printf '%q' "$COLLM_CONFIG_PATH") \
        --checkpoint $(printf '%q' "$STATE_DICT_PATH") \
        --stage1_checkpoint $(printf '%q' "$COLLM_STAGE1_STATE_DICT_PATH") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --batch_size $(printf '%q' "$COLLM_BATCH_SIZE") \
        --log_every $(printf '%q' "$COLLM_LOG_EVERY") \
        --test_user_sample_ratio $(printf '%q' "$COLLM_TEST_USER_SAMPLE_RATIO") \
        --seed $(printf '%q' "$SEED")"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$COLLM_MODULE1_OUTPUT_DIR" "collm"
    return 0
  fi

  if [[ "$REC_MODEL" == "pleaser" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:pleaser-recommend-top${TOPK}" \
      bash -lc "cd '$PLEASER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") MPLCONFIGDIR=/tmp/mpl_pleaser exec '$PLEASER_PYTHON_BIN' '$PLEASER_MODULE_ROOT/evaluate_module1_ranking.py' \
        --dataset $(printf '%q' "$DATASET") \
        --checkpoint $(printf '%q' "$STATE_DICT_PATH") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --batch_size $(printf '%q' "$PLEASER_EVAL_BATCHSIZE") \
        --title_batch_size $(printf '%q' "$PLEASER_TITLE_BATCH_SIZE") \
        --title_seq $(printf '%q' "$PLEASER_TITLE_SEQ") \
        --limit_users $(printf '%q' "$PLEASER_LIMIT_USERS") \
        --seed $(printf '%q' "$PLEASER_RANDOM_SEED") \
        --device $(printf '%q' "$DEVICE")"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$PLEASER_MODULE1_OUTPUT_DIR" "pleaser"
    return 0
  fi

  if [[ "$REC_MODEL" == "grefer" ]]; then
    require_industrial_explainable_dataset
    if [[ "$DEVICE" != "$GREFER_EFFECTIVE_DEVICE" ]]; then
      echo "[grefer-recommend] requested DEVICE=$DEVICE but DGL CUDA is unavailable in $GREFER_PYTHON_BIN; falling back to $GREFER_EFFECTIVE_DEVICE"
    fi
    run_stage "module1:grefer-recommend-top${TOPK}" \
      bash -lc "cd '$ROOT_DIR' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$LEGACY_GPU_ID") MPLCONFIGDIR=/tmp/mpl_grefer exec '$GREFER_PYTHON_BIN' '$GREFER_MODULE_ROOT/evaluate_module1_ranking.py' \
        --dataset $(printf '%q' "$DATASET") \
        --model_path $(printf '%q' "$STATE_DICT_PATH") \
        --graph_dataset_dir $(printf '%q' "$GREFER_GRAPH_DATASET_DIR") \
        --grefer_data_dir $(printf '%q' "$GREFER_DATA_DIR") \
        --grefer_dataset_name $(printf '%q' "$GREFER_DATASET_NAME") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --emb_dim $(printf '%q' "$GREFER_EMB_DIM") \
        --hidden_dim $(printf '%q' "$GREFER_HIDDEN_DIM") \
        --out_dim $(printf '%q' "$GREFER_OUT_DIM") \
        --link_pred_op $(printf '%q' "$GREFER_LINK_PRED_OP") \
        --limit_users $(printf '%q' "$GREFER_LIMIT_USERS") \
        --log_every $(printf '%q' "$GREFER_LOG_EVERY") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$GREFER_EFFECTIVE_DEVICE")"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$GREFER_MODULE1_OUTPUT_DIR" "grefer"
    return 0
  fi

  if [[ "$REC_MODEL" == "fencr" || "$REC_MODEL" == "bpr" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:${REC_MODEL}-recommend-top${TOPK}" \
      bash -lc "cd '$FENCR_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && exec '$FENCR_PYTHON_BIN' '$FENCR_MODULE_ROOT/evaluate_module1_ranking.py' \
        --dataset $(printf '%q' "$DATASET") \
        --rec_model $(printf '%q' "$REC_MODEL") \
        --model_name $(printf '%q' "$FENCR_INTERNAL_MODEL_NAME") \
        --fencr_dataset $(printf '%q' "$FENCR_DATASET") \
        --model_root $(printf '%q' "$FENCR_MODEL_DIR") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --device $(printf '%q' "$DEVICE")"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$FENCR_MODULE1_OUTPUT_DIR" "$REC_MODEL"
    return 0
  fi

  if [[ "$REC_MODEL" == "narre" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:narre-recommend-top${TOPK}" \
      bash -lc "cd '$NARRE_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && exec '$PETER_PEPLER_PYTHON_BIN' evaluate_module1_ranking.py \
        --dataset $(printf '%q' "$DATASET") \
        --model_path $(printf '%q' "$STATE_DICT_PATH") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$DEVICE") \
        --rec_model narre"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$NARRE_MODULE1_OUTPUT_DIR" "narre"
    return 0
  fi

  if [[ "$REC_MODEL" == "peter" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:peter-recommend-top${TOPK}" \
      bash -lc "cd '$PETER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && exec '$PETER_PEPLER_PYTHON_BIN' evaluate_module1_ranking.py \
        --dataset $(printf '%q' "$DATASET") \
        --reviews_path $(printf '%q' "$PETER_PEPLER_DATA_DIR/reviews.pickle") \
        --model_path $(printf '%q' "$STATE_DICT_PATH") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$DEVICE") \
        --rec_model peter"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$PETER_MODULE1_OUTPUT_DIR" "peter"
    return 0
  fi

  if [[ "$REC_MODEL" == "pepler" ]]; then
    require_industrial_explainable_dataset
    run_stage "module1:pepler-recommend-top${TOPK}" \
      bash -lc "cd '$PEPLER_BASELINE_ROOT' && mkdir -p $(printf '%q' "$RECOMMEND_DIR") && PYTHONPATH=$(printf '%q' "$PETER_PEPLER_PYTHONPATH") exec '$PETER_PEPLER_PYTHON_BIN' evaluate_module1_ranking.py \
        --dataset $(printf '%q' "$DATASET") \
        --reviews_path $(printf '%q' "$PETER_PEPLER_DATA_DIR/reviews.pickle") \
        --model_path $(printf '%q' "$STATE_DICT_PATH") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --output_dir $(printf '%q' "$RECOMMEND_DIR") \
        --eval_topk $(printf '%q' "$TOPK") \
        --num_eval_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --seed $(printf '%q' "$SEED") \
        --device $(printf '%q' "$DEVICE") \
        --rec_model pepler"
    sync_module1_eval_outputs "$RECOMMEND_DIR" "$PEPLER_MODULE1_OUTPUT_DIR" "pepler"
    return 0
  fi

  if [[ "$REC_MODEL" == "sasrec" ]]; then
    local args=(
      --dataset "$DATASET"
      --device "$DEVICE"
      --topk "$TOPK"
      --state_dict_path "$STATE_DICT_PATH"
      --output_file "$RECOMMEND_OUTPUT_FILE"
      --score_output_file "$RECOMMEND_SCORE_OUTPUT_FILE"
      --sample_file "$SAMPLE_FILE"
      --num_sampled_negatives "$NUM_SAMPLED_NEGATIVES"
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

  if [[ "$REC_MODEL" == "s3rec" ]]; then
    if [[ "$S3REC_MODE" == "legacy_sampled" ]]; then
      run_stage "module1:s3rec-legacy-sampled-recommend-top${TOPK}" \
        "$PYTHON_BIN" "$S3REC_MODULE_ROOT/legacy_recommend.py" \
          --dataset "$DATASET" \
          --data_dir "$S3REC_LEGACY_DATA_DIR" \
          --output_file "$RECOMMEND_OUTPUT_FILE" \
          --score_output_file "$RECOMMEND_SCORE_OUTPUT_FILE" \
          --state_dict_path "$STATE_DICT_PATH" \
          --candidate_mode "sampled" \
          --topk "$TOPK" \
          --hidden_size "$S3REC_LEGACY_HIDDEN_UNITS" \
          --num_hidden_layers "$S3REC_LEGACY_NUM_BLOCKS" \
          --num_attention_heads "$S3REC_LEGACY_NUM_HEADS" \
          --attention_probs_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
          --hidden_dropout_prob "$S3REC_LEGACY_DROPOUT_RATE" \
          --max_seq_length "$S3REC_LEGACY_MAXLEN" \
          --batch_size "$S3REC_LEGACY_BATCH_SIZE" \
          --seed "$SEED" \
          --gpu_id "$LEGACY_GPU_ID" \
          $([[ "$DEVICE" == "cpu" ]] && printf '%s' "--no_cuda")
      return 0
    fi

    run_stage "module1:recommend-top${TOPK}" \
      "$PYTHON_BIN" "$S3REC_MODULE_ROOT/recommend.py" \
        --dataset "$DATASET" \
        --input_txt "$OUTPUT_TXT" \
        --device "$DEVICE" \
        --topk "$TOPK" \
        --state_dict_path "$STATE_DICT_PATH" \
        --output_file "$RECOMMEND_OUTPUT_FILE" \
        --score_output_file "$RECOMMEND_SCORE_OUTPUT_FILE" \
        --sample_file "$SAMPLE_FILE" \
        --maxlen "$MAXLEN" \
        --hidden_units "$HIDDEN_UNITS" \
        --num_blocks "$NUM_BLOCKS" \
        --num_heads "$NUM_HEADS" \
        --dropout_rate "$DROPOUT_RATE"
    return 0
  fi

  if [[ "$REC_MODEL" == "bert4rec" ]]; then
    run_stage "module1:bert4rec-recommend-top${TOPK}" \
      bash -lc "CUDA_VISIBLE_DEVICES=$(printf '%q' "$BERT4REC_CUDA_VISIBLE_DEVICES") exec '$BERT4REC_PYTHON_BIN' $(printf '%q' "$BERT4REC_MODULE_ROOT/recommend.py") \
        --dataset $(printf '%q' "$DATASET") \
        --input_txt $(printf '%q' "$OUTPUT_TXT") \
        --state_dict_path $(printf '%q' "$STATE_DICT_PATH") \
        --bert_config_file $(printf '%q' "$BERT4REC_CONFIG_PATH") \
        --vocab_file $(printf '%q' "${BERT4REC_DATA_FILE_PREFIX}.vocab") \
        --output_file $(printf '%q' "$RECOMMEND_OUTPUT_FILE") \
        --score_output_file $(printf '%q' "$RECOMMEND_SCORE_OUTPUT_FILE") \
        --sample_file $(printf '%q' "$SAMPLE_FILE") \
        --num_sampled_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES") \
        --topk $(printf '%q' "$TOPK") \
        --batch_size $(printf '%q' "$BATCH_SIZE") \
        --seed $(printf '%q' "$SEED")"
    return 0
  fi

  if [[ "$REC_MODEL" == "gru4rec" ]]; then
    local gru4rec_device="cpu"
    local gru4rec_visible_devices=""
    local gru4rec_theano_flags="device=cpu,floatX=float32,mode=FAST_RUN,optimizer_excluding=local_dnn_reduction:local_cudnn_maxandargmax:local_dnn_argmax"
    if [[ "$GRU4REC_FORCE_CPU" != "1" && "$DEVICE" != "cpu" ]]; then
      gru4rec_device="cuda${LEGACY_GPU_ID}"
      gru4rec_visible_devices="$LEGACY_GPU_ID"
      gru4rec_theano_flags="device=${gru4rec_device},floatX=float32,mode=FAST_RUN,optimizer_excluding=local_dnn_reduction:local_cudnn_maxandargmax:local_dnn_argmax"
    fi

    run_stage "module1:gru4rec-recommend-top${TOPK}" \
      bash -lc "cd '$ROOT_DIR' && PYTHONUNBUFFERED=1 CUDA_VISIBLE_DEVICES=$(printf '%q' "$gru4rec_visible_devices") THEANO_FLAGS=$(printf '%q' "$gru4rec_theano_flags") GRU4REC_DISABLE_CUSTOM_OPT=$(printf '%q' "$GRU4REC_DISABLE_CUSTOM_OPT") GRU4REC_DISABLE_CUSTOM_OP=$(printf '%q' "$GRU4REC_DISABLE_CUSTOM_OPT") exec '$GRU4REC_PYTHON_BIN' $(printf '%q' "$GRU4REC_MODULE_ROOT/recommend.py") \
        --dataset $(printf '%q' "$DATASET") \
        --test_file $(printf '%q' "$GRU4REC_TEST_FILE") \
        --sample_file $(printf '%q' "$GRU4REC_SAMPLE_FILE") \
        --state_dict_path $(printf '%q' "$STATE_DICT_PATH") \
        --output_file $(printf '%q' "$RECOMMEND_OUTPUT_FILE") \
        --score_output_file $(printf '%q' "$RECOMMEND_SCORE_OUTPUT_FILE") \
        --topk $(printf '%q' "$TOPK") \
        --batch_size $(printf '%q' "$GRU4REC_BATCH_SIZE") \
        --num_sampled_negatives $(printf '%q' "$NUM_SAMPLED_NEGATIVES")"
    return 0
  fi

  run_stage "module1:recommend-top${TOPK}" \
    "$PYTHON_BIN" "$MF_ROOT/recommend.py" \
      --dataset "$DATASET" \
      --input_txt "$OUTPUT_TXT" \
      --state_dict_path "$STATE_DICT_PATH" \
      --output_file "$RECOMMEND_OUTPUT_FILE" \
      --topk "$TOPK" \
      --sample_file "$SAMPLE_FILE" \
      --num_sampled_negatives "$NUM_SAMPLED_NEGATIVES"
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
  local has_legacy_summary=0
  if [[ "$REC_MODEL" == "s3rec" && "$S3REC_MODE" == "legacy_sampled" ]]; then
    if [[ -f "$S3REC_LEGACY_SUMMARY_FILE" ]]; then
      echo "[publish] legacy s3rec summary available: $S3REC_LEGACY_SUMMARY_FILE"
      has_legacy_summary=1
    else
      echo "legacy s3rec summary not found: $S3REC_LEGACY_SUMMARY_FILE" >&2
    fi
  fi

  local source_file="$RECOMMEND_OUTPUT_FILE"
  if [[ ! -f "$source_file" ]]; then
    if [[ "$has_legacy_summary" == "1" ]]; then
      return 0
    fi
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

if contains_stage "pretrain"; then
  run_pretrain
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
