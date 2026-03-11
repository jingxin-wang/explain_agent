import argparse
import ast
import glob
import json
import os
import traceback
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
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))


def _to_abs_path(path: str) -> str:
    p = str(path or "").strip()
    if not p:
        return p
    if os.path.isabs(p):
        return os.path.normpath(p)
    return os.path.normpath(os.path.join(MODULE_DIR, p))


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return _to_abs_path(p)
    norm = p.replace("\\", "/")
    for root in ("data/", "outputs/", "output/", "evaluate-result/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return _to_abs_path(p)
            return _to_abs_path(candidate)
    return _to_abs_path(p)


def _apply_dataset_paths(args):
    for key in ["review_file", "reference_file", "explain_file", "explain_pattern", "save_dir"]:
        if hasattr(args, key):
            v = getattr(args, key)
            if v:
                setattr(args, key, _with_dataset_subdir(v, args.dataset))


def _pick_latest_csv(pattern: str) -> str:
    matches = [path for path in glob.glob(pattern) if os.path.isfile(path)]
    if not matches:
        return ""

    def sort_key(path: str):
        name = os.path.basename(path)
        nums = [int(x) for x in re.findall(r"(\d+)", name)]
        return (nums[-1] if nums else -1, name)

    matches.sort(key=sort_key)
    return matches[-1]


def _resolve_external_output_path(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.exists(p):
        return _to_abs_path(p)
    norm = p.replace("\\", "/")
    if f"/output/{dataset}/" in norm or norm.startswith(f"output/{dataset}/"):
        return _to_abs_path(p)
    if "/output/" in norm:
        return _to_abs_path(p.replace("/output/", f"/output/{dataset}/", 1))
    if norm.startswith("output/"):
        return _to_abs_path(f"output/{dataset}/" + norm[len("output/"):])
    return _to_abs_path(p)


def _auto_fill_user_interest_files(dataset: str, user_interest_files: Optional[List[str]]) -> List[str]:
    if user_interest_files:
        return [p for p in user_interest_files if p]
    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module2", "output", dataset)
    )
    candidates = [
        _pick_latest_csv(os.path.join(base_dir, "review_interest_*_points.csv")),
        _pick_latest_csv(os.path.join(base_dir, "review_interest_*.csv")),
    ]
    return [path for path in candidates if path]


def _auto_fill_item_feature_files(dataset: str, item_feature_files: Optional[List[str]]) -> List[str]:
    if item_feature_files:
        return [p for p in item_feature_files if p]
    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module3", "output", dataset)
    )
    candidates = [
        _pick_latest_csv(os.path.join(base_dir, "review_feature_*.csv")),
        _pick_latest_csv(os.path.join(base_dir, "image_feature_*.csv")),
        _pick_latest_csv(os.path.join(base_dir, "text_attribute_feature*.csv")),
    ]
    return [path for path in candidates if path]


def _clean_evidence_text(text: str) -> str:
    s = str(text or "").strip()
    if not s or s.lower() == "nan":
        return ""
    return re.sub(r"\s+", " ", s).strip()


def _clip_evidence_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if max_chars <= 0 or len(s) <= max_chars:
        return s
    if max_chars <= 4:
        return s[:max_chars].rstrip()
    return s[:max_chars - 4].rstrip() + " ..."


