# explain_agent

Chinese version: [`README.zh.md`](/home/jingxin-wang/paper/explain_agent/README.zh.md)

This README is written as a usage guide for running the repository end to end. If you are new to the project, read the sections in order from top to bottom and then use the parameter reference as a lookup table when you need to customize a run.

This repository has five core pipelines:

- `preprocess`: convert raw datasets into the unified CSV format used by downstream modules
- `module1`: recommendation model training and recommendation generation
- `module2`: extract user interest points
- `module3`: extract item features
- `module6`: pseudo-gold generation, SFT data build, finetuning, explanation generation, and evaluation

## Core Ideas

This repository is organized around three main ideas:

- Innovation 1: construct explanation evidence from both user-side interests and item-side features, while also incorporating text extracted from user review text, user review images, item feature images, and item review images into a unified evidence space; further use an LLM-based interest selector to shorten long user-interest prompts, reduce noisy evidence, and improve evidence matching quality
- Innovation 2: treat explanation evidence as part of the recommendation loop rather than as post-hoc text only, by feeding user-interest and item-feature evidence back into reranking so explanations can actively influence the final recommendation list
- Innovation 3: use an evidence-aware routing mechanism at generation time so that different samples are handled by different finetuned models, including user-interest models, item-feature models, and joint models, enabling a tighter integration of recommendation, evidence, and explanation

## Shell Entrypoints

Complete runnable scripts are provided in the root `shell/` directory:

- `shell/preprocess.sh`
- `shell/module1.sh`
- `shell/module2.sh`
- `shell/module3.sh`
- `shell/module6-finetune.sh`
- `shell/module6-explain.sh`
- `shell/module6-evaluate.sh`

These are full scripts (not thin wrappers) and auto-switch to the corresponding module directories.

## Before You Start

Please check the following first:

- Run all commands from the repository root: `explain_agent/`
- Make sure the required Python environment for each module is available on your machine
- Put raw datasets under `code/preprocess/datasets/` if you want to rerun preprocessing
- If you already have processed data under `code/preprocess/outputs/<DATASET>`, you can skip preprocessing
- If you already have trained recommendation results, user interests, item features, or finetuned models, you can skip the corresponding upstream stages

Recommended mental model:

- `preprocess` prepares unified CSV files
- `module1` produces recommendation candidates
- `module2` and `module3` provide explanation evidence
- `module6-finetune` prepares pseudo-gold and trains explanation models
- `module6-explain` generates explanations with the finetuned models
- `module6-evaluate` scores the generated explanations

## Dataset Scale

## Plotting Recommendation Comparisons

The repository includes a small plotting script for the three main recommendation comparisons:

- `Direct-5`: the recommender directly outputs `top5`
- `Recall50-Base5`: the recommender first outputs `top50`, then keeps the original top `5`
- `Recall50-Rerank5`: explanation-aware reranking is applied on the `top50` candidates and the final `top5` is evaluated

Script path:

- `code/module1/plot_rerank_metric_compare.py`

The script automatically:

- computes `Direct-5` from `top5.txt`
- computes `Recall50-Base5` from `top50.txt`
- reads `Recall50-Rerank5` from the rerank `metrics.json` you provide
- filters the first two groups to the exact same user set as the rerank output by default, so the three groups are directly comparable

A typical command is:

```bash
MPLCONFIGDIR=/tmp/mpl_plot conda run -n explain_agent_llama_factory python \
code/module1/plot_rerank_metric_compare.py \
--dataset Office_Products \
--user_top_pct 0.1 \
--rerank_metrics_file code/module1/output/Office_Products/rerank/Office_Products_evidence_top50_to_5_llm_top5_metrics.json
```

Default outputs:

- figure: `code/module1/output/Office_Products/rerank/analysis/main_compare_direct_base_rerank.png`
- cached `Direct-5` metrics: `code/module1/output/Office_Products/rerank/analysis/direct_top5_metrics.json`

The figure reports:

- `HR`
- `NDCG`
- `MRR`

The table below summarizes the datasets currently available under `code/preprocess/outputs`. The rows are sorted from smaller to larger by number of users. These numbers are based on the preprocessed files in the workspace, so they will change if preprocessing rules or source files change.

| Dataset | Users | Items | Interactions (Reviews) | Helpful Reviews | Reviews with Images (Ratio) | Items with Images (Ratio) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `Industrial_and_Scientific` | 11,041 | 5,334 | 77,071 | 9,620 | 1,719 (2.23%) | 3,491 (65.45%) |
| `Video_Games` | 55,223 | 17,408 | 497,577 | 107,793 | 3,634 (0.73%) | 14,969 (85.99%) |
| `Office_Products` | 101,501 | 27,965 | 800,357 | 88,817 | 11,302 (1.41%) | 20,542 (73.46%) |
| `Movies_and_TV` | 297,529 | 60,175 | 3,410,019 | 642,009 | 6,971 (0.20%) | 11,846 (19.69%) |
| `TripAdvisor` | 653,754 | 3,945 | 878,561 (878,633) | 387,971 | 0 (0.00%) | 0 (0.00%) |
| `Yelp` | 1,987,929 | 150,346 | 6,990,280 | 3,149,784 | 0 (0.00%) | 36,680 (24.40%) |

Notes:

- `Users` and `Items` come from `user_map.json` and `item_map.json`.
- `Interactions (Reviews)` shows one number when the interaction count and review count are the same.
- If the two counts are different, the table uses the format `interactions (reviews)`. `TripAdvisor` currently has a small difference between these two values.
- `Helpful Reviews` comes from `review_vote_no_line.csv`.
- `Reviews with Images (Ratio)` counts rows in `all_review_no_line.csv` whose `image` field is not empty, together with the percentage over all reviews.
- `Items with Images (Ratio)` counts rows in `meta_item.csv` whose `imageURL` field is not empty, together with the percentage over all items.
- `TripAdvisor` currently does not provide review images or item images in the preprocessed metadata, so these columns are `0`.

## Sampling Strategy

Because several datasets are large, the repository is designed to support sampling rather than always running full-scale processing. The main control knob is:

- `USER_TOP_PCT`: how many users are kept for downstream processing

In downstream tags, integer `USER_TOP_PCT` values are typically formatted as decimals such as `1 -> 1.0`.

### Recommended Pairing Strategy

`Office_Products` is used as the main reference setting:

- `USER_TOP_PCT`: `1 2 5 10`

The shell wrappers `shell/module2.sh`, `shell/module3.sh`, `shell/module6-finetune.sh`, `shell/module6-explain.sh`, and `shell/module6-evaluate.sh` also support this directly through slash-separated values. Single values are broadcast to all runs, while list-valued variables must all have the same length.

For example, the following command is expanded into 4 sequential runs:

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=10/20/50/100 \
BASE_SAVE_STEP=200/400/1000/2000 FINALIZE_SAVE_STEP=200/400/1000/2000 \
bash shell/module2.sh
```

Based on dataset scale, and using `Office_Products` as the reference pattern, the following settings are recommended for other datasets:

<table>
  <thead>
    <tr>
      <th align="center">Dataset</th>
      <th align="center">Suggested <code>USER_TOP_PCT</code></th>
      <th align="center">Rationale</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td rowspan="4" align="center"><code>Industrial_and_Scientific</code></td>
      <td align="center"><code>10</code></td>
      <td rowspan="4" align="center">Small dataset, so larger user coverage is still manageable.</td>
    </tr>
    <tr>
      <td align="center"><code>20</code></td>
    </tr>
    <tr>
      <td align="center"><code>50</code></td>
    </tr>
    <tr>
      <td align="center"><code>100</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Video_Games</code></td>
      <td align="center"><code>2</code></td>
      <td rowspan="4" align="center">Medium-scale Amazon subset, so user sampling can be broader than Office.</td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td align="center"><code>10</code></td>
    </tr>
    <tr>
      <td align="center"><code>20</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Office_Products</code></td>
      <td align="center"><code>1</code></td>
      <td rowspan="4" align="center">Reference configuration.</td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td align="center"><code>10</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Movies_and_TV</code></td>
      <td align="center"><code>0.5</code></td>
      <td rowspan="4" align="center">Larger user and item scale, so user sampling should be more conservative.</td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>TripAdvisor</code></td>
      <td align="center"><code>0.5</code></td>
      <td rowspan="4" align="center">Large user scale, but a relatively small item pool.</td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
    <tr>
      <td align="center"><code>2</code></td>
    </tr>
    <tr>
      <td align="center"><code>5</code></td>
    </tr>
    <tr>
      <td rowspan="4" align="center"><code>Yelp</code></td>
      <td align="center"><code>0.1</code></td>
      <td rowspan="4" align="center">Largest dataset in the repository, so conservative user sampling is recommended.</td>
    </tr>
    <tr>
      <td align="center"><code>0.2</code></td>
    </tr>
    <tr>
      <td align="center"><code>0.5</code></td>
    </tr>
    <tr>
      <td align="center"><code>1</code></td>
    </tr>
  </tbody>
</table>

Practical suggestions:

- Start from the smallest setting first, then scale up only when runtime and GPU budget allow.
- If you want strict comparability with the current Office baseline, directly reuse the four rows under `Office_Products`.

Additional note: the selector parameters `SELECTED_INTEREST_TOPK` and `EMBEDDING_CANDIDATE_POOL` in `module6-finetune.sh` should be maintained alongside the dataset pairing strategy above. These values are usually calibrated after running `module2` and `module3`, because the best setting depends on the generated user-interest and item-feature outputs.

Current registered defaults in `shell/module6-finetune.sh`:

| Dataset | `SELECTED_INTEREST_TOPK` | `EMBEDDING_CANDIDATE_POOL` |
| --- | --- | --- |
| `Industrial_and_Scientific` | `2` | `5` |

Example:

```bash
DATASET=Industrial_and_Scientific USER_TOP_PCT=10 RECOMMENDED_ITEM_TOPK=2 bash shell/module6-finetune.sh
```

Unless you override them explicitly, the script will auto-fill `SELECTED_INTEREST_TOPK=2` and `EMBEDDING_CANDIDATE_POOL=5`.

## Quick Start

Run from repository root:

Before running the scripts, you can optionally set:

```bash
export HF_ENDPOINT="https://hf-mirror.com"
```

This can help you download Hugging Face models without separately configuring a network proxy in some environments.

```bash
bash shell/preprocess.sh
bash shell/module1.sh
bash shell/module2.sh
bash shell/module3.sh
bash shell/module6-finetune.sh
bash shell/module6-explain.sh
bash shell/module6-evaluate.sh
```

If you want to reproduce a full `Movies_and_TV` experiment directly, run the following commands in order.

```bash
# Preprocess

