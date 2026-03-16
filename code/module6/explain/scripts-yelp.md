# 生成参考文本

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

HF_ENDPOINT="https://hf-mirror.com"
HF_HUB_ENABLE_HF_TRANSFER=0

DATASET=Yelp
USER_TOP_PCT=0.01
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

# 生成全微调数据

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"
OUTPUT_DIR="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/data/$DATASET"

python build_explain_sft_data.py \
  --dataset "$DATASET" \
  --target_kinds joint \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --sft_prompt_style controlled \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 128 \
  --vllm_max_new_tokens 2048 \
  --llm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

# 微调

cd /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
BASE_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
LORA_OUTPUT_DIR="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/$TAG/lora"
MERGED_OUTPUT_DIR="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/$TAG/merged"

# 注意：这里需要你自己准备 Yelp 对应的 train yaml
# 例如：
# TRAIN_YAML="examples/train_lora/explain_agent_yelp_0p01_top2_lora_sft.yaml"
#
# USE_TF=0 llamafactory-cli train "$TRAIN_YAML"
#
# USE_TF=0 llamafactory-cli export \
#   --model_name_or_path "$BASE_MODEL_PATH" \
#   --adapter_name_or_path "$LORA_OUTPUT_DIR" \
#   --template llama3 \
#   --trust_remote_code true \
#   --export_dir "$MERGED_OUTPUT_DIR" \
#   --export_size 5 \
#   --export_device cpu \
#   --export_legacy_format false

# 生成解释

注意：使用统一的模板

## base+没有上下文

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/base-only"

python main_history-only.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## base+用户兴趣

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/base-user-interest"

python main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## base+物品特征

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/base-item-feature"

python main_item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## base+用户兴趣+物品特征

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="meta-llama/Meta-Llama-3.1-8B-Instruct"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/base-user-interest-and-item-feature"

python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## 全微调模型+没有上下文

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/merged"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/full-only"

python main_history-only.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## 全微调模型+用户兴趣

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/merged"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/full-user-interest"

python main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## 全微调模型+物品特征

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/merged"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/full-item-feature"

python main_item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

## 全微调模型+用户兴趣+物品特征

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/merged"
OUTPUT_DIR="outputs/$DATASET/${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}/full-user-interest-and-item-feature"

python main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --prompt_type controlled \
  --num_generations 2 \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 2048 \
  --vllm_batch_size 256 \
  --output_dir "$OUTPUT_DIR"

# 评估

## lexical

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
OUT_ROOT="outputs/$DATASET"
EVAL_ROOT="evaluate-result/$DATASET"
PSEUDO_GOLD_FILE="outputs/$DATASET/pseudo-gold/$TAG/pseudo_gold_joint_gen.csv"
EXPLAINS="base-only,base-user-interest,base-item-feature,base-user-interest-and-item-feature,full-only,full-user-interest,full-item-feature,full-user-interest-and-item-feature"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group lexical \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --eval_root "$EVAL_ROOT" \
  --out_root "$OUT_ROOT" \
  --subset_tag "$TAG"

## llm

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
OUT_ROOT="outputs/$DATASET"
EVAL_ROOT="evaluate-result/$DATASET"
PSEUDO_GOLD_FILE="outputs/$DATASET/pseudo-gold/$TAG/pseudo_gold_joint_gen.csv"
EXPLAINS="base-only,base-user-interest,base-item-feature,base-user-interest-and-item-feature,full-only,full-user-interest,full-item-feature,full-user-interest-and-item-feature"
LLM_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group llm \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --out_root "$OUT_ROOT" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --llm_infer_backend vllm \
  --vllm_model_path "$LLM_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 64 \
  --llm_batch_size 256

## semantic

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
OUT_ROOT="outputs/$DATASET"
EVAL_ROOT="evaluate-result/$DATASET"
PSEUDO_GOLD_FILE="outputs/$DATASET/pseudo-gold/$TAG/pseudo_gold_joint_gen.csv"
EXPLAINS="base-only,base-user-interest,base-item-feature,base-user-interest-and-item-feature,full-only,full-user-interest,full-item-feature,full-user-interest-and-item-feature"
BART_REPO_PATH="/home/jingxin-wang/paper/explain_agent/code/module6/explain/evaluate/BARTScore"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group semantic_core \
  --enable_bertscore \
  --enable_bartscore \
  --bart_repo_path "$BART_REPO_PATH" \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --out_root "$OUT_ROOT"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group bleurt \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --out_root "$OUT_ROOT" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --enable_bleurt

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group gptscore \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --out_root "$OUT_ROOT" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG"

