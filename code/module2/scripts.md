# 仅处理用户ID前10%、物品ID前10%的样本
python main-small.py \
  --get \
  --stat \
  --user_top_pct 1 \
  --item_top_pct 1

python main-small.py \
  --combine \
  --user_top_pct 1 \
  --item_top_pct 1