### explain

python main.py --sample_sizes "[10,20,50,100]"

### evaluation

python eval_explanations.py \
  --review_file data/all_review_no_line.csv \
  --explain_pattern "outputs/recommend_explain*.csv" \
  --use_llm_score

python eval_explanations_v2.py \
  --review_file data/reviews.csv \
  --explain_file outputs/none-qwen/recommend_explain.csv \
  --enable_bertscore \
  --bert_lang en \
  --enable_bartscore \
  --bart_repo_path "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore" \
  --device cpu \
  --enable_bleurt \
  --bleurt_checkpoint "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BLEURT-20" \
  --bleurt_force_cpu \
  --output_file eval_results_bertscore_bartscore_bleurt.csv