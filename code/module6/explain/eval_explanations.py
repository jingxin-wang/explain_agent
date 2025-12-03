import argparse
import json
import os
import glob
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
from tqdm import tqdm

from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from rouge_score import rouge_scorer

from call_llm_local import call_llm_no_image

# ============ 统一输出目录 ============

EVAL_DIR = "evaluate"
os.makedirs(EVAL_DIR, exist_ok=True)

# ============ LLM 评估提示词 ============

EVAL_PROMPT_WITH_REF = """
You are an expert evaluator for recommendation explanations.

A user wrote the following review about an item:
[REVIEW]
{review}
[/REVIEW]

The system generated the following explanation for why this item was recommended:
[EXPLANATION]
{explanation}
[/EXPLANATION]

Please evaluate the explanation compared with the review along four dimensions:

1. Relevance: how relevant the explanation is to the content and intent of the review.
2. Coherence: how clear and logically organized the explanation is.
3. Faithfulness: how well the explanation is supported by the information implied in the review (avoid hallucination).
4. Overall: your overall judgment of the explanation quality.

For each dimension, give a score from 0 to 10 (integer), where:
0 = very bad, 10 = excellent.

You MUST respond in strict JSON format, like:
{{
  "relevance": 0-10,
  "coherence": 0-10,
  "faithfulness": 0-10,
  "overall": 0-10
}}
Do not add any extra text.
""".strip()


EVAL_PROMPT_NO_REF = """
You are an expert evaluator for recommendation explanations.

The system generated the following explanation for why an item was recommended:
[EXPLANATION]
{explanation}
[/EXPLANATION]

There is NO reference review available. Please judge the explanation only by its intrinsic quality:

1. Plausibility: how reasonable and believable the explanation is as a recommendation rationale.
2. Coherence: how clear and logically organized the explanation is.
3. Helpfulness: how much the explanation could help a user understand the recommendation.
4. Overall: your overall judgment of the explanation quality.

For each dimension, give a score from 0 to 10 (integer), where:
0 = very bad, 10 = excellent.

You MUST respond in strict JSON format, like:
{{
  "plausibility": 0-10,
  "coherence": 0-10,
  "helpfulness": 0-10,
  "overall": 0-10
}}
Do not add any extra text.
""".strip()


# ============ 传统指标：BLEU / ROUGE ============

_smooth = SmoothingFunction().method1
_rouge_scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)


def _tokenize(text: str) -> List[str]:
    return str(text).strip().split()


def compute_bleu_scores(ref: str, hyp: str) -> Dict[str, float]:
    ref_tokens = [_tokenize(ref)]
    hyp_tokens = _tokenize(hyp)

    scores: Dict[str, float] = {}
    # BLEU-1 ~ BLEU-4
    for n in range(1, 5):
        weights = tuple([1.0 / n] * n) + tuple([0.0] * (4 - n))
        # 截断到前 n-gram
        weights = weights[:n]
        scores[f"bleu{n}"] = sentence_bleu(
            ref_tokens,
            hyp_tokens,
            weights=weights,
            smoothing_function=_smooth,
        )
    return scores


def compute_rouge_l(ref: str, hyp: str) -> float:
    scores = _rouge_scorer.score(ref, hyp)
    return scores["rougeL"].fmeasure


# ============ LLM 打分 ============

def call_llm_score(
    explanation: str,
    review: Optional[str] = None,
    with_ref: bool = True,
) -> Dict[str, float]:
    """
    with_ref=True 且有 review 时，使用带参考评论的提示词；
    否则使用无参考评论的提示词。
    """
    if with_ref and review is not None and str(review).strip():
        prompt = EVAL_PROMPT_WITH_REF.format(
            review=str(review).strip(),
            explanation=str(explanation).strip(),
        )
    else:
        prompt = EVAL_PROMPT_NO_REF.format(
            explanation=str(explanation).strip()
        )

    resp = call_llm_no_image(prompt)
    text = str(resp).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # 尝试简单修复（比如多余文本），否则返回空
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            data = json.loads(text[start:end])
        except Exception:
            return {}

    # 将所有可解析的数值转 float
    result: Dict[str, float] = {}
    for k, v in data.items():
        try:
            result[k] = float(v)
        except Exception:
            continue
    return result


