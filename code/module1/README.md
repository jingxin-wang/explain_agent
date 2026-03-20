# 基本情况
## 1. 范式
推荐模型无关
## 2. 推荐模型选择
1. 传统协同过滤模型（MF）
2. 基于Transformer的模型（SASRec）

## 3. 当前脚本入口
- 根目录脚本：`shell/module1.sh`
- 通过 `REC_MODEL=sasrec` 或 `REC_MODEL=mf` 切换推荐器
- 发布阶段会额外生成推荐器专属文件，例如 `Video_Games_sasrec_top10.txt`、`Video_Games_mf_top10.txt`
- 默认别名 `Video_Games_top10.txt` 仍保留给 `SASRec`；如果希望 `MF` 也覆盖默认别名，可设置 `PUBLISH_AS_DEFAULT=1`
