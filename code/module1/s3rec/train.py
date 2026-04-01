import argparse
import os
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, RandomSampler, SequentialSampler


CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from common import (  # noqa: E402
    REPO_ROOT,
    S3REC_ROOT,
    build_rating_matrices,
    build_runtime_args,
    dump_summary,
    load_user_sequences,
    load_sample_map,
    build_sample_seq,
    maybe_load_pretrained,
)

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from datasets import SASRecDataset  # noqa: E402
from models import S3RecModel  # noqa: E402
from trainers import FinetuneTrainer  # noqa: E402
from utils import EarlyStopping, check_path, set_seed  # noqa: E402


def _score_dict(values):
    metric_names = ["HR@1", "NDCG@1", "HR@5", "NDCG@5", "HR@10", "NDCG@10", "MRR@10"]
    return {name: float(value) for name, value in zip(metric_names, values)}


def parse_args():
    parser = argparse.ArgumentParser(description="Train S3Rec finetune model for module1.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--checkpoint_path", required=True)
    parser.add_argument("--pretrained_path", default="")
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--maxlen", type=int, default=200)
    parser.add_argument("--hidden_units", type=int, default=50)
    parser.add_argument("--num_blocks", type=int, default=2)
    parser.add_argument("--num_heads", type=int, default=1)
    parser.add_argument("--dropout_rate", type=float, default=0.1)
    parser.add_argument("--num_epochs", type=int, default=100)
    parser.add_argument("--l2_emb", type=float, default=0.0)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--sample_file", default="")
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)

    output_dir = os.path.abspath(args.output_dir)
    checkpoint_path = os.path.abspath(args.checkpoint_path)
    check_path(output_dir)
    os.makedirs(os.path.dirname(checkpoint_path), exist_ok=True)

    user_ids, user_sequences, max_item = load_user_sequences(args.input_txt)
    sample_map = load_sample_map(args.sample_file) if args.sample_file else {}
    sample_seq = build_sample_seq(user_ids, sample_map)
    valid_matrix, test_matrix = build_rating_matrices(user_sequences, max_item)
    runtime_args = build_runtime_args(
        cli_args=args,
        max_item=max_item,
        num_users=len(user_ids),
        train_matrix=valid_matrix,
        checkpoint_path=checkpoint_path,
    )

    print(f"[train] repo_root={REPO_ROOT}")
    print(f"[train] dataset={args.dataset}")
    print(f"[train] input_txt={os.path.abspath(args.input_txt)}")
    print(f"[train] users={len(user_ids)} items={max_item}")
    print(f"[train] output_dir={output_dir}")
    print(f"[train] checkpoint_path={checkpoint_path}")

    train_dataset = SASRecDataset(runtime_args, user_sequences, data_type="train")
    valid_dataset = SASRecDataset(runtime_args, user_sequences, test_neg_items=sample_seq, data_type="valid")
    test_dataset = SASRecDataset(runtime_args, user_sequences, test_neg_items=sample_seq, data_type="test")

    train_loader = DataLoader(
        train_dataset,
        sampler=RandomSampler(train_dataset),
        batch_size=args.batch_size,
    )
    valid_loader = DataLoader(
        valid_dataset,
        sampler=SequentialSampler(valid_dataset),
        batch_size=args.batch_size,
    )
    test_loader = DataLoader(
        test_dataset,
        sampler=SequentialSampler(test_dataset),
        batch_size=args.batch_size,
    )

    model = S3RecModel(args=runtime_args)
    pretrained_loaded = maybe_load_pretrained(model, args.pretrained_path)
    if pretrained_loaded:
        print(f"[train] loaded pretrained weights from {pretrained_loaded}")
    else:
        print("[train] no pretrained S3Rec checkpoint loaded; training from scratch")

    trainer = FinetuneTrainer(model, train_loader, valid_loader, test_loader, runtime_args)
    early_stopping = EarlyStopping(checkpoint_path, patience=args.patience, verbose=True)

    best_valid_scores = None
    best_valid_metrics = None
    for epoch in range(args.num_epochs):
        trainer.train(epoch)
        scores, result_info = trainer.valid(epoch, full_sort=False)
        best_valid_scores = [float(x) for x in scores]
        best_valid_metrics = _score_dict(scores)
        early_stopping(np.array(scores[-1:]), trainer.model)
        print(f"[valid] {result_info}")
        if early_stopping.early_stop:
            print("[train] early stopping triggered")
            break

    trainer.args.train_matrix = test_matrix
    if os.path.exists(checkpoint_path):
        trainer.model.load_state_dict(torch.load(checkpoint_path, map_location="cpu"))
    test_scores, test_result = trainer.test(0, full_sort=False)
    test_metrics = _score_dict(test_scores)
    print(f"[test] {test_result}")

    summary = {
        "dataset": args.dataset,
        "input_txt": os.path.abspath(args.input_txt),
        "output_dir": output_dir,
        "checkpoint": checkpoint_path,
        "pretrained_path": pretrained_loaded or None,
        "users": len(user_ids),
        "max_item_id": max_item,
        "best_valid_scores": best_valid_scores,
        "best_valid_metrics": best_valid_metrics,
        "test_scores": [float(x) for x in test_scores],
        "test_metrics": test_metrics,
        "test_result": test_result,
        "train_args": vars(args),
    }
    summary_path = os.path.join(output_dir, "training_summary.json")
    dump_summary(summary_path, summary)
    print(f"[train] summary saved to {summary_path}")


if __name__ == "__main__":
    main()