# ============ 单次评估逻辑（一个 explain_file） ============

def evaluate_once(
    review_file: str,
    explain_file: str,
    output_file: str,
    max_samples: int = 0,
    use_llm_score: bool = False,
):
    print(f"\n========== Evaluating file: {explain_file} ==========")

    # 读取解释结果：user_id,item_id,have_review,explain
    explains = pd.read_csv(explain_file)

    # 读取原始评论：user_id,item_id,reviewText
    reviews = pd.read_csv(review_file)

    # 左连接：保留所有解释，有评论的带上 reviewText
    df = explains.merge(
        reviews[["user_id", "item_id", "reviewText"]],
        on=["user_id", "item_id"],
        how="left",
    )

    if max_samples > 0:
        df = df.head(max_samples)

    print(f"Total explanations (in file): {len(explains)}")
    print(f"After merge (for evaluation): {len(df)}")

    # 结果字段
    df["bleu1"] = np.nan
    df["bleu2"] = np.nan
    df["bleu3"] = np.nan
    df["bleu4"] = np.nan
    df["rougeL"] = np.nan

    # LLM 评分字段（有参考和无参考统一一个 overall 列，其他维度分别存）
    df["llm_overall"] = np.nan
    df["llm_relevance"] = np.nan       # 有参考时填
    df["llm_coherence"] = np.nan
    df["llm_faithfulness"] = np.nan
    df["llm_plausibility"] = np.nan    # 无参考时填
    df["llm_helpfulness"] = np.nan

    bleu_keys = ["bleu1", "bleu2", "bleu3", "bleu4"]

    # 统计计数：有评论的样本数、LLM 打分次数
    count_with_review = 0
    count_llm_with_ref = 0
    count_llm_no_ref = 0

    for idx, row in tqdm(df.iterrows(), total=len(df)):
        expl = row["explain"]
        review = row["reviewText"]

        has_review = pd.notna(review) and str(review).strip() != ""

        # 1) 有评论：跑 BLEU / ROUGE + LLM(with_ref=True)
        if has_review:
            count_with_review += 1

            # 传统指标
            bleu_scores = compute_bleu_scores(review, expl)
            rouge_l = compute_rouge_l(review, expl)

            for k in bleu_keys:
                df.at[idx, k] = bleu_scores.get(k, np.nan)
            df.at[idx, "rougeL"] = rouge_l

            # LLM 评分（带参考）
            if use_llm_score:
                llm_scores = call_llm_score(
                    explanation=expl,
                    review=review,
                    with_ref=True,
                )
                count_llm_with_ref += 1

                if "overall" in llm_scores:
                    df.at[idx, "llm_overall"] = llm_scores["overall"]
                if "relevance" in llm_scores:
                    df.at[idx, "llm_relevance"] = llm_scores["relevance"]
                if "coherence" in llm_scores:
                    df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                if "faithfulness" in llm_scores:
                    df.at[idx, "llm_faithfulness"] = llm_scores["faithfulness"]

        # 2) 无评论：只跑 LLM(with_ref=False)，BLEU/ROUGE 保持 NaN
        else:
            if use_llm_score:
                llm_scores = call_llm_score(
                    explanation=expl,
                    review=None,
                    with_ref=False,
                )
                count_llm_no_ref += 1

                if "overall" in llm_scores:
                    df.at[idx, "llm_overall"] = llm_scores["overall"]
                if "plausibility" in llm_scores:
                    df.at[idx, "llm_plausibility"] = llm_scores["plausibility"]
                if "coherence" in llm_scores:
                    df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                if "helpfulness" in llm_scores:
                    df.at[idx, "llm_helpfulness"] = llm_scores["helpfulness"]

    # ============ 保存带指标的结果，统一写到 evaluate 目录 ============

    # 如果给的是绝对路径就直接用，否则写到 evaluate/ 下
    if os.path.isabs(output_file):
        out_file = output_file
    else:
        out_file = os.path.join(EVAL_DIR, output_file)

    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    df.to_csv(out_file, index=False, encoding="utf-8")
    print(f"\nSaved evaluation results to {out_file}")

    # 打印统计信息
    print("\n=== Evaluation sample counts ===")
    print(f"Samples WITH review (used for BLEU/ROUGE): {count_with_review}")
    if use_llm_score:
        print(f"LLM evaluations WITH reference review: {count_llm_with_ref}")
        print(f"LLM evaluations WITHOUT reference review: {count_llm_no_ref}")

    # 汇总打印：有评论样本的传统指标平均值
    has_ref_mask = df["reviewText"].notna() & (df["reviewText"].astype(str).str.strip() != "")
    if has_ref_mask.any():
        print("\n=== Traditional metrics (only samples WITH review) ===")
        for k in bleu_keys + ["rougeL"]:
            mean_val = df.loc[has_ref_mask, k].mean()
            print(f"{k}: {mean_val:.4f}")
    else:
        print("\nNo samples with reviewText, skip BLEU/ROUGE summary.")

    # LLM 评分汇总（全部样本）
    if use_llm_score:
        print("\n=== LLM-based scores (all samples) ===")
        for col in [
            "llm_overall",
            "llm_relevance",
            "llm_coherence",
            "llm_faithfulness",
            "llm_plausibility",
            "llm_helpfulness",
        ]:
            if df[col].notna().any():
                print(f"{col}: {df[col].mean():.4f}")


