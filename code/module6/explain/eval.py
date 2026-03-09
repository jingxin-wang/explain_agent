import argparse
import glob
import json
import os
import re
import sys
import warnings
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

from call_llm_local import (
    call_llm_no_image,
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)

DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "outputs/", "output/", "evaluate-result/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
    return p


def _apply_dataset_paths(args):
    for key in ["review_file", "reference_file", "explain_file", "explain_pattern", "save_dir"]:
        if hasattr(args, key):
            v = getattr(args, key)
            if v:
                setattr(args, key, _with_dataset_subdir(v, args.dataset))


# ===================== Prompts =====================

EVAL_PROMPT_WITH_REF = """
You are an expert evaluator for recommendation explanations.

The explanation should be judged from both the user-interest perspective and the item-feature perspective whenever such evidence is available.
You must explicitly check whether the explanation uses the user-interest evidence and the item-feature evidence in a sensible way.
If one side is ignored without a clear reason, or if the explanation forces an unnatural connection between the two sides, you should lower the score.

A recommended item is:
[ITEM]
{item_title}
[/ITEM]

The user's historical interaction records are:
[HISTORY]
{history}
[/HISTORY]

User preference evidence:
[USER_INTEREST]
{user_interest}
[/USER_INTEREST]

Recommended item feature evidence:
[ITEM_FEATURE]
{item_feature}
[/ITEM_FEATURE]

A user wrote the following review about an item:
[REVIEW]
{review}
[/REVIEW]

The system generated the following explanation for why this item was recommended:
[EXPLANATION]
{explanation}
[/EXPLANATION]

Please evaluate the explanation compared with the review along four dimensions:

1. Relevance: how relevant the explanation is to the review, and how well it connects the recommendation to both the provided user-interest evidence and the item-feature evidence.
2. Coherence: how clear and logically organized the explanation is.
3. Faithfulness: how well the explanation is supported by the review and by the provided user-interest and item-feature evidence, without hallucination or forced links.
4. Overall: your overall judgment of the explanation quality, considering whether it makes good use of both the user-interest evidence and the item-feature evidence.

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

The explanation should be judged from both the user-interest perspective and the item-feature perspective whenever such evidence is available.
You must explicitly check whether the explanation uses the user-interest evidence and the item-feature evidence in a sensible way.
If one side is ignored without a clear reason, or if the explanation forces an unnatural connection between the two sides, you should lower the score.

The recommended item is:
[ITEM]
{item_title}
[/ITEM]

The user's historical interaction records are:
[HISTORY]
{history}
[/HISTORY]

User preference evidence:
[USER_INTEREST]
{user_interest}
[/USER_INTEREST]

Recommended item feature evidence:
[ITEM_FEATURE]
{item_feature}
[/ITEM_FEATURE]

The system generated the following explanation for why an item was recommended:
[EXPLANATION]
{explanation}
[/EXPLANATION]

There is NO reference review available. Please judge the explanation only by its intrinsic quality:

1. Plausibility: how reasonable and believable the explanation is as a recommendation rationale given the user-interest evidence and the item-feature evidence together.
2. Coherence: how clear and logically organized the explanation is.
3. Helpfulness: how much the explanation could help a user understand the recommendation by showing how the user's interests and the item's traits match each other.
4. Overall: your overall judgment of the explanation quality, considering whether it makes good use of both the user-interest evidence and the item-feature evidence.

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
    return re.findall(r"[A-Za-z0-9']+", str(text).lower())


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
    ref = " ".join(_tokenize(ref))
    hyp = " ".join(_tokenize(hyp))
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

def _build_llm_score_prompt(
    explanation: str,
    review: Optional[str] = None,
    with_ref: bool = True,
    item_title: str = "",
    history: str = "",
    user_interest: str = "",
    item_feature: str = "",
) -> str:
    if with_ref and review is not None and str(review).strip():
        return EVAL_PROMPT_WITH_REF.format(
            item_title=str(item_title).strip() or "N/A",
            history=str(history).strip() or "N/A",
            user_interest=str(user_interest).strip() or "N/A",
            item_feature=str(item_feature).strip() or "N/A",
            review=str(review).strip(),
            explanation=str(explanation).strip(),
        )
    return EVAL_PROMPT_NO_REF.format(
        item_title=str(item_title).strip() or "N/A",
        history=str(history).strip() or "N/A",
        user_interest=str(user_interest).strip() or "N/A",
        item_feature=str(item_feature).strip() or "N/A",
        explanation=str(explanation).strip()
    )


def _parse_llm_score_response(text: str) -> Dict[str, float]:
    text = str(text).strip()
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

def call_llm_score(
    explanation: str,
    review: Optional[str] = None,
    with_ref: bool = True,
    item_title: str = "",
    history: str = "",
    user_interest: str = "",
    item_feature: str = "",
    llm_port: int = 6009,
    llm_model_name: str = "review_summary_agent",
    infer_backend: str = "api",
) -> Dict[str, float]:
    prompt = _build_llm_score_prompt(
        explanation,
        review,
        with_ref,
        item_title=item_title,
        history=history,
        user_interest=user_interest,
        item_feature=item_feature,
    )
    resp = call_llm_no_image(prompt, llm_port, llm_model_name, infer_backend=infer_backend)
    return _parse_llm_score_response(resp)

def call_llm_score_batch(
    jobs: List[Tuple[int, str, Optional[str], bool, str, str, str, str]],
    *,
    llm_port: int,
    llm_model_name: str,
    infer_backend: str,
    batch_size: int,
) -> List[Tuple[int, bool, Dict[str, float]]]:
    results: List[Tuple[int, bool, Dict[str, float]]] = []
    pbar = tqdm(
        range(0, len(jobs), max(1, batch_size)),
        total=(len(jobs) + max(1, batch_size) - 1) // max(1, batch_size),
        desc="LLM score",
    )
    for start in pbar:
        batch_jobs = jobs[start:start + max(1, batch_size)]
        prompts = [
            _build_llm_score_prompt(
                expl,
                rev,
                with_ref,
                item_title=item_title,
                history=history,
                user_interest=user_interest,
                item_feature=item_feature,
            )
            for _, expl, rev, with_ref, item_title, history, user_interest, item_feature in batch_jobs
        ]
        responses = call_llm_no_image_batch(
            prompts,
            llm_port,
            llm_model_name,
            infer_backend=infer_backend,
        )
        stats = get_local_vllm_last_stats()
        if stats:
            pbar.set_postfix_str(
                f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                f"out={stats.get('output_tok_s', 0.0):.0f} "
                f"total={stats.get('total_tok_s', 0.0):.0f} "
                f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
            )
        for (idx, _, _, with_ref, _, _, _, _), resp in zip(batch_jobs, responses):
            results.append((idx, with_ref, _parse_llm_score_response(resp)))
    return results


def _llm_score_job(
    idx: int,
    explanation: str,
    review: Optional[str],
    with_ref: bool,
    item_title: str,
    history: str,
    user_interest: str,
    item_feature: str,
    llm_port: int,
    llm_model_name: str,
    infer_backend: str,
) -> Tuple[int, bool, Dict[str, float]]:
    scores = call_llm_score(
        explanation=explanation,
        review=review,
        with_ref=with_ref,
        item_title=item_title,
        history=history,
        user_interest=user_interest,
        item_feature=item_feature,
        llm_port=llm_port,
        llm_model_name=llm_model_name,
        infer_backend=infer_backend,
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
    show_progress: bool = True,
) -> List[float]:
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)

    out: List[float] = []
    try:
        total_batches = (len(candidates) + batch_size - 1) // batch_size
        iterator = range(0, len(candidates), batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc="BARTScore", unit="batch")
        for i in iterator:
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
    show_progress: bool = True,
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
        total_batches = (n + batch_size - 1) // batch_size
        iterator = range(0, n, batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc="BERTScore", unit="batch")
        for i in iterator:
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


def setup_bleurt_scorer(
    checkpoint: str,
    force_cpu: bool = False,
    backend: str = "tensorflow",
    device: str = "cuda:0",
):
    try:
        if backend == "pytorch":
            import torch
            from bleurt_pytorch import BleurtForSequenceClassification, BleurtTokenizer  # type: ignore

            model_name = checkpoint
            # TensorFlow BLEURT local checkpoint is not usable by bleurt-pytorch; fall back to a PyTorch port.
            if os.path.isdir(checkpoint) or checkpoint.endswith("BLEURT-20"):
                model_name = "lucadiliello/BLEURT-20-D12"

            resolved_device = "cpu" if force_cpu else device
            tokenizer = BleurtTokenizer.from_pretrained(model_name)
            model = BleurtForSequenceClassification.from_pretrained(model_name)
            model.eval()
            model.to(resolved_device)
            max_length = getattr(model.config, "max_position_embeddings", None) or 512
            return {
                "backend": "pytorch",
                "tokenizer": tokenizer,
                "model": model,
                "device": resolved_device,
                "max_length": int(max_length),
            }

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
        return {
            "backend": "tensorflow",
            "scorer": bleurt_score.BleurtScorer(checkpoint),
        }
    except Exception as e:
        print(f"[WARN] BLEURT init failed ({backend}): {e}. Skip BLEURT.")
        return None


def compute_bleurt_batch(
    scorer,
    candidates: List[str],
    references: List[str],
    batch_size: int = 64,
    show_progress: bool = True,
) -> List[float]:
    if scorer is None or len(candidates) == 0:
        return [np.nan] * len(candidates)
    try:
        out: List[float] = []
        total_batches = (len(candidates) + batch_size - 1) // batch_size
        iterator = range(0, len(candidates), batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc="BLEURT", unit="batch")
        for i in iterator:
            c = candidates[i:i + batch_size]
            r = references[i:i + batch_size]
            if isinstance(scorer, dict) and scorer.get("backend") == "pytorch":
                import torch
                from transformers.utils import logging as hf_logging

                tokenizer = scorer["tokenizer"]
                model = scorer["model"]
                resolved_device = scorer["device"]
                max_length = int(scorer.get("max_length", 512))
                with torch.no_grad():
                    prev_verbosity = hf_logging.get_verbosity()
                    with warnings.catch_warnings():
                        warnings.filterwarnings(
                            "ignore",
                            message=r"Be aware, overflowing tokens are not returned.*",
                        )
                        try:
                            hf_logging.set_verbosity_error()
                            inputs = tokenizer(
                                r,
                                c,
                                padding="longest",
                                truncation=True,
                                max_length=max_length,
                                return_tensors="pt",
                            )
                        finally:
                            hf_logging.set_verbosity(prev_verbosity)
                    inputs = {k: v.to(resolved_device) for k, v in inputs.items()}
                    scores = model(**inputs).logits.flatten().tolist()
            else:
                tf_scorer = scorer["scorer"] if isinstance(scorer, dict) else scorer
                scores = tf_scorer.score(references=r, candidates=c)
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
    "BERTScore-P", "BERTScore-R", "BERTScore-F1", "BartScore", "BLEURT",
    "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
    "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness", "Overall",
]

BASE_DETAIL_COLS = ["user_id", "item_id", "have_review", "explain", "reviewText"]
DETAIL_KEY_COLS = ["user_id", "item_id", "have_review"]


def _resolve_reference_column(df: pd.DataFrame, preferred: str = "auto") -> str:
    if preferred and preferred != "auto":
        if preferred not in df.columns:
            raise ValueError(f"reference column not found: {preferred}")
        return preferred
    for col in ["pseudo_gold", "reference", "reviewText", "review_text", "ref_text"]:
        if col in df.columns:
            return col
    raise ValueError("reference_file missing usable reference column; expected one of: pseudo_gold, reference, reviewText")
LEXICAL_DETAIL_COLS = BASE_DETAIL_COLS + ["bleu1", "bleu2", "bleu3", "bleu4", "rougeL"]
LLM_DETAIL_COLS = BASE_DETAIL_COLS + [
    "llm_relevance", "llm_coherence", "llm_faithfulness",
    "llm_plausibility", "llm_helpfulness", "llm_overall",
]
SEMANTIC_DETAIL_COLS = BASE_DETAIL_COLS + [
    "bertscore_p", "bertscore_r", "bertscore_f1", "bartscore", "bleurt",
    "gptscore_ref_hypo", "gptscore_hypo_ref", "gptscore_avg_f", "gptscore_harm_f",
]

SUMMARY_GROUP_COLS = {
    "lexical": ["name", "count_total", "count_with_review", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4", "ROUGE-L"],
    "llm": [
        "name", "count_total", "count_with_review",
        "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness", "Overall",
    ],
    "semantic": [
        "name", "count_total", "count_with_review",
        "BERTScore-P", "BERTScore-R", "BERTScore-F1", "BartScore", "BLEURT",
        "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
    ],
}
GROUP_METRIC_VALUE_COLS = {
    "lexical": ["bleu1", "bleu2", "bleu3", "bleu4", "rougeL"],
    "llm": ["llm_relevance", "llm_coherence", "llm_faithfulness", "llm_plausibility", "llm_helpfulness", "llm_overall"],
    "semantic": [
        "bertscore_p", "bertscore_r", "bertscore_f1", "bartscore", "bleurt",
        "gptscore_ref_hypo", "gptscore_hypo_ref", "gptscore_avg_f", "gptscore_harm_f",
    ],
}
GROUP_METRIC_RENAME = {
    "lexical": {
        "bleu1": "BLEU-1",
        "bleu2": "BLEU-2",
        "bleu3": "BLEU-3",
        "bleu4": "BLEU-4",
        "rougeL": "ROUGE-L",
    },
    "llm": {
        "llm_relevance": "Relevance",
        "llm_coherence": "Coherence",
        "llm_faithfulness": "Faithfulness",
        "llm_plausibility": "Plausibility",
        "llm_helpfulness": "Helpfulness",
        "llm_overall": "Overall",
    },
    "semantic": {
        "bertscore_p": "BERTScore-P",
        "bertscore_r": "BERTScore-R",
        "bertscore_f1": "BERTScore-F1",
        "bartscore": "BartScore",
        "bleurt": "BLEURT",
        "gptscore_ref_hypo": "GPTScore-RefHypo",
        "gptscore_hypo_ref": "GPTScore-HypoRef",
        "gptscore_avg_f": "GPTScore-AvgF",
        "gptscore_harm_f": "GPTScore-HarmF",
    },
}


def _subset_existing_cols(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    keep = [c for c in cols if c in df.columns]
    return df[keep].copy()


def _active_metric_groups(use_llm_score: bool, enable_bartscore: bool, enable_bertscore: bool, enable_bleurt: bool) -> List[str]:
    semantic_on = enable_bartscore or enable_bertscore or enable_bleurt
    if use_llm_score and semantic_on:
        return ["lexical", "llm", "semantic"]
    if use_llm_score:
        return ["llm"]
    if semantic_on:
        return ["semantic"]
    return ["lexical"]


def _apply_metric_group_args(args) -> None:
    group = str(getattr(args, "metric_group", "auto") or "auto").strip().lower()
    if group == "auto":
        return
    if group == "lexical":
        args.use_llm_score = False
        args.enable_bartscore = False
        args.enable_bertscore = False
        args.enable_bleurt = False
        return
    if group == "llm":
        args.use_llm_score = True
        args.enable_bartscore = False
        args.enable_bertscore = False
        args.enable_bleurt = False
        return
    if group == "semantic":
        args.use_llm_score = False
        args.enable_bartscore = True
        args.enable_bertscore = True
        args.enable_bleurt = True
        return
    if group == "semantic_core":
        args.use_llm_score = False
        args.enable_bartscore = True
        args.enable_bertscore = True
        args.enable_bleurt = False
        return
    if group == "bleurt":
        args.use_llm_score = False
        args.enable_bartscore = False
        args.enable_bertscore = False
        args.enable_bleurt = True
        return
    if group == "all":
        args.use_llm_score = True
        args.enable_bartscore = True
        args.enable_bertscore = True
        args.enable_bleurt = True
        return
    raise ValueError(f"Unsupported metric_group: {args.metric_group}")


def _merge_detail_frames(existing: pd.DataFrame, new: pd.DataFrame, key_cols: List[str]) -> pd.DataFrame:
    if key_cols:
        existing = existing.drop_duplicates(subset=key_cols, keep="last")
        new = new.drop_duplicates(subset=key_cols, keep="last")
    if existing.empty:
        return new.copy()
    if new.empty:
        return existing.copy()

    merged = existing.merge(new, on=key_cols, how="outer", suffixes=("_old", ""))
    result = merged[key_cols].copy()
    non_key_cols = []
    for col in list(existing.columns) + list(new.columns):
        if col not in key_cols and col not in non_key_cols:
            non_key_cols.append(col)

    for col in non_key_cols:
        if col in merged.columns and f"{col}_old" in merged.columns:
            result[col] = merged[col].combine_first(merged[f"{col}_old"])
        elif col in merged.columns:
            result[col] = merged[col]
        elif f"{col}_old" in merged.columns:
            result[col] = merged[f"{col}_old"]
    return result


def _write_or_merge_detail_csv(out_path: str, part: pd.DataFrame) -> None:
    key_cols = [c for c in DETAIL_KEY_COLS if c in part.columns]
    if os.path.exists(out_path):
        existing = pd.read_csv(out_path)
        if key_cols:
            part = _merge_detail_frames(existing, part, key_cols)
    elif key_cols:
        part = part.drop_duplicates(subset=key_cols, keep="last")
    round_float_cols_inplace(part, 4)
    part.to_csv(out_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"[INFO] Saved CSV: {out_path}")


def _save_split_detail_csvs(df: pd.DataFrame, base_path: str, groups: List[str]) -> None:
    split_defs = {
        "lexical": LEXICAL_DETAIL_COLS,
        "llm": LLM_DETAIL_COLS,
        "semantic": SEMANTIC_DETAIL_COLS,
    }
    for prefix in groups:
        cols = split_defs[prefix]
        out_path = os.path.join(os.path.dirname(base_path), f"{prefix}_{os.path.basename(base_path)}")
        part = _subset_existing_cols(df, cols)
        _write_or_merge_detail_csv(out_path, part)


def _group_detail_paths(save_dir: str, base_name: str, group: str) -> Dict[str, str]:
    return {
        "total": os.path.join(save_dir, f"{group}_detail_{base_name}.csv"),
        "with_ref": os.path.join(save_dir, f"{group}_detail_with_ref_{base_name}.csv"),
        "no_ref": os.path.join(save_dir, f"{group}_detail_no_ref_{base_name}.csv"),
    }


def _summarize_group_detail_file(path: str, group: str) -> Dict[str, float]:
    if not os.path.exists(path):
        return {}
    df = pd.read_csv(path)
    summary: Dict[str, float] = {
        "count_total": float(len(df)),
        "count_with_review": float(df["reviewText"].notna().sum()) if "reviewText" in df.columns else 0.0,
    }
    for src, dst in GROUP_METRIC_RENAME[group].items():
        if src in df.columns:
            summary[dst] = _nanmean(df[src])
        else:
            summary[dst] = np.nan
    return summary


def _save_group_summary(summary_df: pd.DataFrame, save_path: str, group: str) -> None:
    cols = SUMMARY_GROUP_COLS[group]
    part = _subset_existing_cols(summary_df, cols)
    round_float_cols_inplace(part, 4)
    part.to_csv(save_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"[INFO] Saved {group} summary CSV: {save_path}")


def _group_has_meaningful_no_ref(group: str) -> bool:
    return group == "llm"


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
    bleurt_backend: str = "tensorflow",
    batch_size_bart: int = 32,
    batch_size_bert: int = 32,
    batch_size_bleurt: int = 64,
    llm_port: int = 6009,
    llm_model_name: str = "review_summary_agent",
    llm_infer_backend: str = "api",
    llm_batch_size: int = 32,
    num_workers: int = 1,
    active_groups: Optional[List[str]] = None,
    save_combined: bool = True,
    reference_col: str = "auto",
) -> Tuple[pd.DataFrame, Dict[str, float], Dict[str, float], Dict[str, float]]:
    print(f"\n========== Evaluating: {explain_file} ==========")

    explains = pd.read_csv(explain_file)
    reviews = pd.read_csv(review_file)

    if "user_id" not in explains.columns or "item_id" not in explains.columns or "explain" not in explains.columns:
        raise ValueError(f"explain_file missing required columns: user_id,item_id,explain => {explain_file}")
    if "user_id" not in reviews.columns or "item_id" not in reviews.columns:
        raise ValueError(f"reference_file missing required columns: user_id,item_id => {review_file}")
    ref_col = _resolve_reference_column(reviews, reference_col)

    df = explains.merge(
        reviews[["user_id", "item_id", ref_col]].rename(columns={ref_col: "reviewText"}),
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

    df["gptscore_ref_hypo"] = np.nan
    df["gptscore_hypo_ref"] = np.nan
    df["gptscore_avg_f"] = np.nan
    df["gptscore_harm_f"] = np.nan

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

    llm_jobs: List[Tuple[int, str, Optional[str], bool, str, str, str, str]] = []

    for idx, row in tqdm(df.iterrows(), total=len(df)):
        expl = str(row["explain"])
        review = row["reviewText"]
        has_review = pd.notna(review) and str(review).strip() != ""
        item_title = str(row["item_title"]) if "item_title" in df.columns and pd.notna(row["item_title"]) else ""
        history = str(row["history"]) if "history" in df.columns and pd.notna(row["history"]) else ""
        user_interest = str(row["user_interest"]) if "user_interest" in df.columns and pd.notna(row["user_interest"]) else ""
        item_feature = str(row["item_feature"]) if "item_feature" in df.columns and pd.notna(row["item_feature"]) else ""

        if has_review:
            count_with_review += 1
            bleu_scores = compute_bleu_scores(str(review), expl)
            df.at[idx, "bleu1"] = bleu_scores.get("bleu1", np.nan)
            df.at[idx, "bleu2"] = bleu_scores.get("bleu2", np.nan)
            df.at[idx, "bleu3"] = bleu_scores.get("bleu3", np.nan)
            df.at[idx, "bleu4"] = bleu_scores.get("bleu4", np.nan)
            df.at[idx, "rougeL"] = compute_rouge_l(str(review), expl)

            if use_llm_score:
                llm_jobs.append((idx, expl, str(review), True, item_title, history, user_interest, item_feature))
        else:
            if use_llm_score:
                llm_jobs.append((idx, expl, None, False, item_title, history, user_interest, item_feature))

    if use_llm_score and llm_jobs:
        workers = max(1, int(num_workers))
        if is_local_vllm_enabled(llm_infer_backend):
            workers = 1
        if is_local_vllm_enabled(llm_infer_backend):
            print(
                f"[INFO] LLM scoring jobs={len(llm_jobs)}, "
                f"backend=vllm, num_workers={workers}, batch_size={llm_batch_size}"
            )
        else:
            print(
                f"[INFO] LLM scoring jobs={len(llm_jobs)}, "
                f"backend=api, num_workers={workers}, model={llm_model_name}, port={llm_port}"
            )
        if is_local_vllm_enabled(llm_infer_backend):
            batch_results = call_llm_score_batch(
                llm_jobs,
                llm_port=llm_port,
                llm_model_name=llm_model_name,
                infer_backend=llm_infer_backend,
                batch_size=llm_batch_size,
            )
            for idx, with_ref, llm_scores in batch_results:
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
        else:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = [
                    executor.submit(
                        _llm_score_job,
                        idx,
                        expl,
                        rev,
                        with_ref,
                        item_title,
                        history,
                        user_interest,
                        item_feature,
                        llm_port,
                        llm_model_name,
                        llm_infer_backend,
                    )
                    for idx, expl, rev, with_ref, item_title, history, user_interest, item_feature in llm_jobs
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
            bleurt_scorer = setup_bleurt_scorer(
                ckpt,
                force_cpu=bleurt_force_cpu,
                backend=bleurt_backend,
                device=device,
            )
            print("[INFO] Compute BLEURT ...")
            scores = compute_bleurt_batch(bleurt_scorer, cands, refs, batch_size=batch_size_bleurt)
            for i, s in zip(idx_with_ref, scores):
                df.at[i, "bleurt"] = s

    os.makedirs(save_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(explain_file))[0]
    detail_path = os.path.join(save_dir, f"detail_{base}.csv")
    detail_with_ref_path = os.path.join(save_dir, f"detail_with_ref_{base}.csv")
    detail_no_ref_path = os.path.join(save_dir, f"detail_no_ref_{base}.csv")

    groups = active_groups or ["lexical", "llm", "semantic"]
    if save_combined:
        round_float_cols_inplace(df, 4)
        df.to_csv(detail_path, index=False, encoding="utf-8", float_format="%.4f")
        print(f"[INFO] Saved detail CSV: {detail_path}")
    _save_split_detail_csvs(df, detail_path, groups)

    df_with_ref = df.loc[has_ref_mask].copy()
    df_no_ref = df.loc[~has_ref_mask].copy()
    round_float_cols_inplace(df_with_ref, 4)
    round_float_cols_inplace(df_no_ref, 4)
    if save_combined:
        df_with_ref.to_csv(detail_with_ref_path, index=False, encoding="utf-8", float_format="%.4f")
        df_no_ref.to_csv(detail_no_ref_path, index=False, encoding="utf-8", float_format="%.4f")
        print(f"[INFO] Saved detail CSV (with ref): {detail_with_ref_path}")
        print(f"[INFO] Saved detail CSV (no ref): {detail_no_ref_path}")
    _save_split_detail_csvs(df_with_ref, detail_with_ref_path, groups)
    no_ref_groups = [g for g in groups if _group_has_meaningful_no_ref(g)]
    if no_ref_groups:
        _save_split_detail_csvs(df_no_ref, detail_no_ref_path, no_ref_groups)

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

    summary["GPTScore-RefHypo"] = _nanmean(df.loc[has_ref_mask, "gptscore_ref_hypo"]) if has_ref_mask.any() else np.nan
    summary["GPTScore-HypoRef"] = _nanmean(df.loc[has_ref_mask, "gptscore_hypo_ref"]) if has_ref_mask.any() else np.nan
    summary["GPTScore-AvgF"] = _nanmean(df.loc[has_ref_mask, "gptscore_avg_f"]) if has_ref_mask.any() else np.nan
    summary["GPTScore-HarmF"] = _nanmean(df.loc[has_ref_mask, "gptscore_harm_f"]) if has_ref_mask.any() else np.nan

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
    with_ref_summary["GPTScore-RefHypo"] = _nanmean(df.loc[has_ref_mask, "gptscore_ref_hypo"])
    with_ref_summary["GPTScore-HypoRef"] = _nanmean(df.loc[has_ref_mask, "gptscore_hypo_ref"])
    with_ref_summary["GPTScore-AvgF"] = _nanmean(df.loc[has_ref_mask, "gptscore_avg_f"])
    with_ref_summary["GPTScore-HarmF"] = _nanmean(df.loc[has_ref_mask, "gptscore_harm_f"])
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
    no_ref_summary["GPTScore-RefHypo"] = np.nan
    no_ref_summary["GPTScore-HypoRef"] = np.nan
    no_ref_summary["GPTScore-AvgF"] = np.nan
    no_ref_summary["GPTScore-HarmF"] = np.nan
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
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--review_file", type=str, default="data/review.csv")
    parser.add_argument("--reference_file", type=str, default="", help="Optional reference file path; if set, overrides --review_file.")
    parser.add_argument("--reference_col", type=str, default="auto", help="Reference text column in reference file. Default auto-detect.")
    parser.add_argument("--explain_file", type=str, default=None)
    parser.add_argument("--explain_pattern", type=str, default=None)

    # 统一输出目录：detail + summary 都放这里
    parser.add_argument("--save_dir", type=str, default="evaluate-result",
                        help="Directory to save BOTH detail_*.csv and summary_metrics.csv")

    parser.add_argument("--max_samples", type=int, default=0)

    parser.add_argument("--use_llm_score", action="store_true", default=False)
    parser.add_argument("--use_llm", action="store_true", default=False, help="alias of --use_llm_score")
    parser.add_argument(
        "--metric_group",
        type=str,
        default="auto",
        choices=["auto", "lexical", "llm", "semantic", "semantic_core", "bleurt", "all"],
        help="Convenience switch for metric sets. Overrides individual metric flags when not 'auto'.",
    )

    parser.add_argument("--enable_bartscore", action="store_true", default=False)
    parser.add_argument("--enable_bertscore", action="store_true", default=False)
    parser.add_argument("--enable_bleurt", action="store_true", default=False)

    parser.add_argument("--bart_repo_path", type=str, default="")
    parser.add_argument("--bart_checkpoint", type=str, default="facebook/bart-large-cnn")
    parser.add_argument("--device", type=str, default="cuda:0")
    parser.add_argument("--bert_lang", type=str, default="en")

    parser.add_argument("--bleurt_checkpoint", type=str, default="")
    parser.add_argument("--bleurt_force_cpu", action="store_true", default=False)
    parser.add_argument("--bleurt_backend", type=str, default="tensorflow", choices=["tensorflow", "pytorch"])

    parser.add_argument("--batch_size_bart", type=int, default=32)
    parser.add_argument("--batch_size_bert", type=int, default=32)
    parser.add_argument("--batch_size_bleurt", type=int, default=64)
    parser.add_argument("--llm_port", type=int, default=6009)
    parser.add_argument("--llm_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--llm_infer_backend", type=str, default="api", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=256)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=256)
    parser.add_argument("--llm_batch_size", type=int, default=32)
    parser.add_argument("--num_workers", type=int, default=1)

    args = parser.parse_args()
    _apply_dataset_paths(args)
    if args.use_llm:
        args.use_llm_score = True
    _apply_metric_group_args(args)

    if args.bleurt_force_cpu:
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

    bart_repo_path = args.bart_repo_path.strip() or None
    bleurt_checkpoint = args.bleurt_checkpoint.strip() or None

    save_dir = args.save_dir
    os.makedirs(save_dir, exist_ok=True)
    active_groups = _active_metric_groups(
        use_llm_score=args.use_llm_score,
        enable_bartscore=args.enable_bartscore,
        enable_bertscore=args.enable_bertscore,
        enable_bleurt=args.enable_bleurt,
    )
    save_combined = len(active_groups) > 1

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

    configure_local_vllm(
        enabled=args.use_llm_score and is_local_vllm_enabled(args.llm_infer_backend),
        model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        max_new_tokens=args.vllm_max_new_tokens,
    )
    try:
        if args.use_llm_score and is_local_vllm_enabled(args.llm_infer_backend):
            warmup_local_vllm()

        summaries_total: List[Dict[str, float]] = []
        summaries_with_ref: List[Dict[str, float]] = []
        summaries_no_ref: List[Dict[str, float]] = []

        for f in files:
            _, s_total, s_with_ref, s_no_ref = evaluate_one_file(
                review_file=(args.reference_file or args.review_file),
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
                bleurt_backend=args.bleurt_backend,
                batch_size_bart=args.batch_size_bart,
                batch_size_bert=args.batch_size_bert,
                batch_size_bleurt=args.batch_size_bleurt,
                llm_port=args.llm_port,
                llm_model_name=args.llm_model_name,
                llm_infer_backend=args.llm_infer_backend,
                llm_batch_size=args.llm_batch_size,
                num_workers=args.num_workers,
                active_groups=active_groups,
                save_combined=save_combined,
                reference_col=args.reference_col,
            )

            name = os.path.splitext(os.path.basename(f))[0]
            if (not save_combined) and len(active_groups) == 1:
                group = active_groups[0]
                paths = _group_detail_paths(save_dir, name, group)
                s_total = _summarize_group_detail_file(paths["total"], group)
                s_with_ref = _summarize_group_detail_file(paths["with_ref"], group)
                s_no_ref = _summarize_group_detail_file(paths["no_ref"], group) if _group_has_meaningful_no_ref(group) else {}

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
    finally:
        close_local_vllm()

    summary_total_df = _build_summary_df(summaries_total)
    summary_with_ref_df = _build_summary_df(summaries_with_ref)
    summary_no_ref_df = _build_summary_df(summaries_no_ref)

    summary_path = os.path.join(save_dir, summary_file)
    summary_with_ref_path = os.path.join(save_dir, "summary_metrics_with_ref.csv")
    summary_no_ref_path = os.path.join(save_dir, "summary_metrics_no_ref.csv")

    ensure_parent_dir(summary_path)
    if save_combined:
        summary_total_df.to_csv(summary_path, index=False, encoding="utf-8", float_format="%.4f")
        summary_with_ref_df.to_csv(summary_with_ref_path, index=False, encoding="utf-8", float_format="%.4f")
        summary_no_ref_df.to_csv(summary_no_ref_path, index=False, encoding="utf-8", float_format="%.4f")
        print(f"\n[INFO] Saved summary CSV: {summary_path}")
        print(f"[INFO] Saved summary CSV (with ref): {summary_with_ref_path}")
        print(f"[INFO] Saved summary CSV (no ref): {summary_no_ref_path}")
    for group in active_groups:
        _save_group_summary(summary_total_df, os.path.join(save_dir, f"summary_metrics_{group}.csv"), group)
        _save_group_summary(summary_with_ref_df, os.path.join(save_dir, f"summary_metrics_with_ref_{group}.csv"), group)
        if _group_has_meaningful_no_ref(group):
            _save_group_summary(summary_no_ref_df, os.path.join(save_dir, f"summary_metrics_no_ref_{group}.csv"), group)
    # Plot generation is disabled by default; keep evaluation outputs CSV-only.


if __name__ == "__main__":
    main()
