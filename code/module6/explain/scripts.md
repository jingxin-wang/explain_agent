### explain

#### 1) 启动 vLLM（示例）

```bash
vllm serve /home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/models/explain_agent/user-cot-and-item-feature/merged \
  --port 6013 \
  --served-model-name explain_agent \
  --gpu-memory-utilization 0.8 \
  --max-model-len 4096 \
  --max-num-seqs 256 \
  --enforce-eager
```

#### 2) 生成解释（支持 `--num_workers`）

python main_no-finetune.py \
  --user_top_pct 1 --item_top_pct 1 \
  --num_generations 5 \
  --output_dir "outputs/none/1+1" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256

python main_item-feature.py \
  --user_top_pct 1 --item_top_pct 1 \
  --num_generations 5 \
  --output_dir "outputs/item-feature/1+1" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256

python main_user-cot.py \
  --user_top_pct 1 --item_top_pct 1 \
  --num_generations 5 \
  --output_dir "outputs/user-cot/1+1" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256

python main_user-cot-and-item-feature.py \
  --user_top_pct 1 --item_top_pct 1 \
  --num_generations 5 \
  --output_dir "outputs/user-cot-and-item-feature/1+1" \
  --api_port 6013 --api_model_name explain_agent \
  --num_workers 256

### evaluation new

#### single

python eval.py \
  --review_file data/reviews.csv \
  --explain_file outputs/none/1+1/recommend_explain1.csv \
  --use_llm_score \
  --enable_bertscore --bert_lang en \
  --enable_bartscore --bart_repo_path "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore" --device cpu \
  --enable_bleurt --bleurt_checkpoint "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BLEURT-20" --bleurt_force_cpu \
  --save_dir "evaluate-result/none/1+1"

#### multiple

python eval.py \
  --review_file data/reviews.csv \
  --explain_pattern "outputs/none/1+1/recommend_explain*.csv" \
  --use_llm_score \
  --enable_bertscore --bert_lang en \
  --enable_bartscore --bart_repo_path "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore" --device cpu \
  --enable_bleurt --bleurt_checkpoint "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BLEURT-20" --bleurt_force_cpu \
  --save_dir "evaluate-result/none/1+1"
