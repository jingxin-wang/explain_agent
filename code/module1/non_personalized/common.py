import json
import math
import os
import random
from collections import defaultdict
from typing import Dict, List, Sequence, Tuple


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def dump_summary(path: str, payload: dict) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        ensure_dir(parent)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def load_interactions_from_txt(path: str) -> Tuple[Dict[int, List[int]], int, int]:
    user_history: Dict[int, List[int]] = defaultdict(list)
    usernum = 0
    itemnum = 0
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            user_text, item_text = line.split()
            user_id = int(user_text)
            item_id = int(item_text)
            user_history[user_id].append(item_id)
            usernum = max(usernum, user_id)
            itemnum = max(itemnum, item_id)
    return user_history, usernum, itemnum


def load_sample_file(path: str) -> Dict[int, List[int]]:
    sample_map: Dict[int, List[int]] = {}
    if not path:
        return sample_map
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split()
            user_id = int(parts[0])
            sample_map[user_id] = [int(item_id) for item_id in parts[1:]]
    return sample_map


def data_partition_from_txt(path: str):
    user_history, usernum, itemnum = load_interactions_from_txt(path)
    user_train: Dict[int, List[int]] = {}
    user_valid: Dict[int, List[int]] = {}
    user_test: Dict[int, List[int]] = {}
    observed_items: Dict[int, set[int]] = {}

    for user_id in range(1, usernum + 1):
        items = list(user_history.get(user_id, []))
        observed_items[user_id] = set(items)
        if len(items) < 3:
            user_train[user_id] = items
            user_valid[user_id] = []
            user_test[user_id] = []
            continue
        user_train[user_id] = items[:-2]
        user_valid[user_id] = [items[-2]]
        user_test[user_id] = [items[-1]]
    return [user_train, user_valid, user_test, usernum, itemnum], observed_items


def sample_unseen_items(
    rng: random.Random,
    itemnum: int,
    rated_items: set[int],
    count: int,
) -> List[int]:
    if count <= 0:
        return []
    max_available = max(0, itemnum - len(rated_items))
    if max_available <= 0:
        return []
    target = min(count, max_available)
    sampled = set()
    while len(sampled) < target:
        item_id = int(rng.randint(1, itemnum))
        if item_id not in rated_items and item_id not in sampled:
            sampled.add(item_id)
        if len(sampled) >= target:
            break
    return sorted(sampled)


def build_candidates(
    user_id: int,
    holdout: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    sample_map: Dict[int, List[int]],
    num_eval_negatives: int,
    rng: random.Random,
) -> List[int]:
    candidates: List[int] = []
    if holdout.get(user_id):
        candidates.append(int(holdout[user_id][0]))
    rated_items = set(observed_items[user_id])
    if sample_map and user_id in sample_map:
        negatives = [item for item in sample_map[user_id] if item not in rated_items]
    else:
        negatives = sample_unseen_items(
            rng=rng,
            itemnum=itemnum,
            rated_items=rated_items,
            count=num_eval_negatives,
        )
    for item_id in negatives:
        if item_id not in candidates:
            candidates.append(item_id)
    return candidates


def compute_item_popularity(user_train: Dict[int, List[int]], itemnum: int) -> List[float]:
    popularity = [0.0] * (itemnum + 1)
    for items in user_train.values():
        for item_id in items:
            popularity[item_id] += 1.0
    return popularity


def score_candidates(
    rec_model: str,
    candidates: Sequence[int],
    popularity: List[float],
    rng: random.Random,
) -> List[float]:
    if rec_model == "popularity":
        scores = [float(popularity[item_id]) + float(item_id) * 1e-9 for item_id in candidates]
        return scores
    if rec_model == "random":
        return [rng.random() for _ in candidates]
    raise ValueError(f"unsupported non-personalized model: {rec_model}")