## other

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
OUT_ROOT="outputs/$DATASET"
EVAL_ROOT="evaluate-result/$DATASET"
PSEUDO_GOLD_FILE="outputs/$DATASET/pseudo-gold/$TAG/pseudo_gold_joint_gen.csv"
EXPLAINS="base-only,base-user-interest,base-item-feature,base-user-interest-and-item-feature,full-only,full-user-interest,full-item-feature,full-user-interest-and-item-feature"

python batch_eval_metric_group.py \
  --dataset "$DATASET" \
  --metric_group other \
  --models "$EXPLAINS" \
  --reference_col pseudo_gold \
  --reference_file "$PSEUDO_GOLD_FILE" \
  --out_root "$OUT_ROOT" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG"

## 对比

cd /home/jingxin-wang/paper/explain_agent

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
TAG="${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}"
EVAL_ROOT="code/module6/explain/evaluate-result/$DATASET"

## lexical
python code/module6/explain/compare_model_quality.py \
  --dataset "$DATASET" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --metric_group lexical \
  --output_csv "$EVAL_ROOT/$TAG/compare/lexical/model_quality_comparison.csv" \
  --output_plot_dir "$EVAL_ROOT/$TAG/compare/lexical"

## llm
python code/module6/explain/compare_model_quality.py \
  --dataset "$DATASET" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --metric_group llm \
  --output_csv "$EVAL_ROOT/$TAG/compare/llm/model_quality_comparison.csv" \
  --output_plot_dir "$EVAL_ROOT/$TAG/compare/llm"

## semantic
python code/module6/explain/compare_model_quality.py \
  --dataset "$DATASET" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --metric_group semantic \
  --output_csv "$EVAL_ROOT/$TAG/compare/semantic/model_quality_comparison.csv" \
  --output_plot_dir "$EVAL_ROOT/$TAG/compare/semantic"

## other
python code/module6/explain/compare_model_quality.py \
  --dataset "$DATASET" \
  --eval_root "$EVAL_ROOT" \
  --subset_tag "$TAG" \
  --metric_group other \
  --output_csv "$EVAL_ROOT/$TAG/compare/other/model_quality_comparison.csv" \
  --output_plot_dir "$EVAL_ROOT/$TAG/compare/other"

# 用户兴趣选择实验

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
USER_TOP_PCT=0.01
RECOMMENDED_ITEM_TOPK=2
VLLM_MODEL_PATH="Qwen/Qwen2.5-7B-Instruct"

python main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --output_dir "outputs/$DATASET/all-interests" \
  --interest_selector none

python main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --output_dir "outputs/$DATASET/selected-interests-top5" \
  --interest_selector idf_overlap \
  --selected_interest_topk 5

python main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --text_infer_backend vllm \
  --vllm_model_path "$VLLM_MODEL_PATH" \
  --output_dir "outputs/$DATASET/selected-interests-top3" \
  --interest_selector idf_overlap \
  --selected_interest_topk 3

## interest selection: evidence-grounded pairwise judge

cd /home/jingxin-wang/paper/explain_agent/code/module6/explain

DATASET=Yelp
MODEL_A=all-interests
MODEL_B=selected-interests-top3
PAIR_TAG=all-vs-top3
JUDGE_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"

A_GEN_FILE="outputs/$DATASET/$MODEL_A/recommend_explain_gen1.csv"
A_PROMPT_FILE="outputs/$DATASET/$MODEL_A/recommend_explain_gen1_prompts.csv"
B_GEN_FILE="outputs/$DATASET/$MODEL_B/recommend_explain_gen1.csv"
B_PROMPT_FILE="outputs/$DATASET/$MODEL_B/recommend_explain_gen1_prompts.csv"
OUTPUT_DIR="evaluate-result/$DATASET/evidence-judge/$PAIR_TAG"

python pairwise_evidence_judge.py \
  --a_name "$MODEL_A" \
  --a_gen_file "$A_GEN_FILE" \
  --a_prompt_file "$A_PROMPT_FILE" \
  --b_name "$MODEL_B" \
  --b_gen_file "$B_GEN_FILE" \
  --b_prompt_file "$B_PROMPT_FILE" \
  --output_dir "$OUTPUT_DIR" \
  --llm_infer_backend vllm \
  --vllm_model_path "$JUDGE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 128 \
  --llm_batch_size 128

python pairwise_evidence_judge.py \
  --a_name "$MODEL_A" \
  --a_gen_file "$A_GEN_FILE" \
  --a_prompt_file "$A_PROMPT_FILE" \
  --b_name "$MODEL_B" \
  --b_gen_file "$B_GEN_FILE" \
  --b_prompt_file "$B_PROMPT_FILE" \
  --output_dir "${OUTPUT_DIR}-has-interest" \
  --require_user_interest \
  --llm_infer_backend vllm \
  --vllm_model_path "$JUDGE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_new_tokens 128 \
  --llm_batch_size 128