DATASET=Movies_and_TV \
bash shell/preprocess.sh

# Recommendation

DATASET=Movies_and_TV TOPK=1/5/10/50/100 STAGES="transfer recommend" \
bash shell/module1.sh

# User interests

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
bash shell/module2.sh

# Item features

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 \
bash shell/module3.sh

# Evidence-aware reranking

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=10 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=50 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=10 STAGES="publish" \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=50 STAGES="publish" \
bash shell/module1-rerank.sh

DATASET=Movies_and_TV USER_TOP_PCT=0.01 RECOMMENDED_ITEM_TOPK=100 STAGES="publish" \
bash shell/module1-rerank.sh

# Generate pseudo-gold references

DATASET=Movies_and_TV USER_TOP_PCT=0.01 STAGES="pseudo-gold" \
bash shell/module6-finetune.sh

# Explanation generation

## Finetuned vs non-finetuned

### Use Llama-8B as the non-finetuned model

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
BASE_MODEL_PATH=meta-llama/Meta-Llama-3.1-8B-Instruct \
EXPLAIN_OUTPUT_NAME=w-o-finetune/no-finetune \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### Use Qwen-14B to simulate the finetuned model

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-finetune/pseudo-finetune \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## history-only vs user-interest vs item-feature vs joint (pseudo-finetuned)

### history-only

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=history_only \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/history-only \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### user-interest

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=user_interest \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/user-interest \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### item-feature

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=item_feature \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/item-feature \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

### joint

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
TARGET_KINDS=joint \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
EXPLAIN_OUTPUT_NAME=w-o-context/joint \
NUM_GENERATIONS=2 \
USE_ROUTING=0 \
bash shell/module6-explain.sh

## Without interest selection vs with interest selection

### Without interest selection

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
INTEREST_SELECTOR=none \
EXPLAIN_OUTPUT_NAME=w-o-selector/no-selector \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### With interest selection

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
INTEREST_SELECTOR=embedding_llm \
EXPLAIN_OUTPUT_NAME=w-o-selector/embedding_llm_selector \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## Without routing vs with routing

### Without routing

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USE_ROUTING=0 \
TARGET_KINDS=joint \
EXPLAIN_OUTPUT_NAME=w-o-routing/no-routing \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### With routing

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USE_ROUTING=1 \
EXPLAIN_OUTPUT_NAME=w-o-routing/with-routing \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

## Without reranking vs with reranking

### Without reranking

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
RECOMMENDATION_FILE=/home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/top5_base.txt \
EXPLAIN_OUTPUT_NAME=w-o-rerank/no-rerank \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

### With reranking

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
HISTORY_ONLY_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
USER_INTEREST_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
ITEM_FEATURE_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
JOINT_MODEL_PATH=Qwen/Qwen2.5-14B-Instruct-AWQ \
RECOMMENDATION_FILE=/home/jingxin-wang/paper/explain_agent/code/module6/explain/data/Movies_and_TV/top5.txt \
EXPLAIN_OUTPUT_NAME=w-o-rerank/with-rerank \
NUM_GENERATIONS=2 \
bash shell/module6-explain.sh

# Evaluation

## Finetuned vs non-finetuned

DATASET=Movies_and_TV USER_TOP_PCT=0.01 STAGES="compare" \
MODELS_CSV="w-o-finetune/no-finetune,w-o-finetune/pseudo-finetune" \
bash shell/module6-evaluate.sh

## Different context settings

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-context/history-only,w-o-context/user-interest,w-o-context/item-feature,w-o-context/joint" \
bash shell/module6-evaluate.sh

## Interest selection ablation

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-selector/no-selector,w-o-selector/embedding_llm_selector" \
bash shell/module6-evaluate.sh

## Routing ablation

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-routing/no-routing,w-o-routing/with-routing" \
bash shell/module6-evaluate.sh

## Reranking ablation