def _merge_balanced_feature_parts(parts: List[str], max_chars: int) -> str:
    valid_parts = [str(part or "").strip() for part in parts if str(part or "").strip()]
    if not valid_parts:
        return ""
    merged = "\n".join(valid_parts)
    if max_chars <= 0 or len(merged) <= max_chars:
        return merged
    sep_total = max(0, len(valid_parts) - 1)
    available = max(1, max_chars - sep_total)
    base = max(1, available // len(valid_parts))
    rem = available % len(valid_parts)
    clipped_parts = []
    for idx, part in enumerate(valid_parts):
        budget = base + (1 if idx < rem else 0)
        clipped_parts.append(_clip_evidence_text(part, budget))
    return "\n".join(clipped_parts)


def _extract_interest_entries(text: str) -> List[str]:
    raw_text = str(text or "").replace("\\n", "\n").replace("\r", "\n").strip()
    if not raw_text or raw_text.lower() == "nan":
        return []
    entries: List[str] = []
    for raw_line in raw_text.split("\n"):
        line = str(raw_line).strip()
        if not line:
            continue
        line = re.sub(r"(?im)^\s*(user_interest|review_interest|history_interest)\s*:\s*", "", line).strip()
        line = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", line).strip()
        line = re.sub(r"\s+", " ", line).strip(" \"'")
        if line and line.lower() != "nan":
            entries.append(line)
    return entries


def _format_interest_entries(entries: List[str], max_chars: int = 0) -> str:
    seen = set()
    cleaned = []
    for entry in entries:
        norm = re.sub(r"\s+", " ", str(entry or "")).strip()
        key = norm.lower()
        if not norm or key in seen:
            continue
        seen.add(key)
        cleaned.append(norm)
    if not cleaned:
        return ""
    text = "\n".join(f"interest_{idx}: {entry}" for idx, entry in enumerate(cleaned, start=1))
    return _clip_evidence_text(text, max_chars)


def _load_user_interest_map(paths: List[str], max_chars: int = 1024) -> Dict[int, str]:
    grouped: Dict[int, List[str]] = {}
    fallback: Dict[int, str] = {}
    for path in paths:
        if not path or not os.path.exists(path):
            continue
        df = pd.read_csv(path)
        if "user_id" not in df.columns:
            continue
        value_cols = [
            c for c in [
                "interest", "user_interest", "review_interest", "history_interest",
                "answer", "cot", "user_cot", "review", "explain",
            ] if c in df.columns
        ]
        if not value_cols:
            continue
        for _, row in df.iterrows():
            try:
                user_id = int(row["user_id"])
            except Exception:
                continue
            for col in value_cols:
                text = _clean_evidence_text(row.get(col, ""))
                if text:
                    entries = _extract_interest_entries(text)
                    if entries:
                        grouped.setdefault(user_id, []).extend(entries)
                    elif user_id not in fallback:
                        fallback[user_id] = _clip_evidence_text(text, max_chars)
                    break
    merged: Dict[int, str] = {}
    for user_id, entries in grouped.items():
        formatted = _format_interest_entries(entries, max_chars)
        if formatted:
            merged[user_id] = formatted
    for user_id, text in fallback.items():
        if user_id not in merged and text:
            merged[user_id] = text
    return merged


def _load_item_feature_map(paths: List[str], max_chars: int = 1024) -> Dict[int, str]:
    merged_parts: Dict[int, List[str]] = {}
    for path in paths:
        if not path or not os.path.exists(path):
            continue
        df = pd.read_csv(path)
        if "item_id" not in df.columns:
            continue
        value_cols = [c for c in ["feature", "text_feature", "item_feature", "summary", "explain"] if c in df.columns]
        if not value_cols:
            continue
        source = os.path.splitext(os.path.basename(path))[0]
        for _, row in df.iterrows():
            try:
                item_id = int(row["item_id"])
            except Exception:
                continue
            for col in value_cols:
                text = _clean_evidence_text(row.get(col, ""))
                if text:
                    merged_parts.setdefault(item_id, []).append(f"{source} feature: {text}")
                    break
    return {
        item_id: _merge_balanced_feature_parts(parts, max_chars)
        for item_id, parts in merged_parts.items()
        if parts
    }


# ===================== Prompts =====================

EVAL_PROMPT_UNIFIED = """
You are an expert evaluator for recommendation explanations.
Interpret references to the user in third person, and prefer wording that directly refers to "the user".

User-interest evidence and recommended-item feature evidence are the most important parts of this evaluation and should carry more weight than general writing quality.
You must explicitly check whether the explanation uses the user-interest evidence and the item-feature evidence in a sensible way.
If one side is ignored without a clear reason, or if the explanation forces an unnatural connection between the two sides, you should lower the score.
User-interest evidence and recommended-item feature evidence are both critical. A high score requires strong grounding in these evidence sources rather than generic recommendation language.
Recommended-item feature evidence should be used in a rich and broad way, not merely by repeating or paraphrasing the item title.
If the explanation's item-side support is limited to the item title, product name, or a shallow restatement of the title without making meaningful use of broader item-feature evidence, you should lower the score.

Hard scoring rules:
- Relevance, Faithfulness, Plausibility, Helpfulness, and Overall should be determined mainly by how well the explanation uses user-interest evidence and item-feature evidence.
- The explanation must meaningfully use at least one of these two evidence types: user-interest evidence or recommended-item feature evidence.
- If the explanation does not make meaningful use of either user-interest evidence or item-feature evidence, Relevance, Faithfulness, Plausibility, Helpfulness, and Overall must be very low.
- The explanation cannot receive a high Overall score if it only sounds fluent but does not connect to user-interest evidence or item-feature evidence.
- The highest scores should be reserved for explanations that accurately use both evidence types, or strongly and faithfully use one evidence type when the other side is clearly unavailable or weak.
- If the explanation claims to use item-side evidence but mostly stays at the level of the item title or product name, Relevance, Faithfulness, Helpfulness, and Overall should be lowered.
- If the provided evidence does not support a convincing recommendation, it is acceptable for the explanation to explicitly say that the item is not a strong match for the user. This should not be penalized merely for being cautious or negative.
- If the explanation turns weak, mismatched, or unsupported evidence into a positive recommendation by relying on generic praise such as high-quality, versatile, useful, or excellent choice, you should lower Relevance, Faithfulness, and Overall substantially.
- When the evidence is weak, narrow, mismatched, or conflicting, honest explanation of the mismatch is more faithful than a forced positive recommendation.

Please evaluate the explanation along six dimensions:

1. Relevance: how well the explanation connects the recommendation to the provided user-interest evidence and/or the item-feature evidence, with these evidence sources given top priority. A cautious explanation that correctly identifies a mismatch can still be highly relevant. If item-side evidence is used, it should go beyond the item title and make meaningful use of broader item traits.
2. Coherence: how clear and logically organized the explanation is.
3. Faithfulness: how well the explanation is supported by the provided user-interest and item-feature evidence, without hallucination or forced links. This should heavily depend on those two evidence sources, and honest acknowledgment of mismatch is preferable to unsupported positivity. Repeating only the item title is not faithful use of richer item-feature evidence.
4. Plausibility: how reasonable and believable the explanation is as a recommendation rationale, with primary emphasis on whether it is grounded in the user-interest evidence and/or the item-feature evidence.
5. Helpfulness: how much the explanation could help a user understand the recommendation, mainly through showing how the user's interests and the item's traits match each other. Explanations that use richer, broader item-feature evidence are more helpful than those that simply restate the title.
6. Overall: your overall judgment of the explanation quality, giving high weight to whether it makes good use of user-interest evidence and item-feature evidence. Do not reward unsupported positive recommendation language over faithful evidence use.

For each dimension, give a score from 0 to 10 (integer), where:
0 = very bad, 10 = excellent.

You MUST respond in exactly six lines and nothing else.
Do not output JSON.
Do not output markdown.
Do not output explanations.
Do not output headers.
Do not output bullet points.

Use this exact format:
relevance: <integer 0-10>
coherence: <integer 0-10>
faithfulness: <integer 0-10>
plausibility: <integer 0-10>
helpfulness: <integer 0-10>
overall: <integer 0-10>

Example:
relevance: 8
coherence: 7
faithfulness: 8
plausibility: 7
helpfulness: 8
overall: 8

If you output anything other than the 6 required lines, your answer is invalid.

Below is the evidence to evaluate:

Recommended item:
[ITEM]
{item_title}
[/ITEM]

System explanation:
[EXPLANATION]
{explanation}
[/EXPLANATION]

User history:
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
""".strip()


# ===================== Traditional metrics =====================

_smooth = SmoothingFunction().method1
_rouge_scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True) if rouge_scorer is not None else None
_FEATURE_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have", "in", "is", "it",
    "its", "of", "on", "or", "that", "the", "their", "this", "to", "with", "your", "you", "they",
    "them", "these", "those", "can", "will", "would", "should", "could", "may", "might", "than",
    "then", "very", "more", "most", "much", "many", "also", "into", "about", "over", "under",
    "through", "because", "while", "when", "where", "which", "who", "whom", "why", "how", "what",
    "all", "any", "both", "each", "few", "other", "some", "such", "only", "own", "same", "so",
    "too", "just", "not", "no", "nor", "but", "if", "up", "down", "out", "off", "again", "once",
    "recommend", "recommended", "recommendation", "user", "users", "item", "items", "product",
    "products", "feature", "features", "summary", "review", "reviews", "good", "great", "nice",
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9']+", str(text).lower())


