import math
from collections import defaultdict
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np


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
            if user_id > usernum:
                usernum = user_id
            if item_id > itemnum:
                itemnum = item_id
    return user_history, usernum, itemnum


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


def sigmoid_neg(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -50.0, 50.0)
    return 1.0 / (1.0 + np.exp(clipped))


def score_items(
    user_factors: np.ndarray,
    item_factors: np.ndarray,
    item_bias: np.ndarray,
    user_id: int,
    item_ids: Sequence[int],
) -> np.ndarray:
    item_array = np.asarray(item_ids, dtype=np.int64)
    user_vec = user_factors[user_id]
    return item_bias[item_array] + item_factors[item_array] @ user_vec


def sample_unseen_items(
    rng: np.random.Generator,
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
    max_attempts = max(1000, target * 20)
    attempts = 0
    while len(sampled) < target and attempts < max_attempts:
        item_id = int(rng.integers(1, itemnum + 1))
        if item_id not in rated_items and item_id not in sampled:
            sampled.add(item_id)
        attempts += 1
    if len(sampled) < target:
        for item_id in range(1, itemnum + 1):
            if item_id in rated_items or item_id in sampled:
                continue
            sampled.add(item_id)
            if len(sampled) >= target:
                break
    return sorted(sampled)


def evaluate_holdout(
    user_factors: np.ndarray,
    item_factors: np.ndarray,
    item_bias: np.ndarray,
    user_train: Dict[int, List[int]],
    holdout: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    rng: np.random.Generator,
    topk: int = 10,
    num_eval_negatives: int = 100,
) -> Tuple[float, float, int]:
    ndcg = 0.0
    hr = 0.0
    valid_users = 0

    for user_id in range(1, len(observed_items) + 1):
        if not user_train.get(user_id) or not holdout.get(user_id):
            continue

        pos_item = int(holdout[user_id][0])
        rated_items = set(observed_items[user_id])
        rated_items.discard(pos_item)
        negatives = sample_unseen_items(
            rng=rng,
            itemnum=itemnum,
            rated_items=rated_items,
            count=num_eval_negatives,
        )
        candidates = [pos_item] + negatives
        scores = score_items(user_factors, item_factors, item_bias, user_id, candidates)
        ranked_idx = np.argsort(-scores)
        ranked_items = [candidates[idx] for idx in ranked_idx[:topk]]
        valid_users += 1
        if pos_item in ranked_items:
            rank = ranked_items.index(pos_item)
            hr += 1.0
            ndcg += 1.0 / math.log2(rank + 2.0)

    if valid_users == 0:
        return 0.0, 0.0, 0
    return ndcg / valid_users, hr / valid_users, valid_users


def batch_iterator(values: np.ndarray, batch_size: int) -> Iterable[np.ndarray]:
    total = int(values.shape[0])
    for start in range(0, total, batch_size):
        yield values[start:start + batch_size]