def evaluate_holdout_detailed(
    rec_model: str,
    user_train: Dict[int, List[int]],
    holdout: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    sample_map: Dict[int, List[int]],
    num_eval_negatives: int,
    popularity: List[float],
    seed: int,
    topk: int = 10,
) -> Dict[str, float]:
    hr_at_1 = 0.0
    hr_at_5 = 0.0
    hr_at_10 = 0.0
    ndcg_at_5 = 0.0
    ndcg_at_10 = 0.0
    mrr_at_10 = 0.0
    valid_users = 0

    for user_id in range(1, len(observed_items) + 1):
        if not user_train.get(user_id) or not holdout.get(user_id):
            continue
        rng = random.Random(seed + user_id)
        pos_item = int(holdout[user_id][0])
        candidates = build_candidates(
            user_id=user_id,
            holdout=holdout,
            observed_items=observed_items,
            itemnum=itemnum,
            sample_map=sample_map,
            num_eval_negatives=num_eval_negatives,
            rng=rng,
        )
        if not candidates:
            continue
        scores = score_candidates(rec_model, candidates, popularity, rng)
        ranked_pairs = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
        ranked_items = [item_id for item_id, _ in ranked_pairs[:topk]]
        valid_users += 1
        if pos_item in ranked_items:
            rank = ranked_items.index(pos_item)
            if rank < 1:
                hr_at_1 += 1.0
            if rank < 5:
                hr_at_5 += 1.0
                ndcg_at_5 += 1.0 / math.log2(rank + 2.0)
            if rank < 10:
                hr_at_10 += 1.0
                ndcg_at_10 += 1.0 / math.log2(rank + 2.0)
                mrr_at_10 += 1.0 / (rank + 1.0)

    if valid_users == 0:
        return {
            "users": 0,
            "hr@1": 0.0,
            "hr@5": 0.0,
            "hr@10": 0.0,
            "ndcg@5": 0.0,
            "ndcg@10": 0.0,
            "mrr@10": 0.0,
        }
    return {
        "users": valid_users,
        "hr@1": hr_at_1 / valid_users,
        "hr@5": hr_at_5 / valid_users,
        "hr@10": hr_at_10 / valid_users,
        "ndcg@5": ndcg_at_5 / valid_users,
        "ndcg@10": ndcg_at_10 / valid_users,
        "mrr@10": mrr_at_10 / valid_users,
    }


def generate_recommendations(
    rec_model: str,
    user_train: Dict[int, List[int]],
    holdout: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    sample_map: Dict[int, List[int]],
    num_sampled_negatives: int,
    popularity: List[float],
    topk: int,
    seed: int,
) -> Tuple[Dict[int, List[int]], Dict[int, List[Tuple[int, float]]]]:
    recommendations: Dict[int, List[int]] = {}
    scored_rows: Dict[int, List[Tuple[int, float]]] = {}
    for user_id in range(1, len(observed_items) + 1):
        if not user_train.get(user_id):
            continue
        rng = random.Random(seed + user_id)
        candidates = build_candidates(
            user_id=user_id,
            holdout=holdout,
            observed_items=observed_items,
            itemnum=itemnum,
            sample_map=sample_map,
            num_eval_negatives=num_sampled_negatives,
            rng=rng,
        )
        if not candidates:
            continue
        scores = score_candidates(rec_model, candidates, popularity, rng)
        ranked_pairs = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
        top_pairs = [(int(item_id), float(score)) for item_id, score in ranked_pairs[:topk]]
        recommendations[user_id] = [item_id for item_id, _ in top_pairs]
        scored_rows[user_id] = top_pairs
    return recommendations, scored_rows


def save_recommendations(path: str, recommendations: Dict[int, List[int]]) -> None:
    parent = os.path.dirname(path)
    if parent:
        ensure_dir(parent)
    with open(path, "w", encoding="utf-8") as f:
        for user_id in sorted(recommendations):
            items = recommendations[user_id]
            if items:
                f.write(f"{user_id}\t{' '.join(map(str, items))}\n")


def save_scores_csv(path: str, scored_rows: Dict[int, List[Tuple[int, float]]]) -> None:
    parent = os.path.dirname(path)
    if parent:
        ensure_dir(parent)
    with open(path, "w", encoding="utf-8") as f:
        f.write("user_id,item_id,score,rank\n")
        for user_id in sorted(scored_rows):
            for rank, (item_id, score) in enumerate(scored_rows[user_id], start=1):
                f.write(f"{user_id},{item_id},{score},{rank}\n")