def _extract_distinct_ngrams(samples: List[List[str]], n: int) -> float:
    total = 0
    unique = set()
    for tokens in samples:
        if len(tokens) < n:
            continue
        grams = list(zip(*[tokens[i:] for i in range(n)]))
        total += len(grams)
        unique.update(grams)
    if total == 0:
        return 0.0
    return len(unique) / total


def _normalize_feature_token(token: str) -> str:
    t = str(token or "").strip().lower()
    t = re.sub(r"(^'+|'+$)", "", t)
    if len(t) <= 2:
        return ""
    if t.isdigit():
        return ""
    if t in _FEATURE_STOPWORDS:
        return ""
    return t


def _extract_feature_set(text: str) -> set:
    return {
        tok
        for tok in (_normalize_feature_token(tok) for tok in _tokenize(text))
        if tok
    }


def _extract_feature_vocab(text_map: Dict[int, str]) -> set:
    vocab = set()
    for text in text_map.values():
        vocab.update(_extract_feature_set(text))
    return vocab


def _feature_matching_ratio(pred_sets: List[set], gt_sets: List[set]) -> float:
    hits = 0
    valid = 0
    for pred, gt in zip(pred_sets, gt_sets):
        if not gt:
            continue
        valid += 1
        if pred.intersection(gt):
            hits += 1
    if valid == 0:
        return np.nan
    return hits / valid


def _feature_precision_recall(pred_sets: List[set], gt_sets: List[set]) -> Tuple[float, float]:
    p_sum = 0.0
    r_sum = 0.0
    valid = 0
    for pred, gt in zip(pred_sets, gt_sets):
        if not gt:
            continue
        valid += 1
        matched = pred.intersection(gt)
        p_sum += len(matched) / len(pred) if pred else 0.0
        r_sum += len(matched) / len(gt) if gt else 0.0
    if valid == 0:
        return np.nan, np.nan
    return p_sum / valid, r_sum / valid


def _feature_coverage_ratio(pred_sets: List[set], feature_vocab: set) -> float:
    if not feature_vocab:
        return np.nan
    covered = set()
    for pred in pred_sets:
        covered.update(pred)
    return len(covered) / len(feature_vocab)


def _feature_diversity(pred_sets: List[set]) -> float:
    if len(pred_sets) < 2:
        return np.nan
    total_overlap = 0
    pairs = 0
    for i, left in enumerate(pred_sets):
        for right in pred_sets[i + 1:]:
            total_overlap += len(left.intersection(right))
            pairs += 1
    if pairs == 0:
        return np.nan
    return total_overlap / pairs


def _feature_hallucination(pred_sets: List[set], gt_sets: List[set]) -> Tuple[float, float]:
    token_num = 0
    token_den = 0
    sent_sum = 0.0
    sent_docs = 0
    for pred, gt in zip(pred_sets, gt_sets):
        hallucinated = pred.difference(gt)
        token_num += len(hallucinated)
        token_den += len(pred)
        sent_sum += len(hallucinated) / len(pred) if pred else 0.0
        sent_docs += int(len(hallucinated) > 0)
    if len(pred_sets) == 0:
        return np.nan, np.nan
    fhr = sent_sum / len(pred_sets)
    d_fhr = sent_docs / len(pred_sets)
    return fhr, d_fhr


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


