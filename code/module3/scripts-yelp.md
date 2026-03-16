# 模块3：物品特征提取

cd /home/jingxin-wang/paper/explain_agent/code/module3

DATASET=Yelp
BASE_MODEL_PATH="Qwen/Qwen2.5-14B-Instruct-AWQ"
VISION_MODEL_PATH="Qwen/Qwen2.5-VL-7B-Instruct"
USER_TOP_PCT=0.01
SUBSET_STRATEGY=hybrid
RECOMMENDED_ITEM_TOPK=2
ITEM_REVIEW_MAX_SAMPLES=32
ITEM_REVIEW_SAMPLE_STRATEGY=spread

# 1. review 阶段1：从单评论文本中提取单物品特征，生成review_base_mid_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_feature_max_tokens 256 \
  --vllm_max_num_seqs 256 \
  --vllm_batch_size 256 \
  --save_step 100
  
# 2. review 阶段2：Yelp 虽然无评论级图片，也仍执行本阶段，生成 review_vision_mid_*_*.csv 供阶段3使用
# Yelp Academic Dataset 的 review.csv 里 image 列为空，
# 但 review finalize 阶段仍依赖 review vision 中间文件，因此这里需要执行。
python main-small.py \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --vision_download_workers 64 \
  --vision_download_timeout 30 \
  --vision_image_cache_dir "output/$DATASET/vision_image_cache" \
  --vllm_max_images_per_prompt 4 \
  --api_type local \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_feature_max_tokens 512 \
  --vllm_vision_batch_size 256

# 3. review 阶段3：理解多个单物品特征，并总结，生成review_feature_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --item_review_max_samples "$ITEM_REVIEW_MAX_SAMPLES" \
  --item_review_sample_strategy "$ITEM_REVIEW_SAMPLE_STRATEGY" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_summary_max_tokens 2048 \
  --vllm_batch_size 256

# 4. image 阶段1：理解单物品图片，生成image_vision_mid_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_image_vision_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --vision_download_workers 64 \
  --vision_download_timeout 30 \
  --vision_image_cache_dir "output/$DATASET/vision_image_cache" \
  --api_type local \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "$VISION_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_max_images_per_prompt 4 \
  --vllm_feature_max_tokens 1024 \
  --vllm_vision_batch_size 256 \
  --save_step 100
  
# 5. image 阶段2：总结物品图片特征，生成image_feature_*_*.csv
python main-small.py \
  --dataset "$DATASET" \
  --get_image_finalize_stage \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_summary_max_tokens 2048 \
  --vllm_batch_size 256

# 6. attribute：重写物品属性特征，生成text_attribute_feature.csv和num_attribute_feature.csv
python main-small.py \
  --dataset "$DATASET" \
  --feature_types attribute \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK" \
  --api_type local \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --vllm_feature_max_tokens 2048 \
  --vllm_batch_size 256 \
  --save_step 100

# 7. 合并分片
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --combine_types review image attribute \
  --user_top_pct "$USER_TOP_PCT" \
  --subset_strategy "$SUBSET_STRATEGY" \
  --recommended_item_topk "$RECOMMENDED_ITEM_TOPK"
