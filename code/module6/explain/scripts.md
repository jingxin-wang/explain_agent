### explain

DATASET=amazon_industrial_and_scientific

#### 1) 启动 vLLM（四个模型）

```bash
# 1) llama_base（请替换为你的 base 模型路径）
BASE_MODEL_PATH="<YOUR_LLAMA_BASE_PATH_OR_HF_ID>"
vllm serve "$BASE_MODEL_PATH" \
  --port 6010 \
  --served-model-name llama_base \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager

# 2) item-feature
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/item-feature/merged \
  --port 6011 \
  --served-model-name explain_item_feature \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager

# 3) user-interest
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest/merged \
  --port 6012 \
  --served-model-name explain_user_interest \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager

# 4) user-interest-and-item-feature
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-interest-and-item-feature/merged \
  --port 6013 \
  --served-model-name explain_agent \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager
```

#### 2) 生成解释（10+10，5 次）

```bash
# base llama
python code/module6/explain/main_no-finetune.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/base-llama/10+10" \
  --api_port 6010 --api_model_name llama_base \
  --num_workers 256

# item-feature（真实注入 item feature）
python code/module6/explain/main_item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/item-feature/10+10" \
  --api_port 6011 --api_model_name explain_item_feature \
  --num_workers 256 \
  --prompt_type specialized \
  --item_feature_file "code/module3/output/${DATASET}/review_feature_1_534.csv"

# user-interest（同时注入 review_interest + history_interest）
python code/module6/explain/main_user-interest.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/user-interest/10+10" \
  --api_port 6012 --api_model_name explain_user_interest \
  --num_workers 256 \
  --prompt_type specialized \
  --user_interest_file "code/module2/output/${DATASET}/review_interest_1_12501.csv"

# user-interest-and-item-feature
python code/module6/explain/main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/user-interest-and-item-feature/10+10" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256 \
  --prompt_type specialized \
  --user_interest_file "code/module2/output/${DATASET}/review_interest_1_12501.csv" \
  --item_feature_file "code/module3/output/${DATASET}/review_feature_1_534.csv"

# controlled comparison（统一主干 prompt，只改变注入的证据块）
python code/module6/explain/main_user-interest-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/user-interest-and-item-feature-controlled/10+10" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256 \
  --prompt_type controlled \
  --user_interest_file "code/module2/output/${DATASET}/review_interest_1_12501.csv" \
  --item_feature_file "code/module3/output/${DATASET}/review_feature_1_534.csv"

# build explain sft data（同时使用 review_interest + history_interest）
python code/module6/explain/build_explain_sft_data.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --subset_strategy hybrid \
  --output_dir "code/module6/LLaMA-Factory/data"
```

#### 3) 评估（按模型分别跑）

```bash
python code/module6/explain/eval.py \
  --dataset "$DATASET" \
  --review_file code/module6/explain/data/review.csv \
  --explain_pattern "code/module6/explain/outputs/user-interest-and-item-feature/10+10/recommend_explain_gen*.csv" \
  --use_llm_score \
  --enable_bertscore --bert_lang en \
  --enable_bartscore --bart_repo_path "code/module6/explain/evaluate/BARTScore" --device cpu \
  --enable_bleurt --bleurt_checkpoint "code/module6/explain/evaluate/BLEURT-20" --bleurt_force_cpu \
  --llm_port 6013 --llm_model_name explain_agent \
  --num_workers 32 \
  --save_dir "code/module6/explain/evaluate-result/user-interest-and-item-feature/10+10/full-metrics-cpu-with-llm"
```