def _truncate_history_text(history: str, max_items: int) -> str:
    text = str(history or "").strip()
    if (not text) or max_items <= 0:
        return text
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, list):
            return str(parsed[-max_items:])
    except Exception:
        pass
    parts = [part.strip() for part in text.split("', '")]
    if len(parts) > max_items:
        return "['" + "', '".join(parts[-max_items:]).strip("[]'") + "']"
    return text


# ===================== LLM scoring =====================

def _build_llm_score_prompt(
    explanation: str,
    review: Optional[str] = None,
    item_title: str = "",
    history: str = "",
    user_interest: str = "",
    item_feature: str = "",
) -> str:
    return EVAL_PROMPT_UNIFIED.format(
        item_title=str(item_title).strip() or "N/A",
        history=str(history).strip() or "N/A",
        user_interest=str(user_interest).strip() or "N/A",
        item_feature=str(item_feature).strip() or "N/A",
        review=str(review).strip() if review is not None and str(review).strip() else "N/A",
        explanation=str(explanation).strip(),
    )


def _parse_llm_score_response(text: str) -> Dict[str, float]:
    text = str(text).strip()
    if not text:
        return {}

    def _normalize_data(data) -> Dict[str, float]:
        if not isinstance(data, dict):
            return {}
        result: Dict[str, float] = {}
        for k, v in data.items():
            key = str(k).strip().lower()
            try:
                if isinstance(v, str):
                    m = re.search(r"-?\d+(?:\.\d+)?", v)
                    if not m:
                        continue
                    result[key] = float(m.group(0))
                else:
                    result[key] = float(v)
            except Exception:
                continue
        return result

    candidates = [text]

    fenced_blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    candidates.extend(block.strip() for block in fenced_blocks if block.strip())

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidates.append(text[start:end + 1].strip())

    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        try:
            data = json.loads(candidate)
            parsed = _normalize_data(data)
            if parsed:
                return parsed
        except Exception:
            pass
        try:
            data = json.loads(candidate.replace("'", '"'))
            parsed = _normalize_data(data)
            if parsed:
                return parsed
        except Exception:
            pass

    parsed: Dict[str, float] = {}
    metric_aliases = {
        "relevance": ["relevance"],
        "coherence": ["coherence"],
        "faithfulness": ["faithfulness"],
        "plausibility": ["plausibility"],
        "helpfulness": ["helpfulness", "helpful"],
        "overall": ["overall"],
    }

    # Preferred plain-text format:
    # relevance: 8
    # coherence: 7
    # ...
    line_hits = 0
    for metric, aliases in metric_aliases.items():
        for alias in aliases:
            pattern = rf"(?im)^\s*{re.escape(alias)}\s*:\s*(-?\d+(?:\.\d+)?)\s*$"
            match = re.search(pattern, text)
            if match:
                try:
                    parsed[metric] = float(match.group(1))
                    line_hits += 1
                    break
                except Exception:
                    pass
    if line_hits >= 4:
        return parsed

    for metric, aliases in metric_aliases.items():
        for alias in aliases:
            pattern = rf'(?i)["\']?{re.escape(alias)}["\']?\s*[:=]\s*["\']?\s*(-?\d+(?:\.\d+)?)'
            match = re.search(pattern, text)
            if match:
                try:
                    parsed[metric] = float(match.group(1))
                    break
                except Exception:
                    pass

    section_patterns = {
        "relevance": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?relevance\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:coherence|faithfulness|plausibility|helpfulness|overall)\b)|\Z)",
        "coherence": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?coherence\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:relevance|faithfulness|plausibility|helpfulness|overall)\b)|\Z)",
        "faithfulness": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?faithfulness\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:relevance|coherence|plausibility|helpfulness|overall)\b)|\Z)",
        "plausibility": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?plausibility\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:relevance|coherence|faithfulness|helpfulness|overall)\b)|\Z)",
        "helpfulness": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?helpfulness\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:relevance|coherence|faithfulness|plausibility|overall)\b)|\Z)",
        "overall": r"(?is)(?:^|\n)\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?overall\b(.*?)(?=(?:\n\s*(?:#+\s*)?(?:\d+\s*[\.\)]\s*)?(?:relevance|coherence|faithfulness|plausibility|helpfulness)\b)|\Z)",
    }
    for metric, pattern in section_patterns.items():
        if metric in parsed:
            continue
        match = re.search(pattern, text)
        if not match:
            continue
        section_text = match.group(1)
        score_match = re.search(r'(?i)\bscore\b\s*[:=]\s*(-?\d+(?:\.\d+)?)', section_text)
        if not score_match:
            score_match = re.search(r'(?i)\b(-?\d+(?:\.\d+)?)\s*/\s*10\b', section_text)
        if not score_match:
            score_match = re.search(r'(?i)\b(-?\d+(?:\.\d+)?)\s*/\s*5\b', section_text)
        if score_match:
            try:
                value = float(score_match.group(1))
                if "/5" in score_match.group(0):
                    value *= 2.0
                parsed[metric] = value
            except Exception:
                pass
    if parsed:
        return parsed

    return {}

