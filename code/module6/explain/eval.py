import argparse
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tqdm import tqdm
import matplotlib.pyplot as plt

from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
try:
    from rouge_score import rouge_scorer
except Exception:
    rouge_scorer = None

from call_llm_local import call_llm_no_image


# ===================== Prompts =====================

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


# ===================== Traditional metrics =====================

_smooth = SmoothingFunction().method1
_rouge_scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True) if rouge_scorer is not None else None


def _tokenize(text: str) -> List[str]:
    return str(text).strip().split()


def compute_bleu_scores(ref: str, hyp: str) -> Dict[str, float]:
    ref_tokens = [_tokenize(ref)]
    hyp_tokens = _tokenize(hyp)

    scores: Dict[str, float] = {}
    for n in range(1, 5):
        weights = tuple([1.0 / n] * n)
        scores[f"bleu{n}"] = sentence_bleu(
            ref_tokens,
            hyp_tokens,
            weights=weights,
            smoothing_function=_smooth,
        )
    return scores


def compute_rouge_l(ref: str, hyp: str) -> float:
    if _rouge_scorer is not None:
        scores = _rouge_scorer.score(ref, hyp)
        return float(scores["rougeL"].fmeasure)

    # Fallback: token-level ROUGE-L F1 via LCS
    r = _tokenize(ref)
    h = _tokenize(hyp)
    if not r or not h:
        return 0.0

    m, n = len(r), len(h)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        ri = r[i - 1]
        for j in range(1, n + 1):
            if ri == h[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = dp[i - 1][j] if dp[i - 1][j] >= dp[i][j - 1] else dp[i][j - 1]
    lcs = dp[m][n]
    p = lcs / n
    q = lcs / m
    return 0.0 if (p + q) == 0 else (2 * p * q) / (p + q)


# ===================== LLM scoring =====================

def call_llm_score(
    explanation: str,
    review: Optional[str] = None,
    with_ref: bool = True,
    llm_port: int = 6009,
    llm_model_name: str = "review_summary_agent",
) -> Dict[str, float]:
    if with_ref and review is not None and str(review).strip():
        prompt = EVAL_PROMPT_WITH_REF.format(
            review=str(review).strip(),
            explanation=str(explanation).strip(),
        )
    else:
        prompt = EVAL_PROMPT_NO_REF.format(
            explanation=str(explanation).strip()
        )

    resp = call_llm_no_image(prompt, llm_port, llm_model_name)
    text = str(resp).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            data = json.loads(text[start:end])
        except Exception:
            return {}

    result: Dict[str, float] = {}
    for k, v in data.items():
        try:
            result[k] = float(v)
        except Exception:
            continue
    return result


def _llm_score_job(
    idx: int,
    explanation: str,
    review: Optional[str],
    with_ref: bool,
    llm_port: int,
    llm_model_name: str,
) -> Tuple[int, bool, Dict[str, float]]:
    scores = call_llm_score(
        explanation=explanation,
        review=review,
        with_ref=with_ref,
        llm_port=llm_port,
        llm_model_name=llm_model_name,
    )
    return idx, with_ref, scores


# ===================== BARTScore / BERTScore / BLEURT =====================

def setup_bart_scorer(bart_repo_path: Optional[str], device: str, checkpoint: str):
    if bart_repo_path:
        sys.path.append(bart_repo_path)
    try:
        from bart_score import BARTScorer  # type: ignore
        return BARTScorer(device=device, checkpoint=checkpoint)
    except Exception as e:
        print(f"[WARN] BARTScore init failed: {e}. Skip BARTScore.")
        return None


def compute_bartscore_batch(
    scorer,
    candidates: List[str],
    references: List[str],
    batch_size: int = 32,
) -> List[float]:
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)

    out: List[float] = []
    try:
        for i in range(0, len(candidates), batch_size):
            c = candidates[i:i + batch_size]
            r = references[i:i + batch_size]
            scores = scorer.score(c, r)  # candidate -> reference
            out.extend([float(s) for s in scores])
        return out
    except Exception as e:
        print(f"[WARN] BARTScore compute failed: {e}. Mark all as NaN.")
        return [np.nan] * len(candidates)


