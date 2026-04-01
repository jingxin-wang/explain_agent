import json
import os
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


REPO_ROOT = Path(__file__).resolve().parents[3]
BERT4REC_ROOT = (
    REPO_ROOT
    / "comparison"
    / "recommendation_accuracy_baselines"
    / "traditional_recommendation"
    / "BERT4Rec"
)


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


def data_partition_from_txt(path: str):
    user_history, usernum, itemnum = load_interactions_from_txt(path)
    user_train: Dict[int, List[int]] = {}
    user_valid: Dict[int, List[int]] = {}
    user_test: Dict[int, List[int]] = {}

    for user_id in range(1, usernum + 1):
        items = list(user_history.get(user_id, []))
        if len(items) < 3:
            user_train[user_id] = items
            user_valid[user_id] = []
            user_test[user_id] = []
            continue
        user_train[user_id] = items[:-2]
        user_valid[user_id] = [items[-2]]
        user_test[user_id] = [items[-1]]

    return [user_train, user_valid, user_test, usernum, itemnum]


def load_sample_map(path: str) -> Dict[int, List[int]]:
    sample_map: Dict[int, List[int]] = {}
    if not path:
        return sample_map
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split()
            sample_map[int(parts[0])] = [int(item_id) for item_id in parts[1:]]
    return sample_map


def dump_summary(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)


def parse_eval_results(path: str) -> dict:
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    metrics: dict = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("{") or line.startswith("}"):
                continue
            if "=" not in line:
                continue
            key, value = [part.strip() for part in line.split("=", 1)]
            try:
                parsed_value = float(value)
            except ValueError:
                parsed_value = value
            metrics[key] = parsed_value
    return metrics


def parse_checkpoint_step(checkpoint_path: str) -> int | None:
    if not os.path.exists(checkpoint_path):
        return None
    with open(checkpoint_path, "r", encoding="utf-8") as f:
        content = f.read()
    match = re.search(r'model_checkpoint_path:\s+"model\.ckpt-(\d+)"', content)
    if not match:
        return None
    return int(match.group(1))