def call_llm_score(
    explanation: str,
    review: Optional[str] = None,
    item_title: str = "",
    history: str = "",
    user_interest: str = "",
    item_feature: str = "",
    llm_port: int = 6009,
    llm_model_name: str = "review_summary_agent",
    infer_backend: str = "api",
) -> Tuple[str, str, Dict[str, float]]:
    prompt = _build_llm_score_prompt(
        explanation,
        review,
        item_title=item_title,
        history=history,
        user_interest=user_interest,
        item_feature=item_feature,
    )
    resp = call_llm_no_image(prompt, llm_port, llm_model_name, infer_backend=infer_backend)
    return prompt, str(resp), _parse_llm_score_response(resp)

def call_llm_score_batch(
    jobs: List[Tuple[int, str, Optional[str], str, str, str, str]],
    *,
    llm_port: int,
    llm_model_name: str,
    infer_backend: str,
    batch_size: int,
) -> List[Tuple[int, str, str, Dict[str, float], str]]:
    results: List[Tuple[int, str, str, Dict[str, float], str]] = []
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
                item_title=item_title,
                history=history,
                user_interest=user_interest,
                item_feature=item_feature,
            )
            for _, expl, rev, item_title, history, user_interest, item_feature in batch_jobs
        ]
        try:
            responses = call_llm_no_image_batch(
                prompts,
                llm_port,
                llm_model_name,
                infer_backend=infer_backend,
            )
            batch_error = ""
        except Exception as e:
            responses = [""] * len(batch_jobs)
            batch_error = f"{type(e).__name__}: {e}"
        stats = get_local_vllm_last_stats()
        if stats:
            pbar.set_postfix_str(
                f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                f"out={stats.get('output_tok_s', 0.0):.0f} "
                f"total={stats.get('total_tok_s', 0.0):.0f} "
                f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
            )
        for pos, ((idx, _, _, _, _, _, _), resp) in enumerate(zip(batch_jobs, responses)):
            parsed = _parse_llm_score_response(resp)
            err = batch_error
            if (not err) and (not parsed):
                err = "parse_empty"
            results.append((idx, prompts[pos], str(resp), parsed, err))
    return results


def _llm_score_job(
    idx: int,
    explanation: str,
    review: Optional[str],
    item_title: str,
    history: str,
    user_interest: str,
    item_feature: str,
    llm_port: int,
    llm_model_name: str,
    infer_backend: str,
) -> Tuple[int, str, str, Dict[str, float], str]:
    prompt, raw_response, scores = call_llm_score(
        explanation=explanation,
        review=review,
        item_title=item_title,
        history=history,
        user_interest=user_interest,
        item_feature=item_feature,
        llm_port=llm_port,
        llm_model_name=llm_model_name,
        infer_backend=infer_backend,
    )
    error = "" if scores else "parse_empty"
    return idx, prompt, raw_response, scores, error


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
    device: Optional[str] = None,
) -> Tuple[List[float], List[float], List[float]]:
    n = len(candidates)
    if n == 0:
        return [], [], []
    try:
        from bert_score import BERTScorer  # type: ignore
    except Exception as e:
        print(f"[WARN] import bert_score failed: {e}. Skip BERTScore.")
        return [np.nan] * n, [np.nan] * n, [np.nan] * n

    P_all: List[float] = []
    R_all: List[float] = []
    F1_all: List[float] = []
    try:
        # Build the scorer once and reuse it across all batches.
        scorer = BERTScorer(lang=lang, batch_size=batch_size, device=device)
        total_batches = (n + batch_size - 1) // batch_size
        iterator = range(0, n, batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc="BERTScore", unit="batch")
        for i in iterator:
            c = candidates[i:i + batch_size]
            r = references[i:i + batch_size]
            P, R, F1 = scorer.score(c, r)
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
    "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4", "ROUGE-L",
    "BERTScore-P", "BERTScore-R", "BERTScore-F1", "BartScore", "BLEURT",
    "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
    "Distinct-1", "Distinct-2", "USR", "FMR", "FCR", "DIV", "FP", "FR", "FHR", "D-FHR",
    "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness", "Overall",
]

BASE_DETAIL_COLS = ["user_id", "item_id", "have_review", "explain"]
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
OTHER_DETAIL_COLS = BASE_DETAIL_COLS + [
    "distinct1", "distinct2", "usr", "fmr", "fcr", "div", "fp", "fr", "fhr", "d_fhr",
]

SUMMARY_GROUP_COLS = {
    "lexical": ["name", "count_total", "BLEU-1", "BLEU-2", "BLEU-3", "BLEU-4", "ROUGE-L"],
    "llm": [
        "name", "count_total",
        "Relevance", "Coherence", "Faithfulness", "Plausibility", "Helpfulness", "Overall",
    ],
    "semantic": [
        "name", "count_total",
        "BERTScore-P", "BERTScore-R", "BERTScore-F1", "BartScore", "BLEURT",
        "GPTScore-RefHypo", "GPTScore-HypoRef", "GPTScore-AvgF", "GPTScore-HarmF",
    ],
    "other": [
        "name", "count_total",
        "Distinct-1", "Distinct-2", "USR", "FMR", "FCR", "DIV", "FP", "FR", "FHR", "D-FHR",
    ],
}
GROUP_METRIC_VALUE_COLS = {
    "lexical": ["bleu1", "bleu2", "bleu3", "bleu4", "rougeL"],
    "llm": ["llm_relevance", "llm_coherence", "llm_faithfulness", "llm_plausibility", "llm_helpfulness", "llm_overall"],
    "semantic": [
        "bertscore_p", "bertscore_r", "bertscore_f1", "bartscore", "bleurt",
        "gptscore_ref_hypo", "gptscore_hypo_ref", "gptscore_avg_f", "gptscore_harm_f",
    ],
    "other": ["distinct1", "distinct2", "usr", "fmr", "fcr", "div", "fp", "fr", "fhr", "d_fhr"],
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
    "other": {
        "distinct1": "Distinct-1",
        "distinct2": "Distinct-2",
        "usr": "USR",
        "fmr": "FMR",
        "fcr": "FCR",
        "div": "DIV",
        "fp": "FP",
        "fr": "FR",
        "fhr": "FHR",
        "d_fhr": "D-FHR",
    },
}


