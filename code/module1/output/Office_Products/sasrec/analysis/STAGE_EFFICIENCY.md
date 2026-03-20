# Stage Efficiency

- pipeline: `module1`
- run_id: `20260320_132137`
- status: `running`
- analysis_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis`
- log_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_132137`
- started_at: `2026-03-20 13:21:37`
- updated_at: `2026-03-20 13:21:38`
- pipeline_elapsed_seconds: `0.814`
- pipeline_elapsed: `00:00:00.814`
- summed_stage_seconds: `0.798`
- summed_stage_time: `00:00:00.798`
- dataset: `Office_Products`
- stages: `transfer train recommend publish`
- rec_model: `sasrec`
- input_csv: `/home/jingxin-wang/paper/explain_agent/code/preprocess/outputs/Office_Products/interact.csv`
- train_dir: `lr0.0005`
- recommend_topk: `50`
- state_dict_path: `/home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/Office_Products_lr0.0005/SASRec.epoch=100.lr=0.0005.layer=2.head=1.hidden=50.maxlen=200.pth`
- recommend_output_file: `/home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/Office_Products_top50.txt`
- recommend_score_output_file: `/home/jingxin-wang/paper/explain_agent/code/module1/SASRec/SASRec.pytorch/python/Office_Products_top50_scores.csv`
- publish_as_default: `auto`

## Stage Summary

| stage | status | duration (s) | duration | share | observed throughput | log |
| --- | --- | ---: | --- | ---: | --- | --- |
| `module1:data-transfer` | `success` | 0.798 | `00:00:00.798` | 100.00% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_132137/module1_data-transfer.log` |
