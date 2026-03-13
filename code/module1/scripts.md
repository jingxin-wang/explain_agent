# 模块1：训练推荐模型并生成推荐
## SASRec
cd /home/jingxin-wang/paper/explain_agent

python code/module1/SASRec/SASRec.pytorch/preprocess/data_transfer.py \
  --dataset TripAdvisor

cd /home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python

python main.py \
  --dataset TripAdvisor \
  --train_dir lr0.0005 \
  --num_epochs 100 \
  --device cuda

python recommend.py \
  --dataset TripAdvisor \
  --device cuda \
  --state_dict_path TripAdvisor_lr0.0005/SASRec.epoch=100.lr=0.0005.layer=2.head=1.hidden=50.maxlen=200.pth

cp /home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/TripAdvisor_top10.txt \
   /home/jingxin-wang/paper/explain_agent/code/module3/data/TripAdvisor/TripAdvisor_top10.txt

cp /home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/TripAdvisor_top10.txt \
   /home/jingxin-wang/paper/explain_agent/code/module6/explain/data/TripAdvisor/TripAdvisor_top10.txt

## MF