def _subset_existing_cols(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    keep = [c for c in cols if c in df.columns]
    return df[keep].copy()


def _active_metric_groups(
    use_llm_score: bool,
    enable_bartscore: bool,
    enable_bertscore: bool,
    enable_bleurt: bool,
    metric_group: str = "auto",
) -> List[str]:
    group = str(metric_group or "auto").strip().lower()
    if group == "other":
        return ["other"]
    if group == "lexical":
        return ["lexical"]
    if group == "llm":
        return ["llm"]
    if group in {"semantic", "semantic_core", "bleurt"}:
        return ["semantic"]
    if group == "all":
        return ["lexical", "llm", "semantic", "other"]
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
    if group == "other":
        args.use_llm_score = False
        args.enable_bartscore = False
        args.enable_bertscore = False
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
    if key_cols:
        part = part.drop_duplicates(subset=key_cols, keep="last")
    if os.path.exists(out_path):
        existing = pd.read_csv(out_path)
        part = _merge_detail_frames(existing, part, key_cols)
        if key_cols:
            part = part.drop_duplicates(subset=key_cols, keep="last")
    round_float_cols_inplace(part, 4)
    part.to_csv(out_path, index=False, encoding="utf-8", float_format="%.4f")
    print(f"[INFO] Saved CSV: {out_path}")


def _save_split_detail_csvs(df: pd.DataFrame, base_path: str, groups: List[str]) -> None:
    split_defs = {
        "lexical": LEXICAL_DETAIL_COLS,
        "llm": LLM_DETAIL_COLS,
        "semantic": SEMANTIC_DETAIL_COLS,
        "other": OTHER_DETAIL_COLS,
    }
    for prefix in groups:
        cols = split_defs[prefix]
        out_path = os.path.join(os.path.dirname(base_path), f"{prefix}_{os.path.basename(base_path)}")
        part = _subset_existing_cols(df, cols)
        _write_or_merge_detail_csv(out_path, part)


def _group_detail_paths(save_dir: str, base_name: str, group: str) -> Dict[str, str]:
    return {"total": os.path.join(save_dir, f"{group}_detail_{base_name}.csv")}


def _summarize_group_detail_file(path: str, group: str) -> Dict[str, float]:
    if not os.path.exists(path):
        return {}
    df = pd.read_csv(path)
    summary: Dict[str, float] = {
        "count_total": float(len(df)),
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


def evaluate_one_file(
    dataset: str,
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
    user_interest_files: Optional[List[str]] = None,
    item_feature_files: Optional[List[str]] = None,
    max_history_items: int = 16,
    max_user_interest_chars: int = 1024,
    max_item_feature_chars: int = 1024,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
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

    user_interest_paths = [
        _resolve_external_output_path(path, dataset)
        for path in _auto_fill_user_interest_files(dataset, user_interest_files)
    ]
    item_feature_paths = [
        _resolve_external_output_path(path, dataset)
        for path in _auto_fill_item_feature_files(dataset, item_feature_files)
    ]
    user_interest_map = _load_user_interest_map(user_interest_paths, max_user_interest_chars)
    item_feature_map = _load_item_feature_map(item_feature_paths, max_item_feature_chars)
    print(
        f"[Eval Evidence] user_interest_users={len(user_interest_map)}, "
        f"user_interest_files={len(user_interest_paths)}, "
        f"item_feature_items={len(item_feature_map)}, "
        f"item_feature_files={len(item_feature_paths)}"
    )

    if max_samples > 0:
        df = df.head(max_samples)

    feature_vocab = _extract_feature_vocab(item_feature_map)
    pred_texts = df["explain"].fillna("").astype(str).tolist()
    pred_token_lists = [_tokenize(text) for text in pred_texts]
    pred_feature_sets: List[set] = []
    gt_feature_sets: List[set] = []
    for _, row in df.iterrows():
        gt_text = item_feature_map.get(int(row["item_id"]), "")
        gt_set = _extract_feature_set(gt_text)
        pred_set = _extract_feature_set(str(row["explain"]))
        if feature_vocab:
            gt_set = gt_set.intersection(feature_vocab)
            pred_set = pred_set.intersection(feature_vocab)
        gt_feature_sets.append(gt_set)
        pred_feature_sets.append(pred_set)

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

    other_summary = {
        "distinct1": _extract_distinct_ngrams(pred_token_lists, 1),
        "distinct2": _extract_distinct_ngrams(pred_token_lists, 2),
        "usr": len(set(pred_texts)) / len(pred_texts) if pred_texts else np.nan,
        "fmr": _feature_matching_ratio(pred_feature_sets, gt_feature_sets),
        "fcr": _feature_coverage_ratio(pred_feature_sets, feature_vocab),
        "div": _feature_diversity(pred_feature_sets),
    }
    other_summary["fp"], other_summary["fr"] = _feature_precision_recall(pred_feature_sets, gt_feature_sets)
    other_summary["fhr"], other_summary["d_fhr"] = _feature_hallucination(pred_feature_sets, gt_feature_sets)
    for col, value in other_summary.items():
        df[col] = value

    df["llm_relevance"] = np.nan
    df["llm_coherence"] = np.nan
    df["llm_faithfulness"] = np.nan
    df["llm_plausibility"] = np.nan
    df["llm_helpfulness"] = np.nan
    df["llm_overall"] = np.nan

    has_ref_mask = df["reviewText"].notna() & (df["reviewText"].astype(str).str.strip() != "")
    idx_with_review = df.index[has_ref_mask].tolist()

    count_with_review = 0
    count_llm = 0
    count_llm_parse_fail = 0
    count_llm_request_fail = 0

    llm_jobs: List[Tuple[int, str, Optional[str], str, str, str, str]] = []
    first_prompt_printed = False

    for idx, row in tqdm(df.iterrows(), total=len(df)):
        expl = str(row["explain"])
        review = row["reviewText"]
        has_review = pd.notna(review) and str(review).strip() != ""
        item_title = str(row["item_title"]) if "item_title" in df.columns and pd.notna(row["item_title"]) else ""
        history = str(row["history"]) if "history" in df.columns and pd.notna(row["history"]) else ""
        history = _truncate_history_text(history, max_history_items)
        user_interest = user_interest_map.get(int(row["user_id"]), "")
        item_feature = item_feature_map.get(int(row["item_id"]), "")

        if has_review:
            count_with_review += 1
            bleu_scores = compute_bleu_scores(str(review), expl)
            df.at[idx, "bleu1"] = bleu_scores.get("bleu1", np.nan)
            df.at[idx, "bleu2"] = bleu_scores.get("bleu2", np.nan)
            df.at[idx, "bleu3"] = bleu_scores.get("bleu3", np.nan)
            df.at[idx, "bleu4"] = bleu_scores.get("bleu4", np.nan)
            df.at[idx, "rougeL"] = compute_rouge_l(str(review), expl)

            if use_llm_score:
                llm_jobs.append((idx, expl, str(review), item_title, history, user_interest, item_feature))
        else:
            if use_llm_score:
                llm_jobs.append((idx, expl, None, item_title, history, user_interest, item_feature))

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
            for idx, prompt_text, raw_response, llm_scores, llm_error in batch_results:
                count_llm += 1
                if llm_error:
                    if llm_error == "parse_empty":
                        count_llm_parse_fail += 1
                    else:
                        count_llm_request_fail += 1
                if not first_prompt_printed:
                    print("\n=== LLM Prompt Sample ===")
                    print(prompt_text)
                    print("=== End LLM Prompt Sample ===")
                    first_prompt_printed = True
                if "relevance" in llm_scores:
                    df.at[idx, "llm_relevance"] = llm_scores["relevance"]
                if "coherence" in llm_scores:
                    df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                if "faithfulness" in llm_scores:
                    df.at[idx, "llm_faithfulness"] = llm_scores["faithfulness"]
                if "plausibility" in llm_scores:
                    df.at[idx, "llm_plausibility"] = llm_scores["plausibility"]
                if "helpfulness" in llm_scores:
                    df.at[idx, "llm_helpfulness"] = llm_scores["helpfulness"]
                if "overall" in llm_scores:
                    df.at[idx, "llm_overall"] = llm_scores["overall"]
        else:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                future_to_idx = {}
                for idx, expl, rev, item_title, history, user_interest, item_feature in llm_jobs:
                    fut = executor.submit(
                        _llm_score_job,
                        idx,
                        expl,
                        rev,
                        item_title,
                        history,
                        user_interest,
                        item_feature,
                        llm_port,
                        llm_model_name,
                        llm_infer_backend,
                    )
                    future_to_idx[fut] = idx
                for fut in tqdm(as_completed(future_to_idx), total=len(future_to_idx), desc="LLM score"):
                    idx = future_to_idx[fut]
                    try:
                        idx, prompt_text, raw_response, llm_scores, llm_error = fut.result()
                    except Exception as e:
                        llm_scores = {}
                        llm_error = f"{type(e).__name__}: {e}"
                        raw_response = traceback.format_exc()
                        prompt_text = ""
                        count_llm_request_fail += 1

                    count_llm += 1
                    if llm_error == "parse_empty":
                        count_llm_parse_fail += 1
                    elif llm_error and not raw_response.startswith("Traceback"):
                        count_llm_request_fail += 1
                    if prompt_text and not first_prompt_printed:
                        print("\n=== LLM Prompt Sample ===")
                        print(prompt_text)
                        print("=== End LLM Prompt Sample ===")
                        first_prompt_printed = True
                    if "relevance" in llm_scores:
                        df.at[idx, "llm_relevance"] = llm_scores["relevance"]
                    if "coherence" in llm_scores:
                        df.at[idx, "llm_coherence"] = llm_scores["coherence"]
                    if "faithfulness" in llm_scores:
                        df.at[idx, "llm_faithfulness"] = llm_scores["faithfulness"]
                    if "plausibility" in llm_scores:
                        df.at[idx, "llm_plausibility"] = llm_scores["plausibility"]
                    if "helpfulness" in llm_scores:
                        df.at[idx, "llm_helpfulness"] = llm_scores["helpfulness"]
                    if "overall" in llm_scores:
                        df.at[idx, "llm_overall"] = llm_scores["overall"]

    if len(idx_with_review) > 0:
        refs = df.loc[idx_with_review, "reviewText"].astype(str).tolist()
        cands = df.loc[idx_with_review, "explain"].astype(str).tolist()

        if enable_bartscore:
            print("[INFO] Init BARTScore...")
            bart_scorer = setup_bart_scorer(bart_repo_path, device=device, checkpoint=bart_checkpoint)
            print("[INFO] Compute BARTScore (candidate -> reference)...")
            scores = compute_bartscore_batch(bart_scorer, cands, refs, batch_size=batch_size_bart)
            for i, s in zip(idx_with_review, scores):
                df.at[i, "bartscore"] = s

        if enable_bertscore:
            print(f"[INFO] Compute BERTScore (lang={bert_lang}) ...")
            P, R, F1 = compute_bertscore_batch(
                cands,
                refs,
                lang=bert_lang,
                batch_size=batch_size_bert,
                device=device,
            )
            for i, p, r, f1 in zip(idx_with_review, P, R, F1):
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
            for i, s in zip(idx_with_review, scores):
                df.at[i, "bleurt"] = s

    os.makedirs(save_dir, exist_ok=True)
    df = df.drop(columns=["user_interest", "item_feature"], errors="ignore")
    base = os.path.splitext(os.path.basename(explain_file))[0]
    detail_path = os.path.join(save_dir, f"detail_{base}.csv")

    groups = active_groups or ["lexical", "llm", "semantic", "other"]
    if save_combined:
        round_float_cols_inplace(df, 4)
        df.to_csv(detail_path, index=False, encoding="utf-8", float_format="%.4f")
        print(f"[INFO] Saved detail CSV: {detail_path}")
    _save_split_detail_csvs(df, detail_path, groups)

    summary: Dict[str, float] = {}
    summary["count_total"] = float(len(df))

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

    summary["Distinct-1"] = _nanmean(df["distinct1"])
    summary["Distinct-2"] = _nanmean(df["distinct2"])
    summary["USR"] = _nanmean(df["usr"])
    summary["FMR"] = _nanmean(df["fmr"])
    summary["FCR"] = _nanmean(df["fcr"])
    summary["DIV"] = _nanmean(df["div"])
    summary["FP"] = _nanmean(df["fp"])
    summary["FR"] = _nanmean(df["fr"])
    summary["FHR"] = _nanmean(df["fhr"])
    summary["D-FHR"] = _nanmean(df["d_fhr"])

    summary["Relevance"] = _nanmean(df["llm_relevance"])
    summary["Coherence"] = _nanmean(df["llm_coherence"])
    summary["Faithfulness"] = _nanmean(df["llm_faithfulness"])
    summary["Plausibility"] = _nanmean(df["llm_plausibility"])
    summary["Helpfulness"] = _nanmean(df["llm_helpfulness"])
    summary["Overall"] = _nanmean(df["llm_overall"])

    print("\n=== Counts ===")
    print(f"Total: {len(df)} | With review: {count_with_review}")
    if use_llm_score:
        print(
            f"LLM scored rows: {count_llm} | "
            f"request_fail: {count_llm_request_fail} | parse_fail: {count_llm_parse_fail}"
        )

    return df, summary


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
        choices=["auto", "lexical", "llm", "semantic", "semantic_core", "bleurt", "other", "all"],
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
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--user_interest_files", nargs="*", default=None)
    parser.add_argument("--item_feature_files", nargs="*", default=None)
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--max_item_feature_chars", type=int, default=1024)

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
        metric_group=args.metric_group,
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

        for f in files:
            _, s_total = evaluate_one_file(
                dataset=args.dataset,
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
                user_interest_files=args.user_interest_files,
                item_feature_files=args.item_feature_files,
                max_history_items=args.max_history_items,
                max_user_interest_chars=args.max_user_interest_chars,
                max_item_feature_chars=args.max_item_feature_chars,
            )

            name = os.path.splitext(os.path.basename(f))[0]
            if (not save_combined) and len(active_groups) == 1:
                group = active_groups[0]
                paths = _group_detail_paths(save_dir, name, group)
                s_total = _summarize_group_detail_file(paths["total"], group)

            row: Dict[str, float] = {"name": name}
            for k in SUMMARY_COLS:
                if k == "name":
                    continue
                row[k] = s_total.get(k, np.nan)
            summaries_total.append(row)
    finally:
        close_local_vllm()

    summary_total_df = _build_summary_df(summaries_total)

    summary_path = os.path.join(save_dir, summary_file)

    ensure_parent_dir(summary_path)
    if save_combined:
        summary_total_df.to_csv(summary_path, index=False, encoding="utf-8", float_format="%.4f")
        print(f"\n[INFO] Saved summary CSV: {summary_path}")
    for group in active_groups:
        _save_group_summary(summary_total_df, os.path.join(save_dir, f"summary_metrics_{group}.csv"), group)
    # Plot generation is disabled by default; keep evaluation outputs CSV-only.


if __name__ == "__main__":
    main()