def compute_bertscore_batch(
    candidates: List[str],
    references: List[str],
    lang: str = "en",
    batch_size: int = 32,
) -> Tuple[List[float], List[float], List[float]]:
    n = len(candidates)
    if n == 0:
        return [], [], []
    try:
        from bert_score import score as bert_score  # type: ignore
    except Exception as e:
        print(f"[WARN] import bert_score failed: {e}. Skip BERTScore.")
        return [np.nan] * n, [np.nan] * n, [np.nan] * n

    P_all: List[float] = []
    R_all: List[float] = []
    F1_all: List[float] = []
    try:
        for i in range(0, n, batch_size):
            c = candidates[i:i + batch_size]
            r = references[i:i + batch_size]
            P, R, F1 = bert_score(c, r, lang=lang)
            P_all.extend([float(x) for x in P])
            R_all.extend([float(x) for x in R])
            F1_all.extend([float(x) for x in F1])
        return P_all, R_all, F1_all
    except Exception as e:
        print(f"[WARN] BERTScore compute failed: {e}. Mark all as NaN.")
        return [np.nan] * n, [np.nan] * n, [np.nan] * n


def setup_bleurt_scorer(checkpoint: str, force_cpu: bool = False):
    try:
        if force_cpu:
            os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
            if "tensorflow" in sys.modules:
                try:
                    import tensorflow as tf  # type: ignore
                    tf.config.set_visible_devices([], "GPU")
                    print("[INFO] TensorFlow visible GPUs (BLEURT):", tf.config.list_physical_devices("GPU"))
                except Exception as e:
                    print(f"[WARN] cannot hide TF GPUs at runtime: {e}")

        from bleurt import score as bleurt_score  # type: ignore
        return bleurt_score.BleurtScorer(checkpoint)
    except Exception as e:
        print(f"[WARN] BLEURT init failed: {e}. Skip BLEURT.")
        return None


def compute_bleurt_batch(
    scorer,
    candidates: List[str],
    references: List[str],
    batch_size: int = 64,
) -> List[float]:
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)
    try:
        out: List[float] = []
        for i in range(0, len(candidates), batch_size):
            c = candidates[i:i + batch_size]
            r = references[i:i + batch_size]
            scores = scorer.score(references=r, candidates=c)
            out.extend([float(s) for s in scores])
        return out
    except Exception as e:
        print(f"[WARN] BLEURT compute failed: {e}. Mark all as NaN.")
        return [np.nan] * len(candidates)


# ===================== Formatting helpers =====================

def round_float_cols_inplace(df: pd.DataFrame, decimals: int = 4) -> pd.DataFrame:
    float_cols = df.select_dtypes(include=["float"]).columns
    if len(float_cols) > 0:
        df[float_cols] = df[float_cols].round(decimals)
    return df


