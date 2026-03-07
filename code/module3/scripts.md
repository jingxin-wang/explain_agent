# ========== 旧方式（单进程内会混用 base/vision）==========
DATASET=amazon_industrial_and_scientific
python main-small.py \
  --dataset "$DATASET" \
  --feature_types attribute review image \
  --item_top_pct 1 \
  --num_workers 8

# ========== 新方式：串行 API 流水（显存有限推荐）==========
# 1) review 阶段1：base-only（先开 base 服务）
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 2) review 阶段2：vision-only（关 base，开 vision 服务）
python main-small.py \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 3) review 阶段3：base-only（关 vision，开 base 服务）
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 4) image 阶段1：vision-only（开 vision 服务）
python main-small.py \
  --dataset "$DATASET" \
  --get_image_vision_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 5) image 阶段2：base-only（开 base 服务）
python main-small.py \
  --dataset "$DATASET" \
  --get_image_finalize_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 6) 合并最终 review/image 分片
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --combine_types review image \
  --item_top_pct 1

# 7) 生成 finetune 数据
python main-small.py \
  --dataset "$DATASET" \
  --generate_finetune_data \
  --item_top_pct 1

# 典型产物路径（示例）
# output/amazon_industrial_and_scientific/review_feature_1_XXXX.csv

# ========== 更快方式：文本阶段直连 vLLM（不走 HTTP API）==========
# 仅替换 review base/finalize 两个纯文本阶段；vision 阶段仍沿用原本 API 服务。
# 先确保当前 Python 环境已安装 vllm，并准备好本地 merged/base 模型路径。

BASE_MODEL_PATH="<YOUR_MODULE3_BASE_MODEL_PATH>"

# 1) review 阶段1：base-only，直接用 vLLM Python API 离线批推理
python main-small.py \
  --dataset "$DATASET" \
  --get_review_base_stage \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 256 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --item_top_pct 10

# 2) review 阶段2：vision-only，直接用 vLLM Python API 离线批推理
python main-small.py \
  --dataset "$DATASET" \
  --get_review_vision_stage \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "<YOUR_MODULE3_VISION_MODEL_PATH>" \
  --vllm_vision_batch_size 64 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 128 \
  --vllm_max_images_per_prompt 4 \
  --item_top_pct 10 \
  --num_workers 1

# 3) review 阶段3：base-only，直接用 vLLM Python API 离线批推理
python main-small.py \
  --dataset "$DATASET" \
  --get_review_finalize_stage \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 256 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --item_top_pct 10

# 4) image 阶段1：vision-only，直接用 vLLM Python API 离线批推理
python main-small.py \
  --dataset "$DATASET" \
  --get_image_vision_stage \
  --vision_infer_backend vllm \
  --vllm_vision_model_path "<YOUR_MODULE3_VISION_MODEL_PATH>" \
  --vllm_vision_batch_size 64 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 128 \
  --vllm_max_images_per_prompt 1 \
  --item_top_pct 10 \
  --num_workers 1

# 5) image 阶段2：base-only，直接用 vLLM Python API 离线批推理
python main-small.py \
  --dataset "$DATASET" \
  --get_image_finalize_stage \
  --text_infer_backend vllm \
  --vllm_model_path "$BASE_MODEL_PATH" \
  --vllm_batch_size 256 \
  --vllm_gpu_memory_utilization 0.85 \
  --vllm_max_model_len 4096 \
  --vllm_max_num_seqs 256 \
  --item_top_pct 10

# 6) 合并 review/image 分片
python main-small.py \
  --dataset "$DATASET" \
  --combine \
  --combine_types review image \
  --item_top_pct 10

# 7) 生成 item feature 微调数据
python main-small.py \
  --dataset "$DATASET" \
  --generate_finetune_data \
  --item_top_pct 10
