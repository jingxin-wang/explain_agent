import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[3]
GRU4REC_ROOT = (
    REPO_ROOT
    / "comparison"
    / "recommendation_accuracy_baselines"
    / "traditional_recommendation"
    / "GRU4Rec"
)


def dump_summary(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)


def load_tabular_interactions(path: str) -> pd.DataFrame:
    return pd.read_csv(
        path,
        sep="\t",
        dtype={"SessionId": "int32", "ItemId": "int32", "Time": "int32"},
    )


def load_sample_map(path: str) -> Dict[int, List[int]]:
    sample_map: Dict[int, List[int]] = {}
    if not path or not os.path.exists(path):
        return sample_map
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split()
            sample_map[int(parts[0])] = [int(item_id) for item_id in parts[1:]]
    return sample_map


def load_test_contexts(path: str) -> List[Tuple[int, int, int]]:
    df = load_tabular_interactions(path).sort_values(["SessionId", "Time", "ItemId"])
    grouped = defaultdict(list)
    for row in df.itertuples(index=False):
        grouped[int(row.SessionId)].append(int(row.ItemId))

    rows: List[Tuple[int, int, int]] = []
    for session_id in sorted(grouped):
        items = grouped[session_id]
        if len(items) < 2:
            continue
        rows.append((session_id, items[-2], items[-1]))
    return rows