def ensure_parent_dir(file_path: str) -> None:
    parent = os.path.dirname(file_path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _nanmean(series: pd.Series) -> float:
    if series is None or series.dropna().empty:
        return np.nan
    return float(series.mean())


def save_summary_plots(summary_df: pd.DataFrame, save_dir: str) -> None:
    """Save simple metric plots from summary dataframe."""
    if summary_df.empty:
        return

    core = summary_df[~summary_df["name"].isin(["Average", "Std"])].copy()
    if core.empty:
        return

    metric_cols = [
        "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4", "ROUGE-L",
        "BERTScore-F1", "BartScore", "BLEURT", "Overall"
    ]
    metric_cols = [c for c in metric_cols if c in core.columns and core[c].notna().any()]
    if not metric_cols:
        return

    os.makedirs(save_dir, exist_ok=True)

    # Line chart: each run on x-axis, selected metrics on y-axis.
    plt.figure(figsize=(12, 6))
    x = np.arange(len(core))
    for col in metric_cols:
        plt.plot(x, core[col].astype(float).values, marker="o", label=col)
    plt.xticks(x, core["name"].tolist(), rotation=30, ha="right")
    plt.ylabel("Score")
    plt.title("Evaluation Metrics by Run")
    plt.grid(alpha=0.3)
    plt.legend(loc="best", fontsize=8)
    plt.tight_layout()
    line_path = os.path.join(save_dir, "summary_line.png")
    plt.savefig(line_path, dpi=200)
    plt.close()
    print(f"[INFO] Saved plot: {line_path}")

    # Heatmap-like matrix plot for quick comparison.
    mat = core[metric_cols].astype(float).values
    plt.figure(figsize=(max(8, len(metric_cols) * 1.0), max(4, len(core) * 0.6)))
    im = plt.imshow(mat, aspect="auto")
    plt.colorbar(im, fraction=0.03, pad=0.03)
    plt.xticks(np.arange(len(metric_cols)), metric_cols, rotation=30, ha="right")
    plt.yticks(np.arange(len(core)), core["name"].tolist())
    plt.title("Evaluation Metric Heatmap")
    plt.tight_layout()
    heatmap_path = os.path.join(save_dir, "summary_heatmap.png")
    plt.savefig(heatmap_path, dpi=200)
    plt.close()
    print(f"[INFO] Saved plot: {heatmap_path}")


# ===================== Core evaluation =====================

SUMMARY_COLS = [
    "name",
    "count_total",
    "count_with_review",
    "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4", "ROUGE-L",
    "BERTScore-P", "BERTScore-R", "BERTScore-F1", "BartScore", "BLEURT", "GPTScore",
    "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness", "Overall",
]


def evaluate_one_file(
    review_file: str,
    explain_file: str,
    save_dir: str,  # detail + summary 都放在这个目录下
    max_samples: int = 0,
    use_llm_score: bool = False,
    enable_bartscore: bool = False,
    enable_bertscore: bool = False,
    enable_bleurt: bool = False,
    bart_repo_path: Optional[str] = None,
    bart_checkpoint: str = "facebook/bart-large-cnn",
    device: str = "cuda:0",
    bert_lang: str = "en",
    bleurt_checkpoint: Optional[str] = None,
    bleurt_force_cpu: bool = False,
    batch_size_bart: int = 32,
    batch_size_bert: int = 32,
    batch_size_bleurt: int = 64,
    llm_port: int = 6009,
    llm_model_name: str = "review_summary_agent",
    num_workers: int = 1,
) -> Tuple[pd.DataFrame, Dict[str, float], Dict[str, float], Dict[str, float]]:
    print(f"\n========== Evaluating: {explain_file} ==========")

    explains = pd.read_csv(explain_file)
    reviews = pd.read_csv(review_file)

    if "user_id" not in explains.columns or "item_id" not in explains.columns or "explain" not in explains.columns:
        raise ValueError(f"explain_file missing required columns: user_id,item_id,explain => {explain_file}")
    if "user_id" not in reviews.columns or "item_id" not in reviews.columns or "reviewText" not in reviews.columns:
        raise ValueError(f"review_file missing required columns: user_id,item_id,reviewText => {review_file}")

    df = explains.merge(
        reviews[["user_id", "item_id", "reviewText"]],
        on=["user_id", "item_id"],
        how="left",
    )

    if max_samples > 0:
        df = df.head(max_samples)

    df["bleu1"] = np.nan
    df["bleu2"] = np.nan
    df["bleu3"] = np.nan
    df["bleu4"] = np.nan
    df["rougeL"] = np.nan

    df["bertscore_p"] = np.nan
    df["bertscore_r"] = np.nan
    df["bertscore_f1"] = np.nan
    df["bartscore"] = np.nan
    df["bleurt"] = np.nan

    df["gptscore"] = np.nan  # placeholder

    df["llm_relevance"] = np.nan
    df["llm_coherence"] = np.nan
    df["llm_faithfulness"] = np.nan
    df["llm_plausibility"] = np.nan
    df["llm_helpfulness"] = np.nan
    df["llm_overall"] = np.nan

    has_ref_mask = df["reviewText"].notna() & (df["reviewText"].astype(str).str.strip() != "")
    idx_with_ref = df.index[has_ref_mask].tolist()

    count_with_review = 0
    count_llm_with_ref = 0
    count_llm_no_ref = 0

    llm_jobs: List[Tuple[int, str, Optional[str], bool]] = []

    for idx, row in tqdm(df.iterrows(), total=len(df)):
        expl = str(row["explain"])
        review = row["reviewText"]
        has_review = pd.notna(review) and str(review).strip() != ""

        if has_review:
            count_with_review += 1
            bleu_scores = compute_bleu_scores(str(review), expl)
            df.at[idx, "bleu1"] = bleu_scores.get("bleu1", np.nan)
            df.at[idx, "bleu2"] = bleu_scores.get("bleu2", np.nan)
            df.at[idx, "bleu3"] = bleu_scores.get("bleu3", np.nan)
            df.at[idx, "bleu4"] = bleu_scores.get("bleu4", np.nan)
            df.at[idx, "rougeL"] = compute_rouge_l(str(review), expl)

            if use_llm_score:
                llm_jobs.append((idx, expl, str(review), True))
        else:
            if use_llm_score:
                llm_jobs.append((idx, expl, None, False))

    if use_llm_score and llm_jobs:
        workers = max(1, int(num_workers))
        print(
            f"[INFO] LLM scoring jobs={len(llm_jobs)}, "
            f"num_workers={workers}, model={llm_model_name}, port={llm_port}"
        )
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(
                    _llm_score_job, idx, expl, rev, with_ref, llm_port, llm_model_name
                )
                for idx, expl, rev, with_ref in llm_jobs
            ]
            for fut in tqdm(as_completed(futures), total=len(futures), desc="LLM score"):
                try:
                    idx, with_ref, llm_scores = fut.result()
                except Exception:
                    continue

                if with_ref:
                    count_llm_with_ref += 1
                    if "relevance" in llm_scores:
                        df.at[idx, "llm_relevance"] = llm_scores["relevance"]
                    if "coherence" in llm_scores:
                        df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                    if "faithfulness" in llm_scores:
                        df.at[idx, "llm_faithfulness"] = llm_scores["faithfulness"]
                    if "overall" in llm_scores:
                        df.at[idx, "llm_overall"] = llm_scores["overall"]
                else:
                    count_llm_no_ref += 1
                    if "plausibility" in llm_scores:
                        df.at[idx, "llm_plausibility"] = llm_scores["plausibility"]
                    if "coherence" in llm_scores:
                        df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                    if "helpfulness" in llm_scores:
                        df.at[idx, "llm_helpfulness"] = llm_scores["helpfulness"]
                    if "overall" in llm_scores:
                        df.at[idx, "llm_overall"] = llm_scores["overall"]

    if len(idx_with_ref) > 0:
        refs = df.loc[idx_with_ref, "reviewText"].astype(str).tolist()
        cands = df.loc[idx_with_ref, "explain"].astype(str).tolist()

        if enable_bartscore:
            print("[INFO] Init BARTScore...")
            bart_scorer = setup_bart_scorer(bart_repo_path, device=device, checkpoint=bart_checkpoint)
            print("[INFO] Compute BARTScore (candidate -> reference)...")
            scores = compute_bartscore_batch(bart_scorer, cands, refs, batch_size=batch_size_bart)
            for i, s in zip(idx_with_ref, scores):
                df.at[i, "bartscore"] = s

        if enable_bertscore:
            print(f"[INFO] Compute BERTScore (lang={bert_lang}) ...")
            P, R, F1 = compute_bertscore_batch(cands, refs, lang=bert_lang, batch_size=batch_size_bert)
            for i, p, r, f1 in zip(idx_with_ref, P, R, F1):
                df.at[i, "bertscore_p"] = p
                df.at[i, "bertscore_r"] = r
                df.at[i, "bertscore_f1"] = f1

        if enable_bleurt:
            here = os.path.dirname(os.path.abspath(__file__))
            ckpt = bleurt_checkpoint or os.path.join(here, "BLEURT-20")
            print(f"[INFO] Init BLEURT (checkpoint={ckpt}) ...")
            bleurt_scorer = setup_bleurt_scorer(ckpt, force_cpu=bleurt_force_cpu)
            print("[INFO] Compute BLEURT ...")
            scores = compute_bleurt_batch(bleurt_scorer, cands, refs, batch_size=batch_size_bleurt)
            for i, s in zip(idx_with_ref, scores):
                df.at[i, "bleurt"] = s

    os.makedirs(save_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(explain_file))[0]
    detail_path = os.path.join(save_dir, f"detail_{base}.csv")
    detail_with_ref_path = os.path.join(save_dir, f"detail_with_ref_{base}.csv")
    detail_no_ref_path = os.path.join(save_dir, f"detail_no_ref_{base}.csv")

    round_float_cols_inplace(df, 4)
    df.to_csv(detail_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"[INFO] Saved detail CSV: {detail_path}")

    df_with_ref = df.loc[has_ref_mask].copy()
    df_no_ref = df.loc[~has_ref_mask].copy()
    round_float_cols_inplace(df_with_ref, 4)
    round_float_cols_inplace(df_no_ref, 4)
    df_with_ref.to_csv(detail_with_ref_path, index=False, encoding="utf-8", float_format="%.4f")
    df_no_ref.to_csv(detail_no_ref_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"[INFO] Saved detail CSV (with ref): {detail_with_ref_path}")
    print(f"[INFO] Saved detail CSV (no ref): {detail_no_ref_path}")

    summary: Dict[str, float] = {}
    summary["count_total"] = float(len(df))
    summary["count_with_review"] = float(count_with_review)

    if has_ref_mask.any():
        summary["BLEU-1"] = float(df.loc[has_ref_mask, "bleu1"].mean())
        summary["BLEU-2"] = float(df.loc[has_ref_mask, "bleu2"].mean())
        summary["BLEU-3"] = float(df.loc[has_ref_mask, "bleu3"].mean())
        summary["BLEU-4"] = float(df.loc[has_ref_mask, "bleu4"].mean())
        summary["ROUGE-L"] = float(df.loc[has_ref_mask, "rougeL"].mean())
    else:
        summary["BLEU-1"] = np.nan
        summary["BLEU-2"] = np.nan
        summary["BLEU-3"] = np.nan
        summary["BLEU-4"] = np.nan
        summary["ROUGE-L"] = np.nan

    summary["BERTScore-P"] = _nanmean(df.loc[has_ref_mask, "bertscore_p"]) if has_ref_mask.any() else np.nan
    summary["BERTScore-R"] = _nanmean(df.loc[has_ref_mask, "bertscore_r"]) if has_ref_mask.any() else np.nan
    summary["BERTScore-F1"] = _nanmean(df.loc[has_ref_mask, "bertscore_f1"]) if has_ref_mask.any() else np.nan
    summary["BartScore"] = _nanmean(df.loc[has_ref_mask, "bartscore"]) if has_ref_mask.any() else np.nan
    summary["BLEURT"] = _nanmean(df.loc[has_ref_mask, "bleurt"]) if has_ref_mask.any() else np.nan

    summary["GPTScore"] = np.nan

    summary["Relevance"] = _nanmean(df["llm_relevance"])
    summary["Coherence"] = _nanmean(df["llm_coherence"])
    summary["Faithfulness"] = _nanmean(df["llm_faithfulness"])
    summary["Plausibility"] = _nanmean(df["llm_plausibility"])
    summary["Helpfulness"] = _nanmean(df["llm_helpfulness"])
    summary["Overall"] = _nanmean(df["llm_overall"])

    print("\n=== Counts ===")
    print(f"Total: {len(df)} | With review: {count_with_review}")
    if use_llm_score:
        print(f"LLM with_ref: {count_llm_with_ref} | LLM no_ref: {count_llm_no_ref}")

    # Split summaries
    with_ref_summary: Dict[str, float] = {}
    no_ref_summary: Dict[str, float] = {}

    # with_ref summary
    with_ref_summary["count_total"] = float(has_ref_mask.sum())
    with_ref_summary["count_with_review"] = float(has_ref_mask.sum())
    with_ref_summary["BLEU-1"] = _nanmean(df.loc[has_ref_mask, "bleu1"])
    with_ref_summary["BLEU-2"] = _nanmean(df.loc[has_ref_mask, "bleu2"])
    with_ref_summary["BLEU-3"] = _nanmean(df.loc[has_ref_mask, "bleu3"])
    with_ref_summary["BLEU-4"] = _nanmean(df.loc[has_ref_mask, "bleu4"])
    with_ref_summary["ROUGE-L"] = _nanmean(df.loc[has_ref_mask, "rougeL"])
    with_ref_summary["BERTScore-P"] = _nanmean(df.loc[has_ref_mask, "bertscore_p"])
    with_ref_summary["BERTScore-R"] = _nanmean(df.loc[has_ref_mask, "bertscore_r"])
    with_ref_summary["BERTScore-F1"] = _nanmean(df.loc[has_ref_mask, "bertscore_f1"])
    with_ref_summary["BartScore"] = _nanmean(df.loc[has_ref_mask, "bartscore"])
    with_ref_summary["BLEURT"] = _nanmean(df.loc[has_ref_mask, "bleurt"])
    with_ref_summary["GPTScore"] = np.nan
    with_ref_summary["Relevance"] = _nanmean(df.loc[has_ref_mask, "llm_relevance"])
    with_ref_summary["Coherence"] = _nanmean(df.loc[has_ref_mask, "llm_coherence"])
    with_ref_summary["Faithfulness"] = _nanmean(df.loc[has_ref_mask, "llm_faithfulness"])
    with_ref_summary["Plausibility"] = np.nan
    with_ref_summary["Helpfulness"] = np.nan
    with_ref_summary["Overall"] = _nanmean(df.loc[has_ref_mask, "llm_overall"])

    # no_ref summary
    no_ref_mask = ~has_ref_mask
    no_ref_summary["count_total"] = float(no_ref_mask.sum())
    no_ref_summary["count_with_review"] = 0.0
    no_ref_summary["BLEU-1"] = np.nan
    no_ref_summary["BLEU-2"] = np.nan
    no_ref_summary["BLEU-3"] = np.nan
    no_ref_summary["BLEU-4"] = np.nan
    no_ref_summary["ROUGE-L"] = np.nan
    no_ref_summary["BERTScore-P"] = np.nan
    no_ref_summary["BERTScore-R"] = np.nan
    no_ref_summary["BERTScore-F1"] = np.nan
    no_ref_summary["BartScore"] = np.nan
    no_ref_summary["BLEURT"] = np.nan
    no_ref_summary["GPTScore"] = np.nan
    no_ref_summary["Relevance"] = np.nan
    no_ref_summary["Coherence"] = _nanmean(df.loc[no_ref_mask, "llm_coherence"])
    no_ref_summary["Faithfulness"] = np.nan
    no_ref_summary["Plausibility"] = _nanmean(df.loc[no_ref_mask, "llm_plausibility"])
    no_ref_summary["Helpfulness"] = _nanmean(df.loc[no_ref_mask, "llm_helpfulness"])
    no_ref_summary["Overall"] = _nanmean(df.loc[no_ref_mask, "llm_overall"])

    return df, summary, with_ref_summary, no_ref_summary