DATASET=Movies_and_TV USER_TOP_PCT=0.01 \
MODELS_CSV="w-o-rerank/no-rerank,w-o-rerank/with-rerank" \
bash shell/module6-evaluate.sh
```

## Workflow Overview

| Step | Script | Main Input | Main Output | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `shell/preprocess.sh` | Raw dataset files | `code/preprocess/outputs/<DATASET>/...` | Convert each dataset into unified CSV/JSON files |
| 2 | `shell/module1.sh` | `interact.csv` | recommendation txt files | Train SASRec and generate recommendations |
| 3 | `shell/module2.sh` | `history.csv`, `review.csv`, `meta_item.csv` | user-interest outputs and analysis | Extract user interest points |
| 4 | `shell/module3.sh` | recommendation txt, `review.csv`, `meta_item.csv` | item-feature outputs and analysis | Extract item features for recommended items |
| 5 | `shell/module6-finetune.sh` | module2/module3 outputs and recommendation results | pseudo-gold, SFT data, LoRA/merged models | Build training data and finetune explanation models |
| 6 | `shell/module6-explain.sh` | finetuned models plus routing inputs | merged explanation CSV files | Generate final explanations |
| 7 | `shell/module6-evaluate.sh` | generated explanations and pseudo-gold references | evaluation summaries | Evaluate explanation quality |

## How To Use This Repository

### 1. Choose Your Dataset

The repo currently contains processed outputs for multiple datasets such as `Video_Games`, `Office_Products`, `Movies_and_TV`, `Industrial_and_Scientific`, `TripAdvisor`, and `Yelp`.

- Use `DATASET=<name>` to switch datasets
- Use `DATASET_TYPE=amazon`, `tripadvisor`, or `yelp` only for preprocessing
- For Amazon subsets such as `Video_Games`, `Office_Products`, `Movies_and_TV`, and `Industrial_and_Scientific`, use `DATASET_TYPE=amazon`

### 2. Run The Pipeline Step By Step

Typical full run:

```bash
DATASET=Video_Games DATASET_TYPE=amazon bash shell/preprocess.sh
DATASET=Video_Games bash shell/module1.sh
DATASET=Video_Games bash shell/module2.sh
DATASET=Video_Games bash shell/module3.sh
DATASET=Video_Games bash shell/module6-finetune.sh
DATASET=Video_Games bash shell/module6-explain.sh
DATASET=Video_Games bash shell/module6-evaluate.sh
```

### 3. Understand What Each Step Consumes

- `preprocess.sh` creates the shared base files used by all later stages
- `module1.sh` reads `code/preprocess/outputs/<DATASET>/interact.csv`
- `module2.sh` reads the preprocessed data copied into `code/module2/data/<DATASET>/`
- `module3.sh` reads the preprocessed data in `code/module3/data/<DATASET>/` plus recommendation outputs from `module1`
- `module6-finetune.sh` depends on outputs from `module2`, `module3`, and recommendation files
- `module6-explain.sh` depends on the finetuned models generated by `module6-finetune.sh`
- `module6-evaluate.sh` depends on the explanation outputs and pseudo-gold references

### 4. Know When You Can Skip Steps

- Skip `preprocess.sh` if `code/preprocess/outputs/<DATASET>/` is already ready
- Skip `module1.sh` if recommendation files have already been generated and published
- Skip `module2.sh` or `module3.sh` if the corresponding analysis outputs already exist and you do not need to regenerate them
- Skip `module6-finetune.sh` if pseudo-gold, SFT data, and finetuned models already exist
- Run only `module6-explain.sh` and `module6-evaluate.sh` if you are iterating on explanation generation and evaluation

### 5. Track Key Output Locations

| Stage | Key Output Location |
| --- | --- |
| Preprocess | `code/preprocess/outputs/<DATASET>/` |
| Recommendation | `code/module1/SASRec/SASRec.pytorch/python/recommend/<DATASET>/` and published files under `code/module3/data/<DATASET>/` |
| User Interest | `code/module2/output/<DATASET>/` |
| Item Feature | `code/module3/output/<DATASET>/` |
| Finetuning Data / Models | `code/module6/LLaMA-Factory/data/<DATASET>/` and `code/module6/LLaMA-Factory/models/explain_agent/` |
| Explanations | `code/module6/explain/outputs/<DATASET>/` |
| Evaluation | `code/module6/explain/evaluate-result/<DATASET>/` |

## How To Pass Parameters

All script parameters are passed via environment variables:

```bash
VAR1=value VAR2=value bash shell/module6-explain.sh
```


## Parameter Reference

### `shell/preprocess.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `DATASET` | `Video_Games` | Dataset name |
| `DATASET_TYPE` | `amazon` | Raw data type: `amazon/tripadvisor/yelp` |
| `STAGES` | `prepare publish` | Stage list to run |
| `OUTPUT_DIR` | `code/preprocess/outputs/$DATASET` | Preprocess output directory |

#### Amazon Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `INTER_PATH` | empty | Optional Amazon interaction file path |
| `META_PATH` | empty | Optional Amazon metadata file path |

