import argparse
import json
import math
import os
import sys
from typing import Dict, Iterable, List

import matplotlib.pyplot as plt


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.normpath(os.path.join(SCRIPT_DIR, "..", ".."))
SASREC_PYTHON_DIR = os.path.join(REPO_ROOT, "code", "module1", "SASRec", "SASRec.pytorch", "python")
MODULE2_DIR = os.path.join(REPO_ROOT, "code", "module2")

if SASREC_PYTHON_DIR not in sys.path:
    sys.path.append(SASREC_PYTHON_DIR)
if MODULE2_DIR not in sys.path:
    sys.path.append(MODULE2_DIR)


def _read_recommendation_map(path: str) -> Dict[int, List[int]]:
    rec_map: Dict[int, List[int]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            try:
                user_text, items_text = line.split("\t", 1)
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


def _load_csv_rows(path: str) -> Iterable[dict]:
    import csv

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def _filter_rec_map(rec_map: Dict[int, List[int]], allowed_users: set[int]) -> Dict[int, List[int]]:
    if not allowed_users:
        return dict(rec_map)
    return {user_id: items for user_id, items in rec_map.items() if user_id in allowed_users}


def _load_user_ids_from_recommendation(path: str) -> set[int]:
    return set(_read_recommendation_map(path).keys())


def _evaluate_rank_metrics(dataset_name: str, rec_map: Dict[int, List[int]], topk: int) -> dict:
    from utils import data_partition

    old_cwd = os.getcwd()
    try:
        os.chdir(SASREC_PYTHON_DIR)
        _, _, test, _, _ = data_partition(dataset_name)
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


def _load_metric(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_metric(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot Direct-5 / Recall50-Base5 / Recall50-Rerank5 comparisons.")
    parser.add_argument("--dataset", default="Office_Products")
    parser.add_argument("--user_top_pct", default="0.1")
    parser.add_argument("--final_topk", type=int, default=5)
    parser.add_argument(
        "--direct_file",
        default="code/module1/SASRec/SASRec.pytorch/python/Office_Products_top5.txt",
        help="Direct top-k recommendation file.",
    )
    parser.add_argument(
        "--recall50_file",
        default="code/module1/SASRec/SASRec.pytorch/python/Office_Products_top50.txt",
        help="Recall-50 recommendation file.",
    )
    parser.add_argument(
        "--rerank_metrics_file",
        default="code/module1/output/Office_Products/rerank/Office_Products_evidence_top50_to_5_llm_scorefix_top5_metrics_good.json",
        help="Rerank metric json whose after-metrics represent Recall50-Rerank5.",
    )
    parser.add_argument(
        "--direct_metrics_output",
        default="code/module1/output/Office_Products/rerank/analysis/direct_top5_metrics.json",
        help="Where to save computed Direct-5 metrics.",
    )
    parser.add_argument(
        "--output",
        default="code/module1/output/Office_Products/rerank/analysis/main_compare_direct_base_rerank.png",
        help="Output image path.",
    )
    parser.add_argument(
        "--title",
        default="Direct-5 vs Recall50-Base5 vs Recall50-Rerank5",
        help="Figure title.",
    )
    parser.add_argument(
        "--limit_to_interest_users",
        action="store_true",
        default=True,
        help="Filter Direct-5 and Recall50-Base5 to the same interested-user subset as rerank.",
    )
    args = parser.parse_args()

    direct_rec_map = _read_recommendation_map(args.direct_file)
    recall50_rec_map = _read_recommendation_map(args.recall50_file)
    rerank_metric = _load_metric(args.rerank_metrics_file)

    rerank_txt_path = args.rerank_metrics_file.replace("_metrics", "").rsplit(".", 1)[0] + ".txt"
    allowed_users = _load_user_ids_from_recommendation(rerank_txt_path) if args.limit_to_interest_users else set()
    direct_rec_map = _filter_rec_map(direct_rec_map, allowed_users)
    recall50_rec_map = _filter_rec_map(recall50_rec_map, allowed_users)

    direct_metrics = _evaluate_rank_metrics(args.dataset, direct_rec_map, args.final_topk)
    recall50_base_metrics = _evaluate_rank_metrics(
        args.dataset,
        {user_id: items[: args.final_topk] for user_id, items in recall50_rec_map.items()},
        args.final_topk,
    )
    recall50_rerank_metrics = rerank_metric["after"]

    direct_payload = {
        "dataset": args.dataset,
        "evaluation_topk": args.final_topk,
        "note": "Computed from the direct top-k recommendation file and filtered to the exact same user set as the rerank output."
        if args.limit_to_interest_users
        else "Computed from the direct top-k recommendation file.",
        "metrics": direct_metrics,
    }
    _save_metric(os.path.abspath(args.direct_metrics_output), direct_payload)

    groups = [
        ("Direct-5", direct_metrics),
        ("Recall50-Base5", recall50_base_metrics),
        ("Recall50-Rerank5", recall50_rerank_metrics),
    ]

    labels = [name for name, _ in groups]
    metric_names = [("hr", "HR"), ("ndcg", "NDCG"), ("mrr", "MRR")]
    colors = ["#6C8EAD", "#E4B363", "#C75C5C"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, (metric_key, metric_label) in zip(axes, metric_names):
        values = [float(metrics[metric_key]) for _, metrics in groups]
        bars = ax.bar(labels, values, color=colors, width=0.62)
        ax.set_title(metric_label)
        ax.set_ylim(0, max(values) * 1.25 if values else 1)
        ax.grid(axis="y", linestyle="--", alpha=0.25)
        ax.tick_params(axis="x", rotation=18)
        for rect, value in zip(bars, values):
            ax.text(
                rect.get_x() + rect.get_width() / 2,
                value + 0.005,
                f"{value:.3f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    fig.suptitle(args.title, fontsize=14)
    fig.tight_layout()

    output_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fig.savefig(output_path, dpi=220, bbox_inches="tight")
    print(f"[Output] saved plot to {output_path}")
    print(f"[Output] saved direct metrics to {os.path.abspath(args.direct_metrics_output)}")


if __name__ == "__main__":
    main()
