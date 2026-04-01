import argparse
import os
import sys
import time

import numpy as np

from common import GRU4REC_ROOT, dump_summary, load_tabular_interactions

if os.environ.get("GRU4REC_DISABLE_CUSTOM_OPT") == "1" and "GRU4REC_DISABLE_CUSTOM_OP" not in os.environ:
    os.environ["GRU4REC_DISABLE_CUSTOM_OP"] = "1"

if str(GRU4REC_ROOT) not in sys.path:
    sys.path.insert(0, str(GRU4REC_ROOT))

import evaluation  # noqa: E402
from gru4rec import GRU4Rec  # noqa: E402


def parse_bool(text: str) -> bool:
    return str(text).lower() in {"1", "true", "yes", "y", "on"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train GRU4Rec through module1 and export a unified summary.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--train_file", required=True)
    parser.add_argument("--test_file", required=True)
    parser.add_argument("--model_path", required=True)
    parser.add_argument("--summary_file", required=True)
    parser.add_argument("--eval_results_file", default="")
    parser.add_argument("--hidden_units", type=int, default=64)
    parser.add_argument("--num_epochs", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=128)
    parser.add_argument("--learning_rate", type=float, default=0.05)
    parser.add_argument("--dropout_p_embed", type=float, default=0.2)
    parser.add_argument("--dropout_p_hidden", type=float, default=0.0)
    parser.add_argument("--momentum", type=float, default=0.0)
    parser.add_argument("--n_sample", type=int, default=2048)
    parser.add_argument("--sample_alpha", type=float, default=0.5)
    parser.add_argument("--bpreg", type=float, default=0.0)
    parser.add_argument("--logq", type=float, default=1.0)
    parser.add_argument("--loss", default="cross-entropy")
    parser.add_argument("--final_act", default="softmax")
    parser.add_argument("--constrained_embedding", default="true")
    parser.add_argument("--embedding", type=int, default=0)
    parser.add_argument("--adapt", default="adagrad")
    parser.add_argument("--sample_store_size", type=int, default=1000000)
    parser.add_argument("--sample_store_on_cpu", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    np.random.seed(args.seed)

    train_df = load_tabular_interactions(args.train_file)
    test_df = load_tabular_interactions(args.test_file)

    gru = GRU4Rec(
        loss=args.loss,
        final_act=args.final_act,
        layers=[args.hidden_units],
        n_epochs=args.num_epochs,
        batch_size=args.batch_size,
        dropout_p_embed=args.dropout_p_embed,
        dropout_p_hidden=args.dropout_p_hidden,
        learning_rate=args.learning_rate,
        momentum=args.momentum,
        embedding=args.embedding,
        n_sample=args.n_sample,
        sample_alpha=args.sample_alpha,
        constrained_embedding=parse_bool(args.constrained_embedding),
        adapt=args.adapt,
        bpreg=args.bpreg,
        logq=args.logq,
    )

    epoch_eval_history = []

    def evaluate_current_model(model, epoch_index: int, avg_loss: float, epoch_time_sec: float) -> None:
        recall, mrr, ndcg = evaluation.evaluate_gpu(
            model,
            test_df,
            batch_size=min(512, args.batch_size),
            cut_off=[1, 5, 10],
            mode="standard",
            return_ndcg=True,
        )
        metrics = {
            "epoch": int(epoch_index),
            "loss": float(avg_loss),
            "epoch_time_sec": float(epoch_time_sec),
            "hr@1": float(recall[0]),
            "hr@5": float(recall[1]),
            "hr@10": float(recall[2]),
            "ndcg@5": float(ndcg[1]),
            "ndcg@10": float(ndcg[2]),
            "mrr": float(mrr[2]),
            "users": int(test_df["SessionId"].nunique()),
        }
        epoch_eval_history.append(metrics)
        print(
            "[gru4rec-epoch-eval] "
            f"epoch={metrics['epoch']}, "
            f"loss={metrics['loss']:.6f}, "
            f"HR@1={metrics['hr@1']:.4f}, "
            f"HR@5={metrics['hr@5']:.4f}, "
            f"HR@10={metrics['hr@10']:.4f}, "
            f"NDCG@5={metrics['ndcg@5']:.4f}, "
            f"NDCG@10={metrics['ndcg@10']:.4f}, "
            f"MRR={metrics['mrr']:.4f}"
        ,
            flush=True,
        )

    train_start = time.time()
    gru.fit(
        train_df,
        sample_store=args.sample_store_size,
        store_type="cpu" if args.sample_store_on_cpu else "gpu",
        epoch_callback=evaluate_current_model,
    )
    training_time_sec = time.time() - train_start

    os.makedirs(os.path.dirname(os.path.abspath(args.model_path)), exist_ok=True)
    gru.savemodel(args.model_path)

    recall, mrr, ndcg = evaluation.evaluate_gpu(
        gru,
        test_df,
        batch_size=min(512, args.batch_size),
        cut_off=[1, 5, 10],
        mode="standard",
        return_ndcg=True,
    )

    metrics = {
        "hr@1": float(recall[0]),
        "hr@5": float(recall[1]),
        "hr@10": float(recall[2]),
        "ndcg@5": float(ndcg[1]),
        "ndcg@10": float(ndcg[2]),
        "mrr": float(mrr[2]),
        "users": int(test_df["SessionId"].nunique()),
    }

    print(
        "[gru4rec-eval] "
        f"HR@1={metrics['hr@1']:.4f}, "
        f"HR@5={metrics['hr@5']:.4f}, "
        f"HR@10={metrics['hr@10']:.4f}, "
        f"NDCG@5={metrics['ndcg@5']:.4f}, "
        f"NDCG@10={metrics['ndcg@10']:.4f}, "
        f"MRR={metrics['mrr']:.4f}, "
        f"users={metrics['users']}"
    ,
        flush=True,
    )

    eval_results_file = args.eval_results_file or os.path.join(
        os.path.dirname(os.path.abspath(args.model_path)),
        "eval_results.txt",
    )
    os.makedirs(os.path.dirname(os.path.abspath(eval_results_file)), exist_ok=True)
    with open(eval_results_file, "w", encoding="utf-8") as f:
        for key, value in (
            ("hr@1", metrics["hr@1"]),
            ("hr@5", metrics["hr@5"]),
            ("hr@10", metrics["hr@10"]),
            ("ndcg@5", metrics["ndcg@5"]),
            ("ndcg@10", metrics["ndcg@10"]),
            ("mrr", metrics["mrr"]),
            ("valid_user", float(metrics["users"])),
            ("training_time_sec", training_time_sec),
        ):
            f.write(f"{key} = {value}\n")

    summary = {
        "dataset": args.dataset,
        "rec_model": "gru4rec",
        "model_path": os.path.abspath(args.model_path),
        "train_file": os.path.abspath(args.train_file),
        "test_file": os.path.abspath(args.test_file),
        "eval_results_file": os.path.abspath(eval_results_file),
        "train_params": {
            "hidden_units": args.hidden_units,
            "num_epochs": args.num_epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.learning_rate,
            "dropout_p_embed": args.dropout_p_embed,
            "dropout_p_hidden": args.dropout_p_hidden,
            "momentum": args.momentum,
            "n_sample": args.n_sample,
            "sample_alpha": args.sample_alpha,
            "bpreg": args.bpreg,
            "logq": args.logq,
            "loss": args.loss,
            "final_act": args.final_act,
            "constrained_embedding": parse_bool(args.constrained_embedding),
            "embedding": args.embedding,
            "adapt": args.adapt,
            "sample_store_size": args.sample_store_size,
            "sample_store_on_cpu": bool(args.sample_store_on_cpu),
            "seed": args.seed,
        },
        "training_time_sec": training_time_sec,
        "epoch_eval_history": epoch_eval_history,
        "test_metrics": metrics,
        "final_test_metrics": metrics,
    }
    dump_summary(args.summary_file, summary)
    print(f"[gru4rec-summary] summary saved to {os.path.abspath(args.summary_file)}", flush=True)


if __name__ == "__main__":
    main()