#### TripAdvisor Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `REVIEW_PATH` | empty | Optional TripAdvisor reviews CSV path |
| `OFFERING_PATH` | empty | Optional TripAdvisor offerings CSV path |

#### Yelp Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `REVIEW_PATH` | empty | Optional Yelp review JSON path |
| `BUSINESS_PATH` | empty | Optional Yelp business JSON path |
| `PHOTO_PATH` | empty | Optional Yelp photo metadata path |
| `PHOTOS_DIR` | empty | Optional Yelp photo image directory |
| `MAX_PHOTOS_PER_BUSINESS` | `5` | Max stored photos per business |

#### Publish Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PUBLISH_TO_MODULE2` | `1` | Copy outputs to module2 data directory |
| `PUBLISH_TO_MODULE3` | `0` | Copy outputs to module3 data directory |
| `PUBLISH_TO_MODULE6` | `0` | Copy outputs to module6 data directory |
| `MODULE2_DATA_DIR` | `code/module2/data/$DATASET` | Publish destination for module2 |
| `MODULE3_DATA_DIR` | `code/module3/data/$DATASET` | Publish destination for module3 |
| `MODULE6_DATA_DIR` | `code/module6/explain/data/$DATASET` | Publish destination for module6 |

### `shell/module1.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `DATASET` | `Video_Games` | Dataset name |
| `STAGES` | `transfer train recommend publish` | Stage list to run |
| `INPUT_CSV` | `code/preprocess/outputs/$DATASET/interact.csv` | Input interaction CSV |
| `OUTPUT_TXT` | `code/module1/SASRec/SASRec.pytorch/python/data/$DATASET.txt` | SASRec-formatted interaction file |

#### SASRec Training Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `TRAIN_DIR` | `lr0.0005` | Training output folder suffix |
| `BATCH_SIZE` | `64` | Training batch size |
| `LR` | `0.0005` | Learning rate |
| `MAXLEN` | `200` | Max sequence length |
| `HIDDEN_UNITS` | `50` | Hidden dimension |
| `NUM_BLOCKS` | `2` | Number of transformer blocks |
| `NUM_HEADS` | `1` | Number of attention heads |
| `DROPOUT_RATE` | `0.1` | Dropout rate |
| `L2_EMB` | `0.0` | Embedding L2 regularization |
| `NUM_EPOCHS` | `100` | Number of training epochs |
| `DEVICE` | `cuda` | Training / inference device |
| `NORM_FIRST` | `0` | Use `--norm_first` when set to `1` |

#### Recommendation Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `TOPK` | `10` | Number of recommended items per user |
| `STATE_DICT_PATH` | derived from training params | Trained SASRec checkpoint path |
| `RECOMMEND_OUTPUT_FILE` | `code/module1/SASRec/SASRec.pytorch/python/recommend/${DATASET}/${DATASET}_${REC_MODEL}_top${TOPK}.txt` | Recommendation output file |

#### Publish Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PUBLISH_TO_MODULE3` | `0` | Copy recommendation file to module3 data directory |
| `MODULE3_DATA_DIR` | `code/module3/data/$DATASET` | Publish destination for module3 |

### `shell/module2.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter path |
| `DATASET` | `Video_Games` | Dataset name |
| `USER_TOP_PCT` | `1` | User keep ratio (integer values are formatted downstream as `1.0`) |
| `SUBSET_STRATEGY` | `hybrid` | User subset strategy: `range/spread/hybrid` |
| `USER_REVIEW_MAX_SAMPLES` | `64` | Max sampled reviews per user |
| `USER_REVIEW_SAMPLE_STRATEGY` | `spread` | Review sampling strategy |
| `STAGES` | `review-base review-vision review-finalize combine analyze` | Stage list to run |
| `REVIEW_START_IDX` | `0` | Manual start index for the review pipeline; values greater than `0` override auto resume |
| `USER_INTEREST_START_IDX` | `0` | Manual start index for the `combine` stage |
| `AUTO_RESUME` | `1` | Automatically resume from existing chunks and skip already completed chained stages |

#### Model and Inference Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `BASE_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | Text model |
| `VISION_MODEL_PATH` | `Qwen/Qwen2.5-VL-7B-Instruct` | Vision model |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | vLLM GPU memory utilization |
| `VLLM_MAX_MODEL_LEN` | `4096` | Max context length |
| `VLLM_MAX_NUM_SEQS` | `256` | Max concurrent sequences |
| `VLLM_BATCH_SIZE` | `256` | Text batch size |
| `VLLM_VISION_BATCH_SIZE` | `64` | Vision batch size |
| `VLLM_MAX_IMAGES_PER_PROMPT` | `4` | Max images per prompt |
| `VLLM_INTEREST_MAX_TOKENS_TEXT` | `256` | Output token cap in review-base |
| `VLLM_INTEREST_MAX_TOKENS_VISION` | `512` | Output token cap in review-vision |
| `VLLM_SUMMARY_MAX_TOKENS` | `2048` | Output token cap in review-finalize |

#### Download and Save Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `VISION_DOWNLOAD_WORKERS` | `64` | Image download workers |
| `VISION_DOWNLOAD_TIMEOUT` | `30` | Image download timeout (seconds) |
| `VISION_IMAGE_CACHE_DIR` | `code/module2/output/$DATASET/vision_image_cache` | Image cache directory |
| `BASE_SAVE_STEP` | `200` | Save interval in review-base |
| `FINALIZE_SAVE_STEP` | `200` | Save interval in review-finalize |

### `shell/module3.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `ANALYSIS_PYTHON_BIN` | `python` | Python for analysis script |
| `DATASET` | `Video_Games` | Dataset name |
| `USER_TOP_PCT` | `1` | User keep ratio |
| `SUBSET_STRATEGY` | `hybrid` | User subset strategy |
| `RECOMMENDED_ITEM_TOPK` | `2` | TopK recommended items per user |
| `ITEM_REVIEW_MAX_SAMPLES` | `64` | Max sampled reviews per item |
| `ITEM_REVIEW_SAMPLE_STRATEGY` | `spread` | Item review sampling strategy |
| `STAGES` | `review-base review-vision review-finalize image-vision image-finalize attribute combine analyze` | Stage list to run |
| `ITEM_REVIEW_START_IDX` | `0` | Manual start index for review-related stages; values greater than `0` override auto resume |
| `ITEM_IMAGE_START_IDX` | `0` | Manual start index for image-related stages; values greater than `0` override auto resume |
| `ITEM_ATTRIBUTE_START_IDX` | `0` | Manual start index for the attribute stage; values greater than `0` override auto resume |
| `AUTO_RESUME` | `1` | Automatically resume from existing chunks and skip already completed chained stages |

#### Model and Inference Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `BASE_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | Text model |
| `VISION_MODEL_PATH` | `Qwen/Qwen2.5-VL-7B-Instruct` | Vision model |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | vLLM GPU memory utilization |
| `VLLM_MAX_MODEL_LEN` | `4096` | Max context length |
| `VLLM_MAX_NUM_SEQS` | `256` | Max concurrent sequences |
| `VLLM_BATCH_SIZE` | `256` | Text batch size |
| `VLLM_VISION_BATCH_SIZE` | `256` | Vision batch size |
| `VLLM_MAX_IMAGES_PER_PROMPT` | `4` | Max images per prompt |
| `VLLM_FEATURE_MAX_TOKENS_TEXT` | `256` | Output token cap in review-base |
| `VLLM_FEATURE_MAX_TOKENS_REVIEW_VISION` | `512` | Output token cap in review-vision |
| `VLLM_FEATURE_MAX_TOKENS_IMAGE_VISION` | `1024` | Output token cap in image-vision |
| `VLLM_FEATURE_MAX_TOKENS_ATTRIBUTE` | `2048` | Output token cap in attribute stage |
| `VLLM_SUMMARY_MAX_TOKENS` | `2048` | Output token cap in finalize stages |

#### Download and Save Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `VISION_DOWNLOAD_WORKERS` | `64` | Image download workers |
| `VISION_DOWNLOAD_TIMEOUT` | `30` | Image download timeout (seconds) |
| `VISION_IMAGE_CACHE_DIR` | `code/module3/output/$DATASET/vision_image_cache` | Image cache directory |
| `REVIEW_BASE_SAVE_STEP` | `400` | Save interval in review-base |
| `IMAGE_VISION_SAVE_STEP` | `400` | Save interval in image-vision |
| `ATTRIBUTE_SAVE_STEP` | `400` | Save interval in attribute stage |

### `shell/module6-finetune.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `LLAMAFACTORY_BIN` | `llamafactory-cli` | LLaMA-Factory CLI |
| `ANALYSIS_PYTHON_BIN` | `python` | Python for analysis script |
| `DATASET` | `Video_Games` | Dataset name |
| `USER_TOP_PCT` | `1` | User ratio |
| `SUBSET_STRATEGY` | `hybrid` | User subset strategy |
| `RECOMMENDED_ITEM_TOPK` | `2` | TopK recommendations |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | Target data kinds |
| `SFT_PROMPT_STYLE` | `specialized` | SFT prompt style |
| `STAGES` | `pseudo-gold build-sft-data finetune` | Stage list to run |

#### Interest Selector Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `INTEREST_SELECTOR` | `embedding_llm` | Selector mode: `none/llm/embedding/embedding_llm` |
| `SELECTED_INTEREST_TOPK` | dataset-aware (`Industrial_and_Scientific` -> `2`) | Number of selected interests kept |
| `EMBEDDING_CANDIDATE_POOL` | dataset-aware (`Industrial_and_Scientific` -> `5`) | Embedding coarse-retrieval pool size |
| `EMBEDDING_MODEL_PATH` | empty | Embedding model path |
| `EMBEDDING_DEVICE` | `cuda` | Embedding runtime device |
| `SELECTED_INTEREST_MIN_SCORE` | `0.0` | Min embedding score threshold |
| `MAX_USER_INTEREST_CHARS` | `1024` | Max user-interest text length |

#### Model Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `TEACHER_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | Generation model for pseudo-gold/SFT |
| `SELECTOR_TEACHER_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | Selector LLM model |
| `BASE_MODEL_PATH` | `meta-llama/Meta-Llama-3.1-8B-Instruct` | Base model for LoRA training |

#### vLLM and Export Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | GPU memory utilization |
| `VLLM_MAX_MODEL_LEN` | `4096` | Max context length |
| `VLLM_MAX_NUM_SEQS_PSEUDO_GOLD` | `64` | Pseudo-gold concurrency |
| `VLLM_MAX_NUM_SEQS_SFT` | `128` | SFT generation concurrency |
| `VLLM_MAX_NEW_TOKENS_PSEUDO_GOLD` | `2048` | Pseudo-gold output token cap |
| `VLLM_MAX_NEW_TOKENS_SFT` | `2048` | SFT output token cap |
| `VLLM_BATCH_SIZE_PSEUDO_GOLD` | `256` | Pseudo-gold batch size |
| `LLM_BATCH_SIZE_SFT` | `256` | SFT LLM batch size |
| `SELECTOR_VLLM_MAX_NEW_TOKENS` | `64` | Selector output token cap |
| `SELECTOR_VLLM_BATCH_SIZE` | `64` | Selector batch size |
| `RUN_EXPORT` | `1` | Whether to export merged model |
| `EXPORT_SIZE` | `5` | Export parallelism size |
| `EXPORT_DEVICE` | `cpu` | Export device |

#### Path and Naming Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | Run tag |
| `PSEUDO_GOLD_OUTPUT_DIR` | `code/module6/explain/outputs/$DATASET/pseudo-gold/$TAG` | Pseudo-gold output directory |
| `PSEUDO_GOLD_OUTPUT_FILE` | `pseudo_gold_joint_gen.csv` | Pseudo-gold file name |
| `PSEUDO_GOLD_PROMPT_OUTPUT_FILE` | `pseudo_gold_joint_gen_prompts.csv` | Pseudo-gold prompt file name |
| `SFT_OUTPUT_DIR` | `code/module6/LLaMA-Factory/data/$DATASET` | SFT output directory |

### `shell/module6-explain.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `ANALYSIS_PYTHON_BIN` | `python` | Python for analysis script |
| `DATASET` | `Video_Games` | Dataset name |
| `USER_TOP_PCT` | `1` | User ratio |
| `SUBSET_STRATEGY` | `hybrid` | User subset strategy |
| `RECOMMENDED_ITEM_TOPK` | `2` | TopK recommendations |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | Target explain kinds |
| `PROMPT_TYPE` | `specialized` | Prompt style |
| `NUM_GENERATIONS` | `2` | Number of generations per sample |
| `STAGES` | `explain` | Stage list to run |

#### Interest Selector Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `INTEREST_SELECTOR` | `embedding_llm` | Selector mode |
| `SELECTED_INTEREST_TOPK` | `2` | Number of selected interests kept |
| `EMBEDDING_CANDIDATE_POOL` | `5` | Embedding coarse candidate pool |
| `EMBEDDING_MODEL_PATH` | empty | Embedding model path |
| `EMBEDDING_DEVICE` | `cpu` | Embedding device |
| `SELECTED_INTEREST_MIN_SCORE` | `0.0` | Selector min score threshold |
| `MAX_USER_INTEREST_CHARS` | `1024` | Max user-interest text length |
| `MAX_ITEM_FEATURE_CHARS` | `1024` | Max item-feature text length |
| `MAX_HISTORY_ITEMS` | `8` | Max history items |

#### Generation Model Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `MODEL_ROOT` | `code/module6/LLaMA-Factory/models/explain_agent` | Root directory for finetuned models |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | GPU memory utilization |
| `VLLM_MAX_MODEL_LEN` | `4096` | Max context length |
| `VLLM_MAX_NUM_SEQS` | `256` | Max concurrent sequences |
| `VLLM_MAX_NEW_TOKENS` | `2048` | Explanation output token cap |
| `VLLM_BATCH_SIZE` | `256` | Explanation generation batch size |

#### Selector LLM Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `SELECTOR_VLLM_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | Selector LLM model |
| `SELECTOR_VLLM_MAX_NEW_TOKENS` | `64` | Selector output token cap |
| `SELECTOR_VLLM_BATCH_SIZE` | `256` | Selector batch size |

#### Output Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | Run tag |
| `EXPLAIN_OUTPUT_ROOT` | `code/module6/explain/outputs/$DATASET` | Explain output root |
| `EXPLAIN_OUTPUT_NAME` | `ours` | Output directory name |

### `shell/module6-evaluate.sh`

