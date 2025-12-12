### explain

python main_cot.py --sample_sizes "[10,20,50,100]"

python main_item-feature.py --sample_sizes "[10,20,50,100]"

python main_cot-and-item-feature.py --sample_sizes "[10,20,50,100]"

python main_no-finetune-top.py --user_top_pct 1 --item_top_pct 1
python main_no-finetune-top.py --combine

python main_item-feature-top.py --user_top_pct 1 --item_top_pct 1
python main_item-feature-top.py --combine

python main_user-cot-top.py --user_top_pct 1 --item_top_pct 1
python main_user-cot-top.py --combine


### evaluation

python eval_explanations.py \
  --review_file data/reviews.csv \
  --explain_file outputs/user-cot-llama-top/recommend_explain.csv \
  --use_llm_score

python eval_explanations.py \
  --review_file data/reviews.csv \
  --explain_pattern "outputs/none-llama-top/recommend_explain*.csv" \
  --use_llm_score

python eval_explanations_v2.py \
  --review_file data/reviews.csv \
  --explain_file outputs/user-cot-llama-top/recommend_explain.csv \
  --enable_bertscore \
  --bert_lang en \
  --enable_bartscore \
  --bart_repo_path "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore" \
  --device cpu \
  --enable_bleurt \
  --bleurt_checkpoint "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BLEURT-20" \
  --bleurt_force_cpu \
  --output_file eval_results_bertscore_bartscore_bleurt.csv

python eval_explanations_v2.py \
  --review_file data/reviews.csv \
  --explain_pattern "outputs/none-llama-top/recommend_explain*.csv" \
  --enable_bertscore \
  --bert_lang en \
  --enable_bartscore \
  --bart_repo_path "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BARTScore" \
  --device cpu \
  --enable_bleurt \
  --bleurt_checkpoint "/mnt/d/Users/27827/OneDrive/Desktop/推荐解释代理模型论文/explain_agent/code/module6/explain/evaluate/BLEURT-20" \
  --bleurt_force_cpu