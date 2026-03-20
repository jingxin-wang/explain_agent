import argparse
import csv
import json
import math
import os
import re
import sys
from collections import Counter
from typing import Dict, Iterable, List, Optional, Tuple


MODULE1_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(MODULE1_DIR, "..", ".."))
MODULE6_EXPLAIN_DIR = os.path.join(REPO_ROOT, "code", "module6", "explain")
SASREC_PYTHON_DIR = os.path.join(REPO_ROOT, "code", "module1", "SASRec", "SASRec.pytorch", "python")

if MODULE6_EXPLAIN_DIR not in sys.path:
    sys.path.append(MODULE6_EXPLAIN_DIR)
if SASREC_PYTHON_DIR not in sys.path:
    sys.path.append(SASREC_PYTHON_DIR)

from artifact_locator import format_experiment_tag, module2_review_interest_candidates, module3_item_feature_candidates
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


def _rerank_for_user(
    user_id: int,
    item_ids: List[int],
    user_interest: str,
    item_feature_map: Dict[int, str],
    recommendation_score_map: Dict[int, Dict[int, float]],
    final_topk: int,
    lambda_base: float,
) -> Tuple[List[int], List[dict]]:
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
            "final_score": round(final_score, 6),
            "matched_terms": " ".join(matched_terms),
            "_sort_final": final_score,
            "_sort_base": base_score,
        })

    scored_rows.sort(key=lambda row: (-row["_sort_final"], -row["_sort_base"], row["orig_rank"], row["item_id"]))
    kept = scored_rows[: max(1, final_topk if final_topk > 0 else len(scored_rows))]
    for new_rank, row in enumerate(kept, start=1):
        row["new_rank"] = new_rank
    for row in kept:
        row.pop("_sort_final", None)
        row.pop("_sort_base", None)
    return [row["item_id"] for row in kept], kept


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


def _default_item_feature_paths(dataset: str, user_top_pct: str, recommended_item_topk: int) -> List[str]:
    base_dir = _resolve_module3_base(dataset)
    return [path for path in module3_item_feature_candidates(base_dir, user_top_pct, recommended_item_topk) if path]


def main() -> None:
    parser = argparse.ArgumentParser(description="Explanation-aware reranking for recommendation results.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--recommendation_file", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--recommendation_score_file", default="")
    parser.add_argument("--details_output_file", default="")
    parser.add_argument("--metrics_output_file", default="")
    parser.add_argument("--user_top_pct", type=str, default="1.0")
    parser.add_argument("--recommended_item_topk", type=int, default=10, help="The candidate depth already used to build module3 features.")
    parser.add_argument("--final_topk", type=int, default=10)
    parser.add_argument("--lambda_base", type=float, default=0.65)
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--max_item_feature_chars", type=int, default=1024)
    parser.add_argument("--user_interest_file", type=str, default="")
    parser.add_argument("--user_interest_files", type=str, nargs="*", default=[])
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", type=str, nargs="*", default=[])
    parser.add_argument("--limit_to_interest_users", action="store_true", default=False)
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
        item_feature_paths = _default_item_feature_paths(args.dataset, args.user_top_pct, args.recommended_item_topk)

    user_interest_map = _load_user_interest_map(user_interest_paths, args.max_user_interest_chars)
    item_feature_map = _merge_item_feature_maps(item_feature_paths, args.max_item_feature_chars)
    input_rec_map = _read_recommendation_map(args.recommendation_file)
    recommendation_score_map = _read_recommendation_score_map(args.recommendation_score_file)

    if args.limit_to_interest_users:
        allowed_users = set(user_interest_map)
        input_rec_map = {user_id: items for user_id, items in input_rec_map.items() if user_id in allowed_users}
        recommendation_score_map = {
            user_id: score_map
            for user_id, score_map in recommendation_score_map.items()
            if user_id in allowed_users
        }

    print(f"[Input] recommendation_file={args.recommendation_file}")
    print(f"[Input] recommendation_score_file={args.recommendation_score_file or 'N/A'}")
    print(f"[Input] user_interest_files={len(user_interest_paths)}, item_feature_files={len(item_feature_paths)}")
    print(f"[Input] user_interest_users={len(user_interest_map)}, item_feature_items={len(item_feature_map)}")
    print(f"[Config] limit_to_interest_users={args.limit_to_interest_users}")
    print(f"[Config] experiment_tag={format_experiment_tag(args.user_top_pct, args.recommended_item_topk)}, final_topk={args.final_topk}, lambda_base={args.lambda_base:.2f}")

    reranked_map: Dict[int, List[int]] = {}
    detail_rows: List[dict] = []
    matched_users = 0
    for user_id, item_ids in sorted(input_rec_map.items()):
        user_interest = user_interest_map.get(user_id, "")
        if user_interest:
            matched_users += 1
        reranked_items, rows = _rerank_for_user(
            user_id=user_id,
            item_ids=item_ids,
            user_interest=user_interest,
            item_feature_map=item_feature_map,
            recommendation_score_map=recommendation_score_map,
            final_topk=args.final_topk,
            lambda_base=args.lambda_base,
        )
        reranked_map[user_id] = reranked_items
        detail_rows.extend(rows)

    _write_recommendation_map(args.output_file, reranked_map)
    print(f"[Output] reranked recommendation saved to {args.output_file}")
    print(f"[Coverage] users_in_input={len(input_rec_map)}, users_with_interest={matched_users}")

    if args.details_output_file:
        _ensure_parent_dir(args.details_output_file)
        with open(args.details_output_file, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "user_id", "item_id", "orig_rank", "new_rank", "raw_rec_score",
                    "base_score", "evidence_score", "final_score", "matched_terms",
                ],
            )
            writer.writeheader()
            writer.writerows(detail_rows)
        print(f"[Output] rerank detail saved to {args.details_output_file}")

    eval_topk = max(1, args.final_topk)
    before_metrics = _evaluate_rank_metrics(args.dataset, {k: v[:eval_topk] for k, v in input_rec_map.items()}, eval_topk)
    after_metrics = _evaluate_rank_metrics(args.dataset, reranked_map, eval_topk)
    metrics = {
        "dataset": args.dataset,
        "evaluation_topk": eval_topk,
        "sampled_ranking_note": "Metrics are computed on the current recommendation list against the SASRec held-out test item under the existing sampled-ranking pipeline.",
        "before": before_metrics,
        "after": after_metrics,
    }
    print(
        "[Metric] "
        f"before HR@{eval_topk}={before_metrics['hr']:.4f}, NDCG@{eval_topk}={before_metrics['ndcg']:.4f}, MRR@{eval_topk}={before_metrics['mrr']:.4f}; "
        f"after HR@{eval_topk}={after_metrics['hr']:.4f}, NDCG@{eval_topk}={after_metrics['ndcg']:.4f}, MRR@{eval_topk}={after_metrics['mrr']:.4f}"
    )

    if args.metrics_output_file:
        _ensure_parent_dir(args.metrics_output_file)
        with open(args.metrics_output_file, "w", encoding="utf-8") as f:
            json.dump(metrics, f, ensure_ascii=False, indent=2)
        print(f"[Output] metric summary saved to {args.metrics_output_file}")


if __name__ == "__main__":
    main()