#### Basic Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `PYTHON_BIN` | `python` | Python interpreter |
| `DATASET` | `Video_Games` | Dataset name |
| `USER_TOP_PCT` | `1` | User ratio (used to build `TAG`) |
| `RECOMMENDED_ITEM_TOPK` | `2` | TopK recommendations (used to build `TAG`) |
| `TARGET_KINDS` | `history_only user_interest item_feature joint` | Kinds evaluated in split mode |
| `EVAL_LAYOUT` | `merged` | Evaluation layout: `merged/split/both` |
| `TAG` | `${USER_TOP_PCT}+top${RECOMMENDED_ITEM_TOPK}` | Run tag |

#### Path and Reference Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `OUT_ROOT` | `code/module6/explain/outputs/$DATASET` | Explain output root |
| `EVAL_ROOT` | `code/module6/explain/evaluate-result/$DATASET` | Evaluation output root |
| `PSEUDO_GOLD_OUTPUT_DIR` | `code/module6/explain/outputs/$DATASET/pseudo-gold` | Pseudo-gold reference directory |
| `PSEUDO_GOLD_OUTPUT_FILE` | `pseudo_gold_joint_gen.csv` | Pseudo-gold reference file |
| `REFERENCE_FILE` | `$PSEUDO_GOLD_OUTPUT_DIR/$TAG/$PSEUDO_GOLD_OUTPUT_FILE` | Optional explicit reference file |
| `REFERENCE_COL` | `pseudo_gold` | Reference column name |

#### Metric Group Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `METRIC_GROUPS` | `lexical llm semantic other` | Metric groups to evaluate |
| `COMPARE_GROUPS` | `lexical llm semantic other` | Comparison groups to summarize |
| `MAX_SAMPLES` | `0` | Max number of evaluated samples (`0` = all) |

#### LLM Judge Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `FAST_EVAL` | `1` | Fast mode switch (overrides some parameters) |
| `LLM_MODEL_PATH` | `Qwen/Qwen2.5-14B-Instruct-AWQ` | LLM judge model |
| `LLM_INFER_BACKEND` | `vllm` | LLM judge backend |
| `VLLM_GPU_MEMORY_UTILIZATION` | `0.85` | Judge GPU memory utilization |
| `VLLM_MAX_MODEL_LEN` | `4096` | Judge max context length |
| `VLLM_MAX_NUM_SEQS` | `256` (`384` when `FAST_EVAL=1`) | Judge concurrency |
| `VLLM_MAX_NEW_TOKENS_LLM` | `64` (`48` when `FAST_EVAL=1`) | Judge output token cap |
| `LLM_BATCH_SIZE` | `256` (`384` when `FAST_EVAL=1`) | Judge batch size |

#### Semantic and Other Metric Parameters

| Variable | Default | Description |
| --- | --- | --- |
| `DEVICE` | `cuda:0` | Evaluation device |
| `BART_REPO_PATH` | `code/module6/explain/evaluate/BARTScore` | BARTScore source directory |
| `BART_CHECKPOINT` | `facebook/bart-large-cnn` | BARTScore checkpoint |
| `BERT_LANG` | `en` | BERTScore language |
| `BLEURT_CHECKPOINT` | `lucadiliello/BLEURT-20-D12` | BLEURT checkpoint |
| `BLEURT_BACKEND` | `pytorch` | BLEURT backend |
| `BATCH_SIZE_BART` | `32` | BARTScore batch size |
| `BATCH_SIZE_BERT` | `32` | BERTScore batch size |
| `BATCH_SIZE_BLEURT` | `64` | BLEURT batch size |
| `GPTSCORE_CHECKPOINT` | `google/flan-t5-base` | GPTScore checkpoint |
| `GPTSCORE_BATCH_SIZE` | `4` (`12` when `FAST_EVAL=1`) | GPTScore batch size |
| `GPTSCORE_ASPECT` | `quality` | GPTScore scoring aspect |

## Recommended Execution Order

1. `bash shell/preprocess.sh`
2. `bash shell/module1.sh`
3. `bash shell/module2.sh`
4. `bash shell/module3.sh`
5. `bash shell/module6-finetune.sh`
6. `bash shell/module6-explain.sh`
7. `bash shell/module6-evaluate.sh`

## Common Command Templates

Run preprocessing only:

```bash
DATASET=Video_Games DATASET_TYPE=amazon \
bash shell/preprocess.sh
```

Run recommendation only:

```bash
DATASET=Video_Games DEVICE=cuda NUM_EPOCHS=100 TOPK=10 \
bash shell/module1.sh
```

Run explanation generation only:

```bash
DATASET=Video_Games USER_TOP_PCT=1 RECOMMENDED_ITEM_TOPK=2 \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-explain.sh
```

Run merged evaluation without LLM judge (more stable):

```bash
DATASET=Video_Games TAG='1.0+top2' EVAL_LAYOUT=merged \
METRIC_GROUPS='lexical semantic other' \
COMPARE_GROUPS='lexical semantic other' \
MPLCONFIGDIR=/tmp/matplotlib \
PYTHON_BIN=/home/jingxin-wang/miniconda3/envs/explain_agent_llama_factory/bin/python \
bash shell/module6-evaluate.sh
```