def _build_summary_df(rows: List[Dict[str, float]]) -> pd.DataFrame:
    summary_df = pd.DataFrame(rows)

    for c in SUMMARY_COLS:
        if c not in summary_df.columns:
            summary_df[c] = np.nan
    summary_df = summary_df[SUMMARY_COLS]

    numeric_cols = [c for c in SUMMARY_COLS if c != "name"]
    avg_row = {"name": "Average"}
    std_row = {"name": "Std"}

    avg_vals = summary_df[numeric_cols].mean(numeric_only=True)
    std_vals = summary_df[numeric_cols].std(numeric_only=True)

    for c in numeric_cols:
        avg_row[c] = float(avg_vals.get(c, np.nan)) if c in avg_vals.index else np.nan
        std_row[c] = float(std_vals.get(c, np.nan)) if c in std_vals.index else np.nan

    summary_df = pd.concat([summary_df, pd.DataFrame([avg_row, std_row])], ignore_index=True)
    round_float_cols_inplace(summary_df, 4)
    return summary_df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--review_file", type=str, default="data/reviews.csv")
    parser.add_argument("--explain_file", type=str, default=None)
    parser.add_argument("--explain_pattern", type=str, default=None)

    # 统一输出目录：detail + summary 都放这里
    parser.add_argument("--save_dir", type=str, default="evaluate-result",
                        help="Directory to save BOTH detail_*.csv and summary_metrics.csv")

    parser.add_argument("--max_samples", type=int, default=0)

    parser.add_argument("--use_llm_score", action="store_true", default=False)
    parser.add_argument("--use_llm", action="store_true", default=False, help="alias of --use_llm_score")

    parser.add_argument("--enable_bartscore", action="store_true", default=False)
    parser.add_argument("--enable_bertscore", action="store_true", default=False)
    parser.add_argument("--enable_bleurt", action="store_true", default=False)

    parser.add_argument("--bart_repo_path", type=str, default="")
    parser.add_argument("--bart_checkpoint", type=str, default="facebook/bart-large-cnn")
    parser.add_argument("--device", type=str, default="cuda:0")
    parser.add_argument("--bert_lang", type=str, default="en")

    parser.add_argument("--bleurt_checkpoint", type=str, default="")
    parser.add_argument("--bleurt_force_cpu", action="store_true", default=False)

    parser.add_argument("--batch_size_bart", type=int, default=32)
    parser.add_argument("--batch_size_bert", type=int, default=32)
    parser.add_argument("--batch_size_bleurt", type=int, default=64)
    parser.add_argument("--llm_port", type=int, default=6009)
    parser.add_argument("--llm_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--num_workers", type=int, default=1)

    args = parser.parse_args()
    if args.use_llm:
        args.use_llm_score = True

    if args.bleurt_force_cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

    bart_repo_path = args.bart_repo_path.strip() or None
    bleurt_checkpoint = args.bleurt_checkpoint.strip() or None

    save_dir = args.save_dir
    os.makedirs(save_dir, exist_ok=True)

    # summary_file 固定为默认值（不再提供参数）
    summary_file = "summary_metrics.csv"

    files: List[str] = []
    if args.explain_pattern:
        files = sorted(glob.glob(args.explain_pattern))
        if not files:
            print(f"[ERROR] No files matched pattern: {args.explain_pattern}")
            return
    else:
        if not args.explain_file:
            raise ValueError("Must provide either --explain_file or --explain_pattern")
        files = [args.explain_file]

    summaries_total: List[Dict[str, float]] = []
    summaries_with_ref: List[Dict[str, float]] = []
    summaries_no_ref: List[Dict[str, float]] = []

    for f in files:
        _, s_total, s_with_ref, s_no_ref = evaluate_one_file(
            review_file=args.review_file,
            explain_file=f,
            save_dir=save_dir,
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
            batch_size_bart=args.batch_size_bart,
            batch_size_bert=args.batch_size_bert,
            batch_size_bleurt=args.batch_size_bleurt,
            llm_port=args.llm_port,
            llm_model_name=args.llm_model_name,
            num_workers=args.num_workers,
        )

        name = os.path.splitext(os.path.basename(f))[0]
        row: Dict[str, float] = {"name": name}
        for k in SUMMARY_COLS:
            if k == "name":
                continue
            row[k] = s_total.get(k, np.nan)
        summaries_total.append(row)

        row_with_ref: Dict[str, float] = {"name": name}
        for k in SUMMARY_COLS:
            if k == "name":
                continue
            row_with_ref[k] = s_with_ref.get(k, np.nan)
        summaries_with_ref.append(row_with_ref)

        row_no_ref: Dict[str, float] = {"name": name}
        for k in SUMMARY_COLS:
            if k == "name":
                continue
            row_no_ref[k] = s_no_ref.get(k, np.nan)
        summaries_no_ref.append(row_no_ref)

    summary_total_df = _build_summary_df(summaries_total)
    summary_with_ref_df = _build_summary_df(summaries_with_ref)
    summary_no_ref_df = _build_summary_df(summaries_no_ref)

    summary_path = os.path.join(save_dir, summary_file)
    summary_with_ref_path = os.path.join(save_dir, "summary_metrics_with_ref.csv")
    summary_no_ref_path = os.path.join(save_dir, "summary_metrics_no_ref.csv")

    ensure_parent_dir(summary_path)
    summary_total_df.to_csv(summary_path, index=False, encoding="utf-8", float_format="%.4f")
    summary_with_ref_df.to_csv(summary_with_ref_path, index=False, encoding="utf-8", float_format="%.4f")
    summary_no_ref_df.to_csv(summary_no_ref_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"\n[INFO] Saved summary CSV: {summary_path}")
    print(f"[INFO] Saved summary CSV (with ref): {summary_with_ref_path}")
    print(f"[INFO] Saved summary CSV (no ref): {summary_no_ref_path}")
    # Plot generation is disabled by default; keep evaluation outputs CSV-only.


if __name__ == "__main__":
    main()
