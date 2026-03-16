# explain_agent

note：export HF_ENDPOINT="https://hf-mirror.com"

This repository contains three main pipelines:

- `module2`: build user interest signals
- `module3`: build item feature signals
- `module6`: generate pseudo-gold, build SFT data, finetune, explain, and evaluate

Unified root-level shell entrypoints are available under [`shell/`](/home/jingxin-wang/paper/explain_agent/shell).

## Directory Layout

- [`shell/`](/home/jingxin-wang/paper/explain_agent/shell): root-level runnable shell entrypoints
- [`code/module2`](/home/jingxin-wang/paper/explain_agent/code/module2): user interest pipeline
- [`code/module3`](/home/jingxin-wang/paper/explain_agent/code/module3): item feature pipeline
- [`code/module6/explain`](/home/jingxin-wang/paper/explain_agent/code/module6/explain): explain / SFT / evaluation pipeline

## Quick Start

Run from the project root:

```bash
bash shell/module2.sh
bash shell/module3.sh
bash shell/module6-finetune.sh
bash shell/module6-explain.sh
bash shell/module6-evaluate.sh
```

## Common Usage

All shell entrypoints are configured through environment variables.

Example: run `module2` on `Video_Games` with top 1.0% users:

```bash
DATASET=Video_Games USER_TOP_PCT=1 bash shell/module2.sh
```

Example: run `module3` with top-2 recommended items:

```bash
DATASET=Video_Games USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=2 bash shell/module3.sh
```

Example: run `module6` finetune pipeline:

```bash
DATASET=Video_Games USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=2 \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-finetune.sh
```

Example: generate explanations:

```bash
DATASET=Video_Games USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=2 \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-explain.sh
```

Example: evaluate merged explain outputs:

```bash
DATASET=Video_Games TAG='1.0+top2' EVAL_LAYOUT=merged \
MPLCONFIGDIR=/tmp/matplotlib \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-evaluate.sh
```

## Root Shell Entrypoints

- [`shell/module2.sh`](/home/jingxin-wang/paper/explain_agent/shell/module2.sh): calls `code/module2/scripts-all.sh`
- [`shell/module3.sh`](/home/jingxin-wang/paper/explain_agent/shell/module3.sh): calls `code/module3/scripts-all.sh`
- [`shell/module6-finetune.sh`](/home/jingxin-wang/paper/explain_agent/shell/module6-finetune.sh): calls `code/module6/explain/scripts-finetune.sh`
- [`shell/module6-explain.sh`](/home/jingxin-wang/paper/explain_agent/shell/module6-explain.sh): calls `code/module6/explain/scripts-explain.sh`
- [`shell/module6-evaluate.sh`](/home/jingxin-wang/paper/explain_agent/shell/module6-evaluate.sh): calls `code/module6/explain/scripts-evaluate.sh`

## Notes

- These root scripts are thin wrappers. All existing environment variables still work.
- The original scripts inside `code/module2`, `code/module3`, and `code/module6/explain` remain usable.
- `module6` evaluation supports `EVAL_LAYOUT=merged`, `split`, or `both`.
