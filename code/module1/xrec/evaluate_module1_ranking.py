import argparse
import pickle
import sys
from pathlib import Path
from typing import List

import numpy as np
import torch


CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[2]
TRAD_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation"
if str(TRAD_ROOT) not in sys.path:
    sys.path.insert(0, str(TRAD_ROOT))

from module1_eval_utils import build_summary, evaluate_holdout, load_non_personalized_common, write_eval_results, write_recommendations, write_scores_csv, write_summary  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate XRec encoder embeddings with module1 leave-one-out ranking.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--dataset_dir", required=True)
    parser.add_argument("--checkpoint_path", default="")
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="cpu")
    return parser.parse_args()


def load_embeddings(dataset_dir: Path) -> tuple[np.ndarray, np.ndarray]:
    with (dataset_dir / "user_emb.pkl").open("rb") as f:
        user_emb = pickle.load(f)
    with (dataset_dir / "item_emb.pkl").open("rb") as f:
        item_emb = pickle.load(f)

    if isinstance(user_emb, torch.Tensor):
        user_emb = user_emb.detach().cpu().numpy()
    else:
        user_emb = np.asarray(user_emb)
    if isinstance(item_emb, torch.Tensor):
        item_emb = item_emb.detach().cpu().numpy()
    else:
        item_emb = np.asarray(item_emb)
    return user_emb.astype(np.float32), item_emb.astype(np.float32)


def make_score_fn(user_emb: np.ndarray, item_emb: np.ndarray):
    def score_fn(user_id: int, candidates: List[int]) -> List[float]:
        user_idx = user_id - 1
        if user_idx < 0 or user_idx >= user_emb.shape[0]:
            raise IndexError(f"user_id out of range for XRec embeddings: {user_id}")
        item_indices = np.asarray([item_id - 1 for item_id in candidates], dtype=np.int64)
        if item_indices.size == 0:
            return []
        if np.any(item_indices < 0) or np.any(item_indices >= item_emb.shape[0]):
            raise IndexError("candidate item id out of range for XRec embeddings")
        scores = item_emb[item_indices] @ user_emb[user_idx]
        return scores.astype(np.float64).tolist()

    return score_fn


def main() -> None:
    args = parse_args()
    dataset_dir = Path(args.dataset_dir).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    common = load_non_personalized_common(ROOT_DIR)
    dataset, observed_items = common.data_partition_from_txt(args.input_txt)
    sample_map = common.load_sample_file(args.sample_file)
    user_train, user_valid, user_test, _, itemnum = dataset

    user_emb, item_emb = load_embeddings(dataset_dir)
    score_fn = make_score_fn(user_emb, item_emb)

    valid_metrics, _, _ = evaluate_holdout(
        common=common,
        score_fn=score_fn,
        user_train=user_train,
        holdout=user_valid,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        topk=args.eval_topk,
    )
    test_metrics, test_recommendations, test_scored_rows = evaluate_holdout(
        common=common,
        score_fn=score_fn,
        user_train=user_train,
        holdout=user_test,
        observed_items=observed_items,
        itemnum=itemnum,
        sample_map=sample_map,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        topk=args.eval_topk,
    )

    eval_results_file = output_dir / "eval_results.txt"
    summary_file = output_dir / "training_summary.json"
    topk_file = output_dir / f"top{args.eval_topk}.txt"
    score_file = output_dir / f"top{args.eval_topk}_scores.csv"

    write_eval_results(eval_results_file, valid_metrics, test_metrics)
    write_recommendations(topk_file, test_recommendations)
    write_scores_csv(score_file, test_scored_rows)

    model_path = Path(args.checkpoint_path).resolve() if args.checkpoint_path else (dataset_dir / "user_emb.pkl").resolve()
    summary = build_summary(
        dataset=args.dataset,
        rec_model="xrec",
        input_txt=Path(args.input_txt).resolve(),
        sample_file=Path(args.sample_file).resolve(),
        eval_results_file=eval_results_file,
        eval_topk=args.eval_topk,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        model_path=model_path,
        valid_metrics=valid_metrics,
        test_metrics=test_metrics,
    )
    summary["xrec_dataset_dir"] = str(dataset_dir)
    summary["embedding_shapes"] = {
        "user_emb": list(user_emb.shape),
        "item_emb": list(item_emb.shape),
    }
    write_summary(summary_file, summary)
    print(
        f"[xrec-eval] HR@10={test_metrics['hr@10']:.4f} "
        f"NDCG@10={test_metrics['ndcg@10']:.4f} "
        f"MRR={test_metrics['mrr@10']:.4f}"
    )
    print(f"[xrec-eval] summary saved to {summary_file}")


if __name__ == "__main__":
    main()
