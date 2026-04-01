import argparse
import os

from common import dump_summary, parse_checkpoint_step, parse_eval_results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a module1-style training summary from BERT4Rec eval outputs.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--checkpoint_dir", required=True)
    parser.add_argument("--summary_file", required=True)
    parser.add_argument("--eval_results_file", default="")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    eval_results_file = args.eval_results_file or os.path.join(args.checkpoint_dir, "eval_results.txt")
    metrics_raw = parse_eval_results(eval_results_file)
    ranking_metrics_raw = dict(metrics_raw)
    if "ap" in ranking_metrics_raw and "mrr" not in ranking_metrics_raw:
        # In this single-target next-item setup, the legacy "ap" field is
        # effectively reciprocal rank averaged across users.
        ranking_metrics_raw["mrr"] = float(ranking_metrics_raw["ap"])
    metrics = {
        "hr@1": float(metrics_raw.get("hit@1", 0.0)),
        "hr@5": float(metrics_raw.get("hit@5", 0.0)),
        "hr@10": float(metrics_raw.get("hit@10", 0.0)),
        "ndcg@5": float(metrics_raw.get("ndcg@5", 0.0)),
        "ndcg@10": float(metrics_raw.get("ndcg@10", 0.0)),
        "mrr": float(metrics_raw.get("ap", 0.0)),
        "users": int(float(metrics_raw.get("valid_user", 0.0))),
    }
    summary = {
        "dataset": args.dataset,
        "rec_model": "bert4rec",
        "checkpoint_dir": os.path.abspath(args.checkpoint_dir),
        "global_step": int(float(metrics_raw.get("global_step", 0.0))),
        "latest_checkpoint_step": parse_checkpoint_step(os.path.join(args.checkpoint_dir, "checkpoint")),
        "eval_results_file": os.path.abspath(eval_results_file),
        "test_metrics": metrics,
        "final_test_metrics": metrics,
        "ranking_metrics_raw": ranking_metrics_raw,
    }
    dump_summary(args.summary_file, summary)
    print(f"[bert4rec-summary] summary saved to {os.path.abspath(args.summary_file)}")


if __name__ == "__main__":
    main()
