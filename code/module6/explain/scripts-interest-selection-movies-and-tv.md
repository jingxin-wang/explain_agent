cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Movies_and_TV
USER_TOP_PCT=0.2
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
SELECTED_INTEREST_TOPK=2
EMBEDDING_CANDIDATE_POOL=4
EMBEDDING_MODEL_PATH="BAAI/bge-small-en-v1.5"
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_ROOT="outputs/$DATASET/user_interest_selection"
EVAL_ROOT="evaluate-result/$DATASET/user_interest_selection"

# optional cleanup
# rm -rf "$OUTPUT_ROOT/all-interests-and-item-feature"
# rm -rf "$OUTPUT_ROOT/selected-interests-and-item-feature-embedding-top3-bge"
# rm -rf "$OUTPUT_ROOT/selected-interests-and-item-feature-llm-top3"
# rm -rf "$OUTPUT_ROOT/selected-interests-and-item-feature-embedding-llm-top3-bge"

# 1. baseline: all interests + item feature
python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --max_history_items 16 \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_ROOT/all-interests-and-item-feature" \
  --interest_selector none

# 2. llm selector + item feature
python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --max_history_items 16 \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_ROOT/selected-interests-and-item-feature-llm-top3" \
  --interest_selector llm \
  --selected_interest_topk "$SELECTED_INTEREST_TOPK"

# 3. embedding selector + item feature
python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --max_history_items 16 \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_ROOT/selected-interests-and-item-feature-embedding-top3-bge" \
  --interest_selector embedding \
  --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
  --embedding_model_path "$EMBEDDING_MODEL_PATH"

# 4. embedding + llm rerank + item feature
python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --max_history_items 16 \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_ROOT/selected-interests-and-item-feature-embedding-llm-top3-bge" \
  --interest_selector embedding_llm \
  --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
  --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
  --embedding_model_path "$EMBEDDING_MODEL_PATH"

# 5. pseudo-gold generation

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

HF_ENDPOINT="https://hf-mirror.com"
HF_HUB_ENABLE_HF_TRANSFER=0

DATASET=Movies_and_TV
USER_TOP_PCT=0.2
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="Qwen/Qwen2.5-32B-Instruct-AWQ"
OUTPUT_DIR="outputs/$DATASET/pseudo-gold/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
OUTPUT_FILE="pseudo_gold_joint_gen.csv"
PROMPT_OUTPUT_FILE="pseudo_gold_joint_gen_prompts.csv"

python generate_pseudo_gold.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.9 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 64 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR" \
  --output_file "$OUTPUT_FILE" \
  --prompt_output_file "$PROMPT_OUTPUT_FILE"

# 6. llm scoring evaluation

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Movies_and_TV
OUT_ROOT="outputs/Movies_and_TV/user_interest_selection"
EVAL_ROOT="evaluate-result/Movies_and_TV/user_interest_selection"
REFERENCE_FILE="outputs/Movies_and_TV/pseudo-gold/0.2+top2/pseudo_gold_joint_gen.csv"
EXPLAINS="all-interests-and-item-feature,selected-interests-and-item-feature-llm-top3,selected-interests-and-item-feature-embedding-top3-bge,selected-interests-and-item-feature-embedding-llm-top3-bge"
LLM_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group llm \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$REFERENCE_FILE" \
  --out_root "$OUT_ROOT" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "" \
  --llm_infer_backend vllm \
  --vllm_model_path "$LLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 128 \
  --vllm_max_new_tokens 64 \
  --llm_batch_size 128


# 7. compare

cd /home/jingxin-wang/paper/explain_agent

DATASET=Movies_and_TV
EVAL_ROOT="code/module6/explain/evaluate-result/$DATASET/user_interest_selection"

python code/module6/explain/compare_model_quality.py \
  --dataset "$DATASET" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "" \
  --metric_group llm \
  --output_csv "$EVAL_ROOT/compare/llm/model_quality_comparison_interest_selection_movies_and_tv.csv" \
  --output_plot_dir "$EVAL_ROOT/compare/llm"

