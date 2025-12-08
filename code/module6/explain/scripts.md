### explain

python main.py --sample_sizes "[10,20,50,100]"

### evaluation

python eval_explanations.py \
  --review_file data/all_review_no_line.csv \
  --explain_pattern "outputs/recommend_explain*.csv" \
  --use_llm_score