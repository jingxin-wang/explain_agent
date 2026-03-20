# Stage Efficiency

- pipeline: `module1`
- run_id: `20260320_180532`
- status: `completed`
- analysis_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis`
- log_dir: `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_180532`
- started_at: `2026-03-20 18:05:32`
- updated_at: `2026-03-20 18:07:46`
- pipeline_elapsed_seconds: `133.133`
- pipeline_elapsed: `00:02:13.133`
- summed_stage_seconds: `133.089`
- summed_stage_time: `00:02:13.089`
- dataset: `Office_Products`
- stages: `recommend publish`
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
| `module1:recommend` | `success` | 132.879 | `00:02:12.879` | 99.84% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_180532/module1_recommend.log` |
| `module1:publish` | `success` | 0.210 | `00:00:00.210` | 0.16% | `-` | `/home/jingxin-wang/paper/explain_agent/code/module1/output/Office_Products/sasrec/analysis/stage_logs/20260320_180532/module1_publish.log` |
