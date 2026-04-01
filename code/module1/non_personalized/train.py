import argparse
import os

from common import (
    compute_item_popularity,
    data_partition_from_txt,
    dump_summary,
    evaluate_holdout_detailed,
    load_sample_file,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a non-personalized baseline with module1's sampled protocol.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--rec_model", required=True, choices=["random", "popularity"])
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--summary_file", required=True)
    parser.add_argument("--eval_results_file", required=True)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def write_eval_results(path: str, metrics: dict, prefix: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for key in ("hr@1", "hr@5", "hr@10", "ndcg@5", "ndcg@10", "mrr@10"):
            f.write(f"{prefix}_{key} = {metrics.get(key, 0.0)}\n")
        f.write(f"{prefix}_users = {metrics.get('users', 0)}\n")


def main() -> None:
    args = parse_args()
    dataset, observed_items = data_partition_from_txt(args.input_txt)
    sample_map = load_sample_file(args.sample_file)
    user_train, user_valid, user_test, _, itemnum = dataset
    popularity = compute_item_popularity(user_train, itemnum)

    valid_metrics = evaluate_holdout_detailed(
        rec_model=args.rec_model,
        user_train=user_train,
        holdout=user_valid,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        popularity=popularity,
        seed=args.seed,
        topk=args.eval_topk,
    )
    test_metrics = evaluate_holdout_detailed(
        rec_model=args.rec_model,
        user_train=user_train,
        holdout=user_test,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        popularity=popularity,
        seed=args.seed + 100000,
        topk=args.eval_topk,
    )

    write_eval_results(args.eval_results_file, valid_metrics, "valid")
    with open(args.eval_results_file, "a", encoding="utf-8") as f:
        for key in ("hr@1", "hr@5", "hr@10", "ndcg@5", "ndcg@10", "mrr@10"):
            f.write(f"test_{key} = {test_metrics.get(key, 0.0)}\n")
        f.write(f"test_users = {test_metrics.get('users', 0)}\n")

    summary = {
        "dataset": args.dataset,
        "rec_model": args.rec_model,
        "input_txt": os.path.abspath(args.input_txt),
        "sample_file": os.path.abspath(args.sample_file),
        "eval_results_file": os.path.abspath(args.eval_results_file),
        "eval_topk": args.eval_topk,
        "num_eval_negatives": args.num_eval_negatives,
        "seed": args.seed,
        "valid_metrics": {
            "hr@1": float(valid_metrics.get("hr@1", 0.0)),
            "hr@5": float(valid_metrics.get("hr@5", 0.0)),
            "hr@10": float(valid_metrics.get("hr@10", 0.0)),
            "ndcg@5": float(valid_metrics.get("ndcg@5", 0.0)),
            "ndcg@10": float(valid_metrics.get("ndcg@10", 0.0)),
            "mrr": float(valid_metrics.get("mrr@10", 0.0)),
            "users": int(valid_metrics.get("users", 0)),
        },
        "test_metrics": {
            "hr@1": float(test_metrics.get("hr@1", 0.0)),
            "hr@5": float(test_metrics.get("hr@5", 0.0)),
            "hr@10": float(test_metrics.get("hr@10", 0.0)),
            "ndcg@5": float(test_metrics.get("ndcg@5", 0.0)),
            "ndcg@10": float(test_metrics.get("ndcg@10", 0.0)),
            "mrr": float(test_metrics.get("mrr@10", 0.0)),
            "users": int(test_metrics.get("users", 0)),
        },
        "final_test_metrics": {
            "hr@1": float(test_metrics.get("hr@1", 0.0)),
            "hr@5": float(test_metrics.get("hr@5", 0.0)),
            "hr@10": float(test_metrics.get("hr@10", 0.0)),
            "ndcg@5": float(test_metrics.get("ndcg@5", 0.0)),
            "ndcg@10": float(test_metrics.get("ndcg@10", 0.0)),
            "mrr": float(test_metrics.get("mrr@10", 0.0)),
            "users": int(test_metrics.get("users", 0)),
        },
        "ranking_metrics_raw": {
            "valid": valid_metrics,
            "test": test_metrics,
        },
    }
    dump_summary(args.summary_file, summary)
    print(
        f"[{args.rec_model}-eval] "
        f"HR@1={summary['test_metrics']['hr@1']:.4f}, "
        f"HR@5={summary['test_metrics']['hr@5']:.4f}, "
        f"HR@10={summary['test_metrics']['hr@10']:.4f}, "
        f"NDCG@5={summary['test_metrics']['ndcg@5']:.4f}, "
        f"NDCG@10={summary['test_metrics']['ndcg@10']:.4f}, "
        f"MRR={summary['test_metrics']['mrr']:.4f}"
    )
    print(f"[{args.rec_model}-summary] summary saved to {os.path.abspath(args.summary_file)}")


if __name__ == "__main__":
    main()
