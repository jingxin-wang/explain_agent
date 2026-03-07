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

# 3) user-cot
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-cot/merged \
  --port 6012 \
  --served-model-name explain_user_cot \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager

# 4) user-cot-and-item-feature
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-cot-and-item-feature/merged \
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
  --item_feature_file "code/module3/output/${DATASET}/review_feature_1_534.csv"

# user-cot（真实注入 user cot）
python code/module6/explain/main_user-cot.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/user-cot/10+10" \
  --api_port 6012 --api_model_name explain_user_cot \
  --num_workers 256 \
  --user_cot_file "code/module2/output/${DATASET}/cot_1_12501.csv"

# user-cot-and-item-feature（你给的命令）
python code/module6/explain/main_user-cot-and-item-feature.py \
  --dataset "$DATASET" \
  --user_top_pct 10 --item_top_pct 10 \
  --num_generations 5 \
  --output_dir "code/module6/explain/outputs/user-cot-and-item-feature/10+10" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256 \
  --user_cot_file "code/module2/output/${DATASET}/cot_1_12501.csv" \
  --item_feature_file "code/module3/output/${DATASET}/review_feature_1_534.csv"
```

#### 3) 评估（按模型分别跑）

```bash
python code/module6/explain/eval.py \
  --dataset "$DATASET" \
  --review_file code/module6/explain/data/review.csv \
  --explain_pattern "code/module6/explain/outputs/user-cot-and-item-feature/10+10/recommend_explain_gen*.csv" \
  --use_llm_score \
  --enable_bertscore --bert_lang en \
  --enable_bartscore --bart_repo_path "code/module6/explain/evaluate/BARTScore" --device cpu \
  --enable_bleurt --bleurt_checkpoint "code/module6/explain/evaluate/BLEURT-20" --bleurt_force_cpu \
  --llm_port 6013 --llm_model_name explain_agent \
  --num_workers 32 \
  --save_dir "code/module6/explain/evaluate-result/user-cot-and-item-feature/10+10/full-metrics-cpu-with-llm"
```
