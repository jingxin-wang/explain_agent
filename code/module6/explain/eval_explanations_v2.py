import argparse
import json
import os
import glob
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tqdm import tqdm

from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from rouge_score import rouge_scorer

from call_llm_local import call_llm_no_image

# ============ 统一输出目录 ============

EVAL_DIR = "evaluate-result"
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
{
  "relevance": 0-10,
  "coherence": 0-10,
  "faithfulness": 0-10,
  "overall": 0-10
}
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
{
  "plausibility": 0-10,
  "coherence": 0-10,
  "helpfulness": 0-10,
  "overall": 0-10
}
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


# ============ 新增：BARTScore / BERTScore / BLEURT（仅对有 review 的样本） ============

def setup_bart_scorer(bart_repo_path: Optional[str], device: str, checkpoint: str):
    """
    可选：初始化 BARTScorer。
    - 若提供 bart_repo_path，则 sys.path.append 进去再导入。
    - 返回实例或 None（导入失败时）。
    """
    if bart_repo_path:
        sys.path.append(bart_repo_path)
    try:
        from bart_score import BARTScorer  # type: ignore
        scorer = BARTScorer(device=device, checkpoint=checkpoint)
        return scorer
    except Exception as e:
        print(f"[WARN] BARTScore 初始化失败：{e}. 将跳过 BARTScore。")
        return None


def compute_bartscore_batch(
    scorer,
    candidates: List[str],
    references: List[str],
) -> List[float]:
    """
    批量计算 BARTScore（候选 -> 参考）。若 scorer 为 None，返回等长度 NaN。
    """
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)
    try:
        scores = scorer.score(candidates, references)
        return [float(s) for s in scores]
    except Exception as e:
        print(f"[WARN] BARTScore 计算失败：{e}. 本批次记为 NaN。")
        return [np.nan] * len(candidates)


def compute_bertscore_batch(
    candidates: List[str],
    references: List[str],
    lang: str = "en",
) -> Tuple[List[float], List[float], List[float]]:
    """
    批量计算 BERTScore（P/R/F1）。导入失败或异常返回 NaN。
    """
    if len(candidates) == 0:
        n = 0
        return [np.nan]*n, [np.nan]*n, [np.nan]*n
    try:
        from bert_score import score as bert_score  # type: ignore
    except Exception as e:
        print(f"[WARN] 无法导入 bert_score：{e}. 将跳过 BERTScore。")
        n = len(candidates)
        return [np.nan]*n, [np.nan]*n, [np.nan]*n

    try:
        P, R, F1 = bert_score(candidates, references, lang=lang)
        return [float(x) for x in P], [float(x) for x in R], [float(x) for x in F1]
    except Exception as e:
        print(f"[WARN] BERTScore 计算失败：{e}. 本批次记为 NaN。")
        n = len(candidates)
        return [np.nan]*n, [np.nan]*n, [np.nan]*n


def setup_bleurt_scorer(checkpoint: str, force_cpu: bool = False):
    """
    可选：初始化 BLEURT Scorer。
    - force_cpu=True 时，设置 CUDA_VISIBLE_DEVICES='-1'（需在导入 TF/BLEURT 前设置）。
    - 若 TF 已被提前导入，则尝试在运行时屏蔽 GPU 可见性。
    - checkpoint 支持相对/绝对路径。
    """
    try:
        if force_cpu:
            # 1) 环境变量兜底（若 TF 未导入，生效最佳）
            os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

            # 2) 若 TF 已被导入，则尝试运行时屏蔽 GPU
            if "tensorflow" in sys.modules:
                try:
                    import tensorflow as tf
                    tf.config.set_visible_devices([], "GPU")
                    print("[INFO] TensorFlow visible GPUs (BLEURT):",
                          tf.config.list_physical_devices("GPU"))
                except Exception as e:
                    print(f"[WARN] Could not hide TF GPUs in setup: {e}")

        # 懒加载，保证上面的处理尽可能生效
        from bleurt import score as bleurt_score  # type: ignore
        scorer = bleurt_score.BleurtScorer(checkpoint)
        return scorer
    except Exception as e:
        print(f"[WARN] BLEURT 初始化失败：{e}. 将跳过 BLEURT。")
        return None


