cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Movies_and_TV
USER_TOP_PCT=0.2
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
SELECTED_INTEREST_TOPK=2
EMBEDDING_CANDIDATE_POOL=4
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
EMBEDDING_MODEL_PATH="BAAI/bge-small-en-v1.5"
SELECTOR_VLLM_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_ROOT="outputs/$DATASET/user_interest_selection"
EVAL_ROOT="evaluate-result/$DATASET/user_interest_selection"

python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --max_history_items 16 \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --embedding_device cuda \
  --embedding_model_path "$EMBEDDING_MODEL_PATH" \
  --embedding_candidate_pool "$EMBEDDING_CANDIDATE_POOL" \
  --interest_selector embedding_llm \
  --selected_interest_topk "$SELECTED_INTEREST_TOPK" \
  --selector_vllm_model_path "$SELECTOR_VLLM_MODEL_PATH" \
  --selector_vllm_max_new_tokens 64 \
  --selector_vllm_batch_size 256 \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_ROOT/selected-interests-and-item-feature-embedding-llm-top3-bge"


