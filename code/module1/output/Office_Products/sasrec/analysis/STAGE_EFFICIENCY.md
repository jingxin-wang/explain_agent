# Stage Efficiency

- pipeline: `module1`
- run_id: `20260320_003228`
- status: `completed`
- analysis_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis`
- log_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_003228`
- started_at: `2026-03-20 00:32:28`
- updated_at: `2026-03-20 00:48:10`
- pipeline_elapsed_seconds: `941.864`
- pipeline_elapsed: `00:15:41.864`
- summed_stage_seconds: `941.767`
- summed_stage_time: `00:15:41.767`
- dataset: `Office_Products`
- stages: `transfer train recommend publish`
- rec_model: `sasrec`
- input_csv: `/home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Office_Products/interact.csv`
- train_dir: `lr0.0005`
- recommend_topk: `10`
- state_dict_path: `/home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/Office_Products_lr0.0005/SASRec.epoch=100.lr=0.0005.layer=2.head=1.hidden=50.maxlen=200.pth`
- recommend_output_file: `/home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/Office_Products_top10.txt`
- publish_as_default: `auto`

## Stage Summary

| stage | status | duration (s) | duration | share | observed throughput | log |
| --- | --- | ---: | --- | ---: | --- | --- |
| `module1:data-transfer` | `success` | 0.813 | `00:00:00.813` | 0.09% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_003228/module1_data-transfer.log` |
| `module1:train` | `success` | 847.402 | `00:14:07.402` | 89.98% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_003228/module1_train.log` |
| `module1:recommend` | `success` | 93.533 | `00:01:33.533` | 9.93% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_003228/module1_recommend.log` |
| `module1:publish` | `success` | 0.019 | `00:00:00.019` | 0.00% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_003228/module1_publish.log` |
