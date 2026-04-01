import argparse
import csv
import json
import math
import os
import re
import sys
from collections import Counter
from typing import Dict, Iterable, List, Optional, Tuple
from tqdm import tqdm


MODULE1_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(MODULE1_DIR, "..", ".."))
MODULE6_EXPLAIN_DIR = os.path.join(REPO_ROOT, "code", "module6", "explain")
SASREC_PYTHON_DIR = os.path.join(REPO_ROOT, "code", "module1", "SASRec", "SASRec.pytorch", "python")

if MODULE6_EXPLAIN_DIR not in sys.path:
    sys.path.append(MODULE6_EXPLAIN_DIR)
if SASREC_PYTHON_DIR not in sys.path:
    sys.path.append(SASREC_PYTHON_DIR)

from artifact_locator import format_experiment_tag, module2_review_interest_candidates, module3_item_feature_candidates
from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from summary_utils import format_item_feature_summary, format_user_preference_summary, normalize_text


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "for", "from", "had", "has", "have", "if", "in", "into", "is", "it", "its",
    "of", "on", "or", "that", "the", "their", "them", "there", "these", "they",
    "this", "those", "to", "was", "were", "will", "with", "would", "you", "your",
    "user", "users", "item", "items", "product", "products", "feature", "features",
    "review", "reviews", "interest", "interests",
}


def _ensure_parent_dir(path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)


def _resolve_module2_base(dataset: str) -> str:
    return os.path.join(REPO_ROOT, "code", "module2", "output", dataset)


def _resolve_module3_base(dataset: str) -> str:
    return os.path.join(REPO_ROOT, "code", "module3", "output", dataset)


def _clip_text(text: str, max_chars: int) -> str:
    value = normalize_text(text)
    if max_chars <= 0 or len(value) <= max_chars:
        return value
    if max_chars <= 4:
        return value[:max_chars]
    return value[: max_chars - 4].rstrip() + " ..."


def _clean_user_profile_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").replace("\r", "\n").strip()
    if not text:
        return ""
    text = re.sub(
        r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*",
        "",
        text,
    ).strip()
    text = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", text).strip()
    return re.sub(r"\s+", " ", text).strip()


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


def _format_interest_entries(entries: List[str], max_chars: int) -> str:
    seen = set()
    cleaned = []
    for entry in entries:
        norm = normalize_text(entry)
        key = norm.lower()
        if not norm or key in seen:
            continue
        seen.add(key)
        cleaned.append(norm)
    return _clip_text("\n".join(cleaned), max_chars)


def _load_csv_rows(path: str) -> Iterable[dict]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def _load_user_interest_map(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, str] = {}
    for path in paths:
        if not path or not os.path.exists(path):
            continue
        for row in _load_csv_rows(path):
            try:
                user_id = int(row.get("user_id", ""))
            except Exception:
                continue
            value = ""
            for key in ("interest", "user_interest", "review_interest", "history_interest", "answer", "user_cot", "cot", "explain", "review"):
                cur = str(row.get(key, "")).strip()
                if cur and cur.lower() != "nan":
                    value = cur
                    break
            if not value:
                continue
            entries = _extract_interest_entries(value)
            if entries:
                formatted = _format_interest_entries(entries, max_chars)
            else:
                formatted = _clip_text(format_user_preference_summary(_clean_user_profile_text(value)) or _clean_user_profile_text(value), max_chars)
            if formatted:
                merged[user_id] = formatted
    return merged


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, List[str]] = {}
    for path in paths:
        if not path or not os.path.exists(path):
            continue
        source_name = os.path.splitext(os.path.basename(path))[0].lower()
        if "review" in source_name:
            source_label = "review"
        elif "image" in source_name:
            source_label = "image"
        elif "attribute" in source_name:
            source_label = "attribute"
        else:
            source_label = "feature"
        for row in _load_csv_rows(path):
            try:
                item_id = int(row.get("item_id", ""))
            except Exception:
                continue
            value = ""
            for key in ("feature", "text_feature", "item_feature", "summary", "explain", "title", "price"):
                cur = str(row.get(key, "")).strip()
                if cur and cur.lower() != "nan":
                    value = cur
                    break
            if not value:
                continue
            merged.setdefault(item_id, [])
            if source_label == "attribute" and row.get("title"):
                price = str(row.get("price", "")).strip()
                title = str(row.get("title", "")).strip()
                value = f"title: {title}" + (f"; price: {price}" if price else "")
            merged[item_id].append(f"{source_label}: {format_item_feature_summary(value)}")

    out: Dict[int, str] = {}
    for item_id, parts in merged.items():
        seen = set()
        cleaned = []
        for part in parts:
            norm = normalize_text(part).lower()
            if not norm or norm in seen:
                continue
            seen.add(norm)
            cleaned.append(part)
        if cleaned:
            out[item_id] = _clip_text("\n".join(cleaned), max_chars)
    return out