# ============ 主入口：支持单文件 / 批量 ============

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--review_file",
        type=str,
        default="data/reviews.csv",
        help="原始评论文件，包含 user_id,item_id,reviewText",
    )
    parser.add_argument(
        "--explain_file",
        type=str,
        default="recommend_explain.csv",
        help="单文件评估时使用的解释结果文件，包含 user_id,item_id,explain",
    )
    parser.add_argument(
        "--explain_pattern",
        type=str,
        default=None,
        help="批量评估时的解释文件通配符，例如 'outputs/recommend_explain*.csv'",
    )
    parser.add_argument(
        "--output_file",
        type=str,
        default="eval_results.csv",
        help="单文件评估时的输出文件名（相对路径时自动写入 evaluate/ 目录）",
    )
    parser.add_argument(
        "--max_samples",
        type=int,
        default=0,
        help=">0 则只评前 N 条，为 0 表示全部",
    )
    parser.add_argument(
        "--use_llm_score",
        action="store_true",
        default=False,
        help="是否启用 LLM 打分（调用 call_llm_no_image）",
    )
    # 兼容你之前用过的 --use_llm
    parser.add_argument(
        "--use_llm",
        action="store_true",
        default=False,
        help="alias of --use_llm_score",
    )

    args = parser.parse_args()
    if args.use_llm:
        args.use_llm_score = True

    # 批量模式：使用 explain_pattern
    if args.explain_pattern:
        files = sorted(glob.glob(args.explain_pattern))
        if not files:
            print(f"No explain files matched pattern: {args.explain_pattern}")
        else:
            print(f"Found {len(files)} explain files: {files}")
            for f in files:
                base = os.path.splitext(os.path.basename(f))[0]  # e.g. recommend_explain_10
                out_name = f"eval_{base}.csv"
                evaluate_once(
                    review_file=args.review_file,
                    explain_file=f,
                    output_file=out_name,
                    max_samples=args.max_samples,
                    use_llm_score=args.use_llm_score,
                )
    else:
        # 单文件模式
        evaluate_once(
            review_file=args.review_file,
            explain_file=args.explain_file,
            output_file=args.output_file,
            max_samples=args.max_samples,
            use_llm_score=args.use_llm_score,
        )
