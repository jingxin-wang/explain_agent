# 模块2：用户兴趣提取
cd /home/jingxin-wang/paper/explain_agent/code/module2
DATASET=Yelp
USER_TOP_PCT=0.01
USER_REVIEW_MAX_SAMPLES=32
USER_REVIEW_SAMPLE_STRATEGY=spread
SUBSET_STRATEGY=hybrid

BASE_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"
VISION_MODEL_PATH="Qwen/Qwen3-VL-8B-Instruct"

## 1. review 阶段1：从单评论文本中提取个用户兴趣，生成review_base_mid_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_interest_max_tokens 256 \
  --vllm_max_num_seqs 256 \
  --vllm_batch_size 256 \
  --save_step 100
  
## 2. review 阶段2：Yelp 虽然无评论级图片，也仍执行本阶段，生成 review_base_vision_*_*.csv 供阶段3使用
# Yelp Academic Dataset 的 review.json 没有评论图片字段，
# 但 review finalize 阶段仍依赖 review vision 中间文件，因此这里需要执行。
python main-small.py \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --vision_download_workers 64 \
  --vision_download_timeout 30 \
  --vision_image_cache_dir "output/$DATASET/vision_image_cache" \
  --vllm_max_images_per_prompt 4 \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_interest_max_tokens 512 \
  --vllm_max_num_seqs 256 \
  --vllm_vision_batch_size 64

## 3. review 阶段3：理解多个单用户兴趣，并总结生成多个兴趣点，生成review_interest_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --user_review_max_samples "$USER_REVIEW_MAX_SAMPLES" \
  --user_review_sample_strategy "$USER_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_summary_max_tokens 2048 \
  --vllm_max_num_seqs 256 \
  --vllm_batch_size 256 \
  --save_step 100

## 4. combine：汇总兴趣点文件，并将兴趣点分开来，生成review_user_interest_1_*.csv和review_user_interest_1_*_points.csv
python main-small.py \
  --dataset "$DATASET" \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --combine