def compute_bleurt_batch(
    scorer,
    candidates: List[str],
    references: List[str],
) -> List[float]:
    """
    批量计算 BLEURT。若 scorer 为 None，返回 NaN。
    """
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)
    try:
        scores = scorer.score(references=references, candidates=candidates)
        return [float(s) for s in scores]
    except Exception as e:
        print(f"[WARN] BLEURT 计算失败：{e}. 本批次记为 NaN。")
        return [np.nan] * len(candidates)


# ============ 单次评估逻辑（一个 explain_file） ============

def evaluate_once(
    review_file: str,
    explain_file: str,
    output_file: str,
    max_samples: int = 0,
    use_llm_score: bool = False,
    # 新增参数：是否启用三种分数
    enable_bartscore: bool = False,
    enable_bertscore: bool = False,
    enable_bleurt: bool = False,
    # 新增参数：三者相关配置
    bart_repo_path: Optional[str] = None,
    bart_checkpoint: str = "facebook/bart-large-cnn",
    device: str = "cuda:0",
    bert_lang: str = "en",
    bleurt_checkpoint: Optional[str] = None,
    bleurt_force_cpu: bool = False,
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

    # 新增：BARTScore / BERTScore / BLEURT 列
    df["bartscore"] = np.nan
    df["bertscore_p"] = np.nan
    df["bertscore_r"] = np.nan
    df["bertscore_f1"] = np.nan
    df["bleurt"] = np.nan

    bleu_keys = ["bleu1", "bleu2", "bleu3", "bleu4"]

    # 统计计数：有评论的样本数、LLM 打分次数
    count_with_review = 0
    count_llm_with_ref = 0
    count_llm_no_ref = 0

    # 先做逐行的传统指标 +（可选）LLM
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

    # ============ 新增部分：对有评论样本批量计算三种分数 ============
    has_ref_mask = df["reviewText"].notna() & (df["reviewText"].astype(str).str.strip() != "")
    idx_list = df.index[has_ref_mask].tolist()

    if len(idx_list) > 0:
        references = df.loc[idx_list, "reviewText"].astype(str).tolist()
        candidates = df.loc[idx_list, "explain"].astype(str).tolist()

        # BARTScore
        if enable_bartscore:
            print("[INFO] 初始化 BARTScore...")
            bart_scorer = setup_bart_scorer(
                bart_repo_path=bart_repo_path,
                device=device,
                checkpoint=bart_checkpoint,
            )
            print("[INFO] 计算 BARTScore（候选->参考）...")
            bart_scores = compute_bartscore_batch(bart_scorer, candidates, references)
            for i, s in zip(idx_list, bart_scores):
                df.at[i, "bartscore"] = s

        # BERTScore
        if enable_bertscore:
            print(f"[INFO] 计算 BERTScore（lang={bert_lang}) ...")
            P, R, F1 = compute_bertscore_batch(candidates, references, lang=bert_lang)
            for i, p, r, f1 in zip(idx_list, P, R, F1):
                df.at[i, "bertscore_p"] = p
                df.at[i, "bertscore_r"] = r
                df.at[i, "bertscore_f1"] = f1

        # BLEURT
        if enable_bleurt:
            # 默认 checkpoint：脚本同目录下 "BLEURT-20"
            here = os.path.dirname(os.path.abspath(__file__))
            ckpt = bleurt_checkpoint or os.path.join(here, "BLEURT-20")
            print(f"[INFO] 初始化 BLEURT（checkpoint={ckpt}）...")
            bleurt_scorer = setup_bleurt_scorer(ckpt, force_cpu=bleurt_force_cpu)
            print("[INFO] 计算 BLEURT ...")
            bleurt_scores = compute_bleurt_batch(bleurt_scorer, candidates, references)
            for i, s in zip(idx_list, bleurt_scores):
                df.at[i, "bleurt"] = s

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

    # 新增：三种分数的平均值（仅有评论样本）
    if has_ref_mask.any():
        print("\n=== Reference-based model metrics (only samples WITH review) ===")
        if "bartscore" in df.columns:
            mv = df.loc[has_ref_mask, "bartscore"].mean()
            if not np.isnan(mv):
                print(f"bartscore: {mv:.4f}")
        if "bertscore_f1" in df.columns:
            p = df.loc[has_ref_mask, "bertscore_p"].mean()
            r = df.loc[has_ref_mask, "bertscore_r"].mean()
            f1 = df.loc[has_ref_mask, "bertscore_f1"].mean()
            if not np.isnan(f1):
                print(f"bertscore_p: {p:.4f}")
                print(f"bertscore_r: {r:.4f}")
                print(f"bertscore_f1: {f1:.4f}")
        if "bleurt" in df.columns:
            mv = df.loc[has_ref_mask, "bleurt"].mean()
            if not np.isnan(mv):
                print(f"bleurt: {mv:.4f}")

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

    # ===== 新增：三种分数的开关与参数 =====
    parser.add_argument("--enable_bartscore", action="store_true", default=False,
                        help="启用 BARTScore（仅对有 review 的样本）")
    parser.add_argument("--enable_bertscore", action="store_true", default=False,
                        help="启用 BERTScore（仅对有 review 的样本）")
    parser.add_argument("--enable_bleurt", action="store_true", default=False,
                        help="启用 BLEURT（仅对有 review 的样本）")

    parser.add_argument("--bart_repo_path", type=str, default="",
                        help="BARTScore 本地仓库路径，例如：/mnt/d/.../BARTScore（会 sys.path.append）")
    parser.add_argument("--bart_checkpoint", type=str, default="facebook/bart-large-cnn",
                        help="BARTScore 使用的 checkpoint")
    parser.add_argument("--device", type=str, default="cuda:0",
                        help="BARTScore device，如 cuda:0 或 cpu")
    parser.add_argument("--bert_lang", type=str, default="en",
                        help="BERTScore 语言，如 en / zh")
    parser.add_argument("--bleurt_checkpoint", type=str, default="",
                        help="BLEURT checkpoint 目录（默认脚本同目录下 BLEURT-20）")
    parser.add_argument("--bleurt_force_cpu", action="store_true", default=False,
                        help="BLEURT 在 CPU 上跑（设置 CUDA_VISIBLE_DEVICES='-1'）")

    args = parser.parse_args()
    if args.use_llm:
        args.use_llm_score = True

    # --- 全局兜底：若要求 BLEURT 走 CPU，必须在任何可能导入 TF 之前设置 ---
    if args.bleurt_force_cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
        # 若 TF 已被其它模块提前导入，运行时再屏蔽一次
        if "tensorflow" in sys.modules:
            try:
                import tensorflow as tf
                tf.config.set_visible_devices([], "GPU")
                print("[INFO] TensorFlow visible GPUs after override:",
                      tf.config.list_physical_devices("GPU"))
            except Exception as e:
                print(f"[WARN] Failed to disable TF GPUs at runtime: {e}")

    # 规范化空字符串为 None
    bart_repo_path = args.bart_repo_path.strip() or None
    bleurt_checkpoint = args.bleurt_checkpoint.strip() or None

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
                    enable_bartscore=args.enable_bartscore,
                    enable_bertscore=args.enable_bertscore,
                    enable_bleurt=args.enable_bleurt,
                    bart_repo_path=bart_repo_path,
                    bart_checkpoint=args.bart_checkpoint,
                    device=args.device,
                    bert_lang=args.bert_lang,
                    bleurt_checkpoint=bleurt_checkpoint,
                    bleurt_force_cpu=args.bleurt_force_cpu,
                )
    else:
        # 单文件模式
        evaluate_once(
            review_file=args.review_file,
            explain_file=args.explain_file,
            output_file=args.output_file,
            max_samples=args.max_samples,
            use_llm_score=args.use_llm_score,
            enable_bartscore=args.enable_bartscore,
            enable_bertscore=args.enable_bertscore,
            enable_bleurt=args.enable_bleurt,
            bart_repo_path=bart_repo_path,
            bart_checkpoint=args.bart_checkpoint,
            device=args.device,
            bert_lang=args.bert_lang,
            bleurt_checkpoint=bleurt_checkpoint,
            bleurt_force_cpu=args.bleurt_force_cpu,
        )