def _read_recommendation_map(path: str) -> Dict[int, List[int]]:
    rec_map: Dict[int, List[int]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            try:
                user_text, items_text = line.split("\t", 1)
            except ValueError:
                continue
            try:
                user_id = int(user_text)
            except Exception:
                continue
            item_ids = []
            for token in items_text.split():
                try:
                    item_ids.append(int(token))
                except Exception:
                    continue
            if item_ids:
                rec_map[user_id] = item_ids
    return rec_map


def _read_recommendation_score_map(path: str) -> Dict[int, Dict[int, float]]:
    score_map: Dict[int, Dict[int, float]] = {}
    if not path or not os.path.exists(path):
        return score_map
    for row in _load_csv_rows(path):
        try:
            user_id = int(row.get("user_id", ""))
            item_id = int(row.get("item_id", ""))
            score = float(row.get("score", ""))
        except Exception:
            continue
        score_map.setdefault(user_id, {})
        score_map[user_id][item_id] = score
    return score_map


def _write_recommendation_map(path: str, rec_map: Dict[int, List[int]]) -> None:
    _ensure_parent_dir(path)
    with open(path, "w", encoding="utf-8") as f:
        for user_id in sorted(rec_map):
            item_text = " ".join(str(item_id) for item_id in rec_map[user_id])
            f.write(f"{user_id}\t{item_text}\n")


def _tokenize(text: str) -> List[str]:
    text = normalize_text(text).lower()
    tokens = re.findall(r"[a-z0-9]+", text)
    return [tok for tok in tokens if len(tok) >= 3 and tok not in STOPWORDS]


def _collect_weighted_terms(text: str) -> Counter:
    tokens = _tokenize(text)
    counts = Counter(tokens)
    weighted = Counter()
    for token, count in counts.items():
        weighted[token] = 1.0 + 0.15 * min(count - 1, 4)
    return weighted


def _phrase_candidates(text: str) -> List[str]:
    phrases = []
    for entry in _extract_interest_entries(text):
        words = _tokenize(entry)
        if len(words) >= 3:
            phrases.append(" ".join(words[:6]))
    return phrases


def _evidence_similarity(user_interest: str, item_feature: str) -> Tuple[float, List[str]]:
    user_terms = _collect_weighted_terms(user_interest)
    item_terms = set(_tokenize(item_feature))
    if not user_terms or not item_terms:
        return 0.0, []

    matched_terms = sorted((tok for tok in user_terms if tok in item_terms), key=lambda tok: (-user_terms[tok], tok))
    overlap_weight = sum(user_terms[tok] for tok in matched_terms)
    total_weight = sum(user_terms.values())
    coverage = overlap_weight / max(1e-9, total_weight)
    union = len(set(user_terms) | item_terms)
    jaccard = len(matched_terms) / max(1, union)

    item_text_norm = f" {normalize_text(item_feature).lower()} "
    phrase_hits = 0
    phrase_total = 0
    for phrase in _phrase_candidates(user_interest):
        norm = normalize_text(phrase).lower()
        if len(norm) < 12:
            continue
        phrase_total += 1
        if f" {norm} " in item_text_norm:
            phrase_hits += 1
    phrase_score = phrase_hits / max(1, phrase_total) if phrase_total else 0.0

    score = 0.6 * coverage + 0.25 * jaccard + 0.15 * phrase_score
    return float(min(1.0, max(0.0, score))), matched_terms[:8]


def _base_rank_score(rank_idx: int, total: int) -> float:
    if total <= 1:
        return 1.0
    return 1.0 - (rank_idx / max(1, total - 1))


def _normalize_user_scores(item_ids: List[int], user_score_map: Optional[Dict[int, float]]) -> Dict[int, float]:
    if not user_score_map:
        return {}
    values = [float(user_score_map[item_id]) for item_id in item_ids if item_id in user_score_map]
    if not values:
        return {}
    min_v = min(values)
    max_v = max(values)
    if max_v <= min_v:
        return {item_id: 1.0 for item_id in item_ids if item_id in user_score_map}
    return {
        item_id: (float(user_score_map[item_id]) - min_v) / (max_v - min_v)
        for item_id in item_ids
        if item_id in user_score_map
    }


def _normalize_score_map(score_map: Dict[int, float]) -> Dict[int, float]:
    if not score_map:
        return {}
    values = [float(value) for value in score_map.values()]
    if not values:
        return {}
    min_v = min(values)
    max_v = max(values)
    if max_v <= min_v:
        return {item_id: 1.0 for item_id in score_map}
    return {
        item_id: (float(value) - min_v) / (max_v - min_v)
        for item_id, value in score_map.items()
    }


def _resolve_stage_keep_count(total: int, abs_topk: int, ratio: float) -> int:
    if total <= 0:
        return 0
    if ratio and ratio > 0:
        return min(total, max(1, int(math.ceil(total * ratio))))
    if abs_topk and abs_topk > 0:
        return min(total, max(1, int(abs_topk)))
    return total


def _build_pointwise_prompt(
    user_id: int,
    item_id: int,
    user_interest: str,
    item_feature: str,
    base_score: float,
    evidence_score: float,
    orig_rank: int,
) -> str:
    user_block = normalize_text(user_interest) or "N/A"
    item_block = normalize_text(item_feature) or "N/A"
    return (
        "You are scoring recommendation relevance for reranking.\n"
        "Given a user's interests and an item's extracted features, estimate how suitable this item is for the user.\n"
        "This is a recommendation task, not exact category matching.\n"
        "An item can still be relevant if it matches the user's preferred use case, function, style, quality, or purchase intent, even when wording differs.\n"
        "Do not over-penalize an item only because it is not the exact same noun as one interest phrase.\n"
        "Use only the evidence provided. Do not assume missing facts.\n\n"
        "Scoring guide:\n"
        "0-20: clearly irrelevant or contradictory to the user's interests\n"
        "21-40: weak relevance, only slight overlap\n"
        "41-60: moderate relevance, some useful match signals\n"
        "61-80: strong relevance, multiple convincing match signals\n"
        "81-100: extremely strong relevance, highly likely to satisfy the user's interests\n\n"
        "Focus on:\n"
        "- functional fit\n"
        "- use-case fit\n"
        "- quality/style/material/preferences fit\n"
        "- whether the item seems plausibly useful or attractive to the user\n\n"
        "Avoid:\n"
        "- rejecting an item only because the product category wording is different\n"
        "- acting like a strict taxonomy classifier\n"
        "- using outside knowledge beyond the given text\n\n"
        "Return exactly two lines:\n"
        "score: <integer 0-100>\n"
        "reason: <short phrase under 12 words>\n\n"
        f"user_id: {user_id}\n"
        f"item_id: {item_id}\n"
        f"original_rank: {orig_rank}\n"
        f"base_score: {base_score:.6f}\n"
        f"cheap_evidence_score: {evidence_score:.6f}\n"
        f"user_interest: {user_block}\n"
        f"item_feature: {item_block}\n"
    )


def _parse_pointwise_response(text: str) -> Tuple[float, str]:
    raw = str(text or "").strip()
    if not raw:
        return 0.0, ""
    score_match = re.search(r"(?im)^\s*score\s*:\s*([0-9]{1,3}(?:\.[0-9]+)?)\s*$", raw)
    if not score_match:
        score_match = re.search(r"([0-9]{1,3}(?:\.[0-9]+)?)", raw)
    try:
        score = float(score_match.group(1)) if score_match else 0.0
    except Exception:
        score = 0.0
    score = max(0.0, min(100.0, score)) / 100.0
    reason_match = re.search(r"(?im)^\s*reason\s*:\s*(.+?)\s*$", raw)
    reason = reason_match.group(1).strip() if reason_match else raw.splitlines()[0].strip()
    reason = re.sub(r"\s+", " ", reason).strip()
    return score, reason[:160]


def _apply_pointwise_llm_scores(
    user_id: int,
    scored_rows: List[dict],
    user_interest: str,
    llm_port: int,
    llm_model_name: str,
    llm_infer_backend: str,
    llm_batch_size: int,
) -> List[dict]:
    if not user_interest or not scored_rows:
        return scored_rows

    llm_rows = list(scored_rows)
    prompts = []
    active_rows = []
    for row in llm_rows:
        item_feature = row.get("_item_feature", "")
        if not item_feature:
            continue
        prompts.append(
            _build_pointwise_prompt(
                user_id=user_id,
                item_id=row["item_id"],
                user_interest=user_interest,
                item_feature=item_feature,
                base_score=float(row["_sort_base"]),
                evidence_score=float(row.get("_cheap_evidence", 0.0)),
                orig_rank=int(row["orig_rank"]),
            )
        )
        active_rows.append(row)

    if not prompts:
        return scored_rows

    outputs: List[str] = []
    batch_size = max(1, llm_batch_size)
    total_batches = (len(prompts) + batch_size - 1) // batch_size
    for start in tqdm(
        range(0, len(prompts), batch_size),
        total=total_batches,
        desc=f"llm_refine user={user_id}",
        unit="batch",
    ):
        batch_prompts = prompts[start:start + batch_size]
        outputs.extend(
            call_llm_no_image_batch(
                batch_prompts,
                llm_port,
                model_name=llm_model_name,
                infer_backend=llm_infer_backend,
            )
        )

    for row, output in zip(active_rows, outputs):
        llm_score, llm_reason = _parse_pointwise_response(output)
        row["llm_score"] = round(llm_score, 6)
        row["llm_reason"] = llm_reason

    return scored_rows


def _finalize_rows_for_weight(
    scored_rows: List[dict],
    final_topk: int,
    llm_refine_topk: int,
    llm_weight: float,
) -> List[dict]:
    ranked_rows = [dict(row) for row in scored_rows]
    ranked_rows.sort(key=lambda row: (-row["_sort_final"], -row["_sort_base"], row["orig_rank"], row["item_id"]))
    llm_candidate_count = _resolve_stage_keep_count(len(ranked_rows), llm_refine_topk, 0.0)
    final_keep_count = min(llm_candidate_count, max(1, final_topk if final_topk > 0 else llm_candidate_count))
    stage_rows = ranked_rows[:llm_candidate_count]

    if llm_weight > 0:
        for row in stage_rows:
            cheap_score = float(row["cheap_score"])
            llm_score = float(row["llm_score"] or 0.0)
            refined_score = (1.0 - llm_weight) * cheap_score + llm_weight * llm_score
            row["final_score"] = round(refined_score, 6)
            row["_sort_final"] = refined_score
    else:
        for row in stage_rows:
            row["final_score"] = round(float(row["cheap_score"]), 6)
            row["_sort_final"] = float(row["cheap_score"])

    stage_rows.sort(key=lambda row: (-row["_sort_final"], -row["_sort_base"], row["orig_rank"], row["item_id"]))
    kept = stage_rows[: max(1, final_keep_count if final_keep_count > 0 else len(stage_rows))]
    for new_rank, row in enumerate(kept, start=1):
        row["new_rank"] = new_rank
    for row in kept:
        row.pop("_cheap_evidence", None)
        row.pop("_item_feature", None)
        row.pop("_sort_final", None)
        row.pop("_sort_base", None)
        row.pop("_sort_vanilla", None)
    return kept


def _finalize_rows_for_mode(
    scored_rows: List[dict],
    *,
    final_topk: int,
    sort_key: str,
) -> List[dict]:
    ranked_rows = [dict(row) for row in scored_rows]
    ranked_rows.sort(key=lambda row: (-float(row[sort_key]), -float(row["_sort_base"]), row["orig_rank"], row["item_id"]))
    keep_count = min(len(ranked_rows), max(1, final_topk if final_topk > 0 else len(ranked_rows)))
    kept = ranked_rows[:keep_count]
    for new_rank, row in enumerate(kept, start=1):
        row["new_rank"] = new_rank
    for row in kept:
        row.pop("_cheap_evidence", None)
        row.pop("_item_feature", None)
        row.pop("_sort_final", None)
        row.pop("_sort_base", None)
        row.pop("_sort_vanilla", None)
    return kept


def _rerank_for_user(
    user_id: int,
    item_ids: List[int],
    user_interest: str,
    item_feature_map: Dict[int, str],
    recommendation_score_map: Dict[int, Dict[int, float]],
    final_topk: int,
    lambda_base: float,
    embedding_model_path: str,
    embedding_device: str,
    llm_refine_topk: int,
    llm_weights: List[float],
    llm_port: int,
    llm_model_name: str,
    llm_infer_backend: str,
    llm_batch_size: int,
) -> Tuple[List[int], List[dict], Dict[str, Tuple[List[int], List[dict]]]]:
    scored_rows = []
    total = len(item_ids)
    normalized_scores = _normalize_user_scores(item_ids, recommendation_score_map.get(user_id))

    for rank_idx, item_id in enumerate(item_ids):
        raw_score = recommendation_score_map.get(user_id, {}).get(item_id)
        base_score = normalized_scores.get(item_id, _base_rank_score(rank_idx, total))
        item_feature = item_feature_map.get(item_id, "")
        evidence_score, matched_terms = _evidence_similarity(user_interest, item_feature)
        final_score = lambda_base * base_score + (1.0 - lambda_base) * evidence_score
        scored_rows.append({
            "user_id": user_id,
            "item_id": item_id,
            "orig_rank": rank_idx + 1,
            "raw_rec_score": "" if raw_score is None else round(float(raw_score), 6),
            "base_score": round(base_score, 6),
            "evidence_score": round(evidence_score, 6),
            "cheap_score": round(final_score, 6),
            "llm_score": "",
            "llm_reason": "",
            "final_score": round(final_score, 6),
            "matched_terms": " ".join(matched_terms),
            "_cheap_evidence": evidence_score,
            "_item_feature": item_feature,
            "_sort_final": final_score,
            "_sort_vanilla": base_score,
            "_sort_base": base_score,
        })

    scored_rows.sort(key=lambda row: (-row["_sort_final"], -row["_sort_base"], row["orig_rank"], row["item_id"]))
    if any(weight > 0 for weight in llm_weights):
        refine_count = _resolve_stage_keep_count(len(scored_rows), llm_refine_topk, 0.0)
        refined_rows = _apply_pointwise_llm_scores(
            user_id=user_id,
            scored_rows=scored_rows[:refine_count],
            user_interest=user_interest,
            llm_port=llm_port,
            llm_model_name=llm_model_name,
            llm_infer_backend=llm_infer_backend,
            llm_batch_size=llm_batch_size,
        )
        scored_rows = refined_rows + scored_rows[refine_count:]
    vanilla_rows = _finalize_rows_for_mode(
        scored_rows=scored_rows,
        final_topk=final_topk,
        sort_key="_sort_vanilla",
    )
    coarse_rows = _finalize_rows_for_mode(
        scored_rows=scored_rows,
        final_topk=final_topk,
        sort_key="_sort_final",
    )
    results: Dict[str, Tuple[List[int], List[dict]]] = {}
    for weight in llm_weights:
        key = str(weight)
        kept = _finalize_rows_for_weight(
            scored_rows=scored_rows,
            final_topk=final_topk,
            llm_refine_topk=llm_refine_topk,
            llm_weight=weight,
        )
        results[key] = ([row["item_id"] for row in kept], kept)
    return (
        [row["item_id"] for row in vanilla_rows],
        vanilla_rows,
        {
            "coarse": ([row["item_id"] for row in coarse_rows], coarse_rows),
            **results,
        },
    )


def _evaluate_rank_metrics(dataset_name: str, rec_map: Dict[int, List[int]], topk: int) -> dict:
    try:
        from utils import data_partition
    except Exception as exc:
        return {
            "users": 0,
            "hr": 0.0,
            "ndcg": 0.0,
            "mrr": 0.0,
            "skipped": True,
            "reason": f"failed to import SASRec evaluation utilities: {exc}",
        }

    old_cwd = os.getcwd()
    try:
        os.chdir(SASREC_PYTHON_DIR)
        _, _, test, _, _ = data_partition(dataset_name)
    except Exception as exc:
        return {
            "users": 0,
            "hr": 0.0,
            "ndcg": 0.0,
            "mrr": 0.0,
            "skipped": True,
            "reason": f"failed to load dataset split: {exc}",
        }
    finally:
        os.chdir(old_cwd)
    total = 0
    hr = 0.0
    ndcg = 0.0
    mrr = 0.0
    for user_id, item_ids in rec_map.items():
        if user_id not in test or not test[user_id]:
            continue
        target_item = test[user_id][0]
        ranked = item_ids[:topk]
        total += 1
        if target_item not in ranked:
            continue
        pos = ranked.index(target_item)
        hr += 1.0
        ndcg += 1.0 / math.log2(pos + 2.0)
        mrr += 1.0 / (pos + 1.0)
    if total == 0:
        return {"users": 0, "hr": 0.0, "ndcg": 0.0, "mrr": 0.0}
    return {
        "users": total,
        "hr": hr / total,
        "ndcg": ndcg / total,
        "mrr": mrr / total,
    }


def _default_user_interest_paths(dataset: str, user_top_pct: str) -> List[str]:
    base_dir = _resolve_module2_base(dataset)
    return [path for path in module2_review_interest_candidates(base_dir, user_top_pct) if path]


def _default_item_feature_paths(dataset: str, user_top_pct: str, recommended_item_topk: int, rec_model: str = "") -> List[str]:
    base_dir = _resolve_module3_base(dataset)
    return [path for path in module3_item_feature_candidates(base_dir, user_top_pct, recommended_item_topk, rec_model=rec_model) if path]


def main() -> None:
    parser = argparse.ArgumentParser(description="Explanation-aware reranking for recommendation results.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", type=str, default="sasrec")
    parser.add_argument("--recommendation_file", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--direct_recommendation_file", default="")
    parser.add_argument("--recommendation_score_file", default="")
    parser.add_argument("--details_output_file", default="")
    parser.add_argument("--metrics_output_file", default="")
    parser.add_argument("--vanilla_output_file", default="")
    parser.add_argument("--coarse_output_file", default="")
    parser.add_argument("--embedding_output_file", default="")
    parser.add_argument("--user_top_pct", type=str, default="1.0")
    parser.add_argument("--recommended_item_topk", type=int, default=10, help="The candidate depth already used to build module3 features.")
    parser.add_argument("--final_topk", type=int, default=10)
    parser.add_argument("--lambda_base", type=float, default=0.65)
    parser.add_argument("--embedding_model_path", type=str, default="")
    parser.add_argument("--embedding_device", type=str, default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--max_item_feature_chars", type=int, default=1024)
    parser.add_argument("--user_interest_file", type=str, default="")
    parser.add_argument("--user_interest_files", type=str, nargs="*", default=[])
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", type=str, nargs="*", default=[])
    parser.add_argument("--limit_to_interest_users", action="store_true", default=False)
    parser.add_argument("--llm_refine_topk", type=int, default=0)
    parser.add_argument("--llm_weight", type=float, default=0.4)
    parser.add_argument("--llm_weight_list", type=str, default="")
    parser.add_argument("--best_weight_by", type=str, default="ndcg", choices=["hr", "ndcg", "mrr"])
    parser.add_argument("--llm_infer_backend", type=str, default="api", choices=["api", "vllm"])
    parser.add_argument("--llm_port", type=int, default=8016)
    parser.add_argument("--llm_model_name", type=str, default="review_summary_agent")
    parser.add_argument("--llm_model_path", type=str, default="")
    parser.add_argument("--llm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--llm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--llm_max_model_len", type=int, default=4096)
    parser.add_argument("--llm_max_num_seqs", type=int, default=64)
    parser.add_argument("--llm_dtype", type=str, default="auto")
    parser.add_argument("--llm_max_new_tokens", type=int, default=32)
    parser.add_argument("--llm_batch_size", type=int, default=16)
    args = parser.parse_args()

    user_interest_paths = list(args.user_interest_files or [])
    if args.user_interest_file:
        user_interest_paths.append(args.user_interest_file)
    if not user_interest_paths:
        user_interest_paths = _default_user_interest_paths(args.dataset, args.user_top_pct)

    item_feature_paths = list(args.item_feature_files or [])
    if args.item_feature_file:
        item_feature_paths.append(args.item_feature_file)
    if not item_feature_paths:
        item_feature_paths = _default_item_feature_paths(
            args.dataset,
            args.user_top_pct,
            args.recommended_item_topk,
            rec_model=args.rec_model,
        )

    user_interest_map = _load_user_interest_map(user_interest_paths, args.max_user_interest_chars)
    item_feature_map = _merge_item_feature_maps(item_feature_paths, args.max_item_feature_chars)
    input_rec_map = _read_recommendation_map(args.recommendation_file)
    direct_rec_map = _read_recommendation_map(args.direct_recommendation_file) if args.direct_recommendation_file else {}
    recommendation_score_map = _read_recommendation_score_map(args.recommendation_score_file)

    output_stem, output_ext = os.path.splitext(args.output_file)
    if not output_ext:
        output_ext = ".txt"
    vanilla_output_file = args.vanilla_output_file or f"{output_stem}_vanilla{output_ext}"
    coarse_output_file = args.coarse_output_file or args.embedding_output_file or f"{output_stem}_coarse{output_ext}"

    if args.limit_to_interest_users:
        allowed_users = set(user_interest_map)
        input_rec_map = {user_id: items for user_id, items in input_rec_map.items() if user_id in allowed_users}
        direct_rec_map = {user_id: items for user_id, items in direct_rec_map.items() if user_id in allowed_users}
        recommendation_score_map = {
            user_id: score_map
            for user_id, score_map in recommendation_score_map.items()
            if user_id in allowed_users
        }

    print(f"[Input] recommendation_file={args.recommendation_file}")
    print(f"[Input] direct_recommendation_file={args.direct_recommendation_file or 'N/A'}")
    print(f"[Input] recommendation_score_file={args.recommendation_score_file or 'N/A'}")
    print(f"[Input] user_interest_files={len(user_interest_paths)}, item_feature_files={len(item_feature_paths)}")
    if user_interest_paths:
        print(f"[Input] resolved_user_interest_files={user_interest_paths}")
    if item_feature_paths:
        print(f"[Input] resolved_item_feature_files={item_feature_paths}")
    print(f"[Input] user_interest_users={len(user_interest_map)}, item_feature_items={len(item_feature_map)}")
    print(f"[Config] limit_to_interest_users={args.limit_to_interest_users}")
    print(f"[Config] experiment_tag={format_experiment_tag(args.user_top_pct, args.recommended_item_topk)}, final_topk={args.final_topk}, lambda_base={args.lambda_base:.2f}")
    print(
        f"[Config] llm_refine_topk={args.llm_refine_topk}, "
        f"llm_weight={args.llm_weight:.2f}, "
        f"llm_backend={args.llm_infer_backend}"
    )

    if args.llm_weight_list.strip():
        normalized_weight_list = args.llm_weight_list.replace("\\\n", "").replace("\\", "").strip()
        llm_weight_values = [
            max(0.0, min(1.0, float(token.strip())))
            for token in re.split(r"[,/]", normalized_weight_list)
            if token.strip()
        ]
    else:
        llm_weight_values = [max(0.0, min(1.0, args.llm_weight))]
    primary_weight = llm_weight_values[0]
    multi_weight = len(llm_weight_values) > 1
    if multi_weight:
        print(f"[Config] llm_weight_list={llm_weight_values}")

    llm_enabled = any(weight > 0 for weight in llm_weight_values) and args.llm_refine_topk > 0
    if llm_enabled and is_local_vllm_enabled(args.llm_infer_backend):
        configure_local_vllm(
            enabled=True,
            model_path=args.llm_model_path,
            tensor_parallel_size=args.llm_tensor_parallel_size,
            gpu_memory_utilization=args.llm_gpu_memory_utilization,
            max_model_len=args.llm_max_model_len,
            max_num_seqs=args.llm_max_num_seqs,
            dtype=args.llm_dtype,
            max_new_tokens=args.llm_max_new_tokens,
        )
        warmup_local_vllm()

    reranked_maps: Dict[str, Dict[int, List[int]]] = {str(weight): {} for weight in llm_weight_values}
    detail_rows_map: Dict[str, List[dict]] = {str(weight): [] for weight in llm_weight_values}
    vanilla_map: Dict[int, List[int]] = {}
    coarse_map: Dict[int, List[int]] = {}
    matched_users = 0
    try:
        for user_id, item_ids in tqdm(
            sorted(input_rec_map.items()),
            total=len(input_rec_map),
            desc="rerank_users",
            unit="user",
        ):
            user_interest = user_interest_map.get(user_id, "")
            if user_interest:
                matched_users += 1
            vanilla_items, vanilla_rows, per_weight_results = _rerank_for_user(
                user_id=user_id,
                item_ids=item_ids,
                user_interest=user_interest,
                item_feature_map=item_feature_map,
                recommendation_score_map=recommendation_score_map,
                final_topk=args.final_topk,
                lambda_base=args.lambda_base,
                embedding_model_path=args.embedding_model_path,
                embedding_device=args.embedding_device,
                llm_refine_topk=max(0, int(args.llm_refine_topk)),
                llm_weights=llm_weight_values,
                llm_port=args.llm_port,
                llm_model_name=args.llm_model_name,
                llm_infer_backend=args.llm_infer_backend,
                llm_batch_size=args.llm_batch_size,
            )
            vanilla_map[user_id] = (
                direct_rec_map.get(user_id, [])[: max(1, args.final_topk)]
                if user_id in direct_rec_map
                else vanilla_items
            )
            coarse_items, _ = per_weight_results["coarse"]
            coarse_map[user_id] = coarse_items
            for weight_key, (reranked_items, rows) in per_weight_results.items():
                if weight_key == "coarse":
                    continue
                reranked_maps[weight_key][user_id] = reranked_items
                detail_rows_map[weight_key].extend(rows)
    finally:
        if llm_enabled and is_local_vllm_enabled(args.llm_infer_backend):
            close_local_vllm()

    eval_topk = max(1, args.final_topk)
    vanilla_metrics = _evaluate_rank_metrics(args.dataset, vanilla_map, eval_topk)
    coarse_metrics = _evaluate_rank_metrics(args.dataset, coarse_map, eval_topk)
    metrics_note = "Metrics are computed on the current recommendation list against the SASRec held-out test item under the existing sampled-ranking pipeline."
    if multi_weight:
        best_weight = None
        best_after_metrics = None
        metrics = {
            "dataset": args.dataset,
            "evaluation_topk": eval_topk,
            "sampled_ranking_note": metrics_note,
            "primary_llm_weight": primary_weight,
            "best_weight_by": args.best_weight_by,
            "weights": {},
        }
        for weight in llm_weight_values:
            after_metrics = _evaluate_rank_metrics(args.dataset, reranked_maps[str(weight)], eval_topk)
            metrics["weights"][str(weight)] = {
                "before": vanilla_metrics,
                "after": after_metrics,
            }
            if (
                best_weight is None
                or float(after_metrics.get(args.best_weight_by, 0.0)) > float(best_after_metrics.get(args.best_weight_by, 0.0))
                or (
                    float(after_metrics.get(args.best_weight_by, 0.0)) == float(best_after_metrics.get(args.best_weight_by, 0.0))
                    and float(weight) < float(best_weight)
                )
            ):
                best_weight = str(weight)
                best_after_metrics = after_metrics
            print(
                "[Metric] "
                f"llm_weight={weight:.2f}; "
                f"vanilla HR@{eval_topk}={vanilla_metrics['hr']:.4f}, NDCG@{eval_topk}={vanilla_metrics['ndcg']:.4f}, MRR@{eval_topk}={vanilla_metrics['mrr']:.4f}; "
                f"coarse HR@{eval_topk}={coarse_metrics['hr']:.4f}, NDCG@{eval_topk}={coarse_metrics['ndcg']:.4f}, MRR@{eval_topk}={coarse_metrics['mrr']:.4f}; "
                f"after HR@{eval_topk}={after_metrics['hr']:.4f}, NDCG@{eval_topk}={after_metrics['ndcg']:.4f}, MRR@{eval_topk}={after_metrics['mrr']:.4f}"
            )
        primary_key = str(best_weight)
        metrics["selected_output_llm_weight"] = best_weight
        metrics["selected_output_after"] = best_after_metrics
        print(f"[Select] best llm_weight by {args.best_weight_by} = {best_weight}")
    else:
        primary_key = str(primary_weight)
        reranked_map = reranked_maps[primary_key]
        after_metrics = _evaluate_rank_metrics(args.dataset, reranked_map, eval_topk)
        metrics = {
            "dataset": args.dataset,
            "evaluation_topk": eval_topk,
            "sampled_ranking_note": metrics_note,
            "before": vanilla_metrics,
            "after": after_metrics,
        }
        print(
            "[Metric] "
            f"vanilla HR@{eval_topk}={vanilla_metrics['hr']:.4f}, NDCG@{eval_topk}={vanilla_metrics['ndcg']:.4f}, MRR@{eval_topk}={vanilla_metrics['mrr']:.4f}; "
            f"coarse HR@{eval_topk}={coarse_metrics['hr']:.4f}, NDCG@{eval_topk}={coarse_metrics['ndcg']:.4f}, MRR@{eval_topk}={coarse_metrics['mrr']:.4f}; "
            f"after HR@{eval_topk}={after_metrics['hr']:.4f}, NDCG@{eval_topk}={after_metrics['ndcg']:.4f}, MRR@{eval_topk}={after_metrics['mrr']:.4f}"
        )

    reranked_map = reranked_maps[primary_key]
    detail_rows = detail_rows_map[primary_key]
    metrics["comparison"] = {
        "vanilla": vanilla_metrics,
        "coarse": coarse_metrics,
        "evixrec": _evaluate_rank_metrics(args.dataset, reranked_map, eval_topk),
    }
    metrics["comparison_note"] = "Vanilla uses the direct top-k list when available; Coarse reranks the candidate list using base recommendation signals and evidence-match scores; EviXRec adds LLM refinement on top of the coarse rerank."
    metrics["comparison_files"] = {
        "vanilla": vanilla_output_file,
        "coarse": coarse_output_file,
        "evixrec": args.output_file,
    }

    _write_recommendation_map(vanilla_output_file, vanilla_map)
    _write_recommendation_map(coarse_output_file, coarse_map)
    _write_recommendation_map(args.output_file, reranked_map)
    print(f"[Output] vanilla recommendation saved to {vanilla_output_file}")
    print(f"[Output] coarse recommendation saved to {coarse_output_file}")
    print(f"[Output] reranked recommendation saved to {args.output_file}")
    print(f"[Coverage] users_in_input={len(input_rec_map)}, users_with_interest={matched_users}")

    if args.details_output_file:
        _ensure_parent_dir(args.details_output_file)
        with open(args.details_output_file, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "user_id", "item_id", "orig_rank", "new_rank", "raw_rec_score",
                    "base_score", "evidence_score", "cheap_score",
                    "llm_score", "final_score", "matched_terms", "llm_reason",
                ],
            )
            writer.writeheader()
            writer.writerows(detail_rows)
        print(f"[Output] rerank detail saved to {args.details_output_file}")

    if args.metrics_output_file:
        _ensure_parent_dir(args.metrics_output_file)
        with open(args.metrics_output_file, "w", encoding="utf-8") as f:
            json.dump(metrics, f, ensure_ascii=False, indent=2)
        print(f"[Output] metric summary saved to {args.metrics_output_file}")


if __name__ == "__main__":
    main()
