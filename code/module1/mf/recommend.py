import argparse
import json
import os
from typing import Dict, List

import numpy as np
from tqdm import tqdm

from common import data_partition_from_txt, sample_unseen_items, score_items


def load_checkpoint(path: str):
    data = np.load(path, allow_pickle=False)
    meta = {}
    meta_raw = data.get("meta")
    if meta_raw is not None:
        try:
            meta = json.loads(str(meta_raw))
        except Exception:
            meta = {}
    return data["user_factors"], data["item_factors"], data["item_bias"], meta


def build_candidates(
    user_id: int,
    user_test: Dict[int, List[int]],
    observed_items: Dict[int, set[int]],
    itemnum: int,
    rng: np.random.Generator,
    candidate_mode: str,
    num_sampled_negatives: int,
) -> List[int]:
    if candidate_mode == "full":
        return [item_id for item_id in range(1, itemnum + 1) if item_id not in observed_items[user_id]]

    candidates: List[int] = []
    if user_test.get(user_id):
        candidates.append(int(user_test[user_id][0]))
    rated_items = set(observed_items[user_id])
    negatives = sample_unseen_items(
        rng=rng,
        itemnum=itemnum,
        rated_items=rated_items,
        count=num_sampled_negatives,
    )
    for item_id in negatives:
        if item_id not in candidates:
            candidates.append(item_id)
    return candidates


def generate_recommendations(args: argparse.Namespace) -> Dict[int, List[int]]:
    dataset, observed_items = data_partition_from_txt(args.input_txt)
    user_train, _, user_test, usernum, itemnum = dataset
    user_factors, item_factors, item_bias, meta = load_checkpoint(args.state_dict_path)
    if user_factors.shape[0] <= usernum or item_factors.shape[0] <= itemnum:
        raise ValueError(
            "Checkpoint dimensions do not match the current dataset: "
            f"user_factors={user_factors.shape}, item_factors={item_factors.shape}, "
            f"usernum={usernum}, itemnum={itemnum}"
        )
    if meta:
        print(f"[mf-recommend] checkpoint_meta={meta}")

    rng = np.random.default_rng(args.seed)
    recommendations: Dict[int, List[int]] = {}
    for user_id in tqdm(range(1, usernum + 1), desc="mf_recommend", unit="user"):
        if not user_train.get(user_id):
            continue
        candidates = build_candidates(
            user_id=user_id,
            user_test=user_test,
            observed_items=observed_items,
            itemnum=itemnum,
            rng=rng,
            candidate_mode=args.candidate_mode,
            num_sampled_negatives=args.num_sampled_negatives,
        )
        if not candidates:
            continue
        scores = score_items(user_factors, item_factors, item_bias, user_id, candidates)
        order = np.argsort(-scores)
        top_items = [int(candidates[idx]) for idx in order[:args.topk]]
        recommendations[user_id] = top_items
    return recommendations


def save_recommendations(path: str, recommendations: Dict[int, List[int]]) -> None:
    parent_dir = os.path.dirname(path)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for user_id in sorted(recommendations):
            items = recommendations[user_id]
            if not items:
                continue
            f.write(f"{user_id}\t{' '.join(map(str, items))}\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate recommendations with a trained MF checkpoint.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--state_dict_path", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--candidate_mode", choices=["sampled", "full"], default="sampled")
    parser.add_argument("--num_sampled_negatives", type=int, default=200)
    return parser.parse_args()


if __name__ == "__main__":
    cli_args = parse_args()
    save_recommendations(cli_args.output_file, generate_recommendations(cli_args))
    print(f"[mf-recommend] recommendation results saved to {cli_args.output_file}")
