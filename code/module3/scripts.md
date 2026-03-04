# ========== 旧方式（单进程内会混用 base/vision）==========
python main-small.py \
  --feature_types attribute review image \
  --item_top_pct 1 \
  --num_workers 8

# ========== 新方式：串行 API 流水（显存有限推荐）==========
# 1) review 阶段1：base-only（先开 base 服务）
python main-small.py \
  --get_review_base_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 2) review 阶段2：vision-only（关 base，开 vision 服务）
python main-small.py \
  --get_review_vision_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 3) review 阶段3：base-only（关 vision，开 base 服务）
python main-small.py \
  --get_review_finalize_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 4) image 阶段1：vision-only（开 vision 服务）
python main-small.py \
  --get_image_vision_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 5) image 阶段2：base-only（开 base 服务）
python main-small.py \
  --get_image_finalize_stage \
  --api_type local \
  --item_top_pct 1 \
  --num_workers 8

# 6) 合并最终 review/image 分片
python main-small.py \
  --combine \
  --combine_types review image \
  --item_top_pct 1

# 7) 生成 finetune 数据
python main-small.py \
  --generate_finetune_data \
  --item_top_pct 1
