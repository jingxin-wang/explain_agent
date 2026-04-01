import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, RandomSampler, SequentialSampler


CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from common import REPO_ROOT, S3REC_ROOT, dump_summary  # noqa: E402

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from datasets import SASRecDataset  # noqa: E402
from models import S3RecModel  # noqa: E402
from trainers import FinetuneTrainer  # noqa: E402
from utils import EarlyStopping, check_path, get_item2attribute_json, get_user_seqs, set_seed  # noqa: E402


def _to_json_safe(value):
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_json_safe(v) for v in value]
    return str(value)


def parse_args():
    parser = argparse.ArgumentParser(description="Legacy full-sort S3Rec finetune/eval wrapper for module1.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--data_dir", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--ckp", type=int, default=1)
    parser.add_argument("--do_eval", action="store_true")
    parser.add_argument("--hidden_size", type=int, default=64)
    parser.add_argument("--num_hidden_layers", type=int, default=2)
    parser.add_argument("--num_attention_heads", type=int, default=2)
    parser.add_argument("--hidden_act", default="gelu")
    parser.add_argument("--attention_probs_dropout_prob", type=float, default=0.5)
    parser.add_argument("--hidden_dropout_prob", type=float, default=0.5)
    parser.add_argument("--initializer_range", type=float, default=0.02)
    parser.add_argument("--max_seq_length", type=int, default=50)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--log_freq", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--weight_decay", type=float, default=0.0)
    parser.add_argument("--adam_beta1", type=float, default=0.9)
    parser.add_argument("--adam_beta2", type=float, default=0.999)
    parser.add_argument("--gpu_id", default="0")
    parser.add_argument("--no_cuda", action="store_true")
    parser.add_argument("--pretrained_path", default="")
    parser.add_argument("--checkpoint_path", default="")
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)
    check_path(args.output_dir)

    os.environ["CUDA_VISIBLE_DEVICES"] = str(args.gpu_id)
    args.cuda_condition = torch.cuda.is_available() and not args.no_cuda

    data_dir = os.path.abspath(args.data_dir)
    args.data_name = args.dataset
    args.model_name = "Finetune_full"
    args.data_file = os.path.join(data_dir, f"{args.dataset}.txt")
    item2attribute_file = os.path.join(data_dir, f"{args.dataset}_item2attributes.json")

    user_seq, max_item, valid_rating_matrix, test_rating_matrix = get_user_seqs(args.data_file)
    item2attribute, attribute_size = get_item2attribute_json(item2attribute_file)

    args.item_size = max_item + 2
    args.mask_id = max_item + 1
    args.attribute_size = attribute_size + 1
    args.item2attribute = item2attribute
    args.train_matrix = valid_rating_matrix
    args.log_file = os.path.join(args.output_dir, f"Finetune_full-{args.dataset}-{args.ckp}.txt")
    args.checkpoint_path = os.path.abspath(
        args.checkpoint_path or os.path.join(args.output_dir, f"Finetune_full-{args.dataset}-{args.ckp}.pt")
    )

    with open(args.log_file, "a", encoding="utf-8") as f:
        f.write(str(args) + "\n")

    train_dataset = SASRecDataset(args, user_seq, data_type="train")
    eval_dataset = SASRecDataset(args, user_seq, data_type="valid")
    test_dataset = SASRecDataset(args, user_seq, data_type="test")

    train_loader = DataLoader(train_dataset, sampler=RandomSampler(train_dataset), batch_size=args.batch_size)
    eval_loader = DataLoader(eval_dataset, sampler=SequentialSampler(eval_dataset), batch_size=args.batch_size)
    test_loader = DataLoader(test_dataset, sampler=SequentialSampler(test_dataset), batch_size=args.batch_size)

    model = S3RecModel(args=args)
    trainer = FinetuneTrainer(model, train_loader, eval_loader, test_loader, args)

    if args.do_eval:
        trainer.load(args.checkpoint_path)
        scores, result_info = trainer.test(0, full_sort=True)
    else:
        pretrained_path = os.path.abspath(
            args.pretrained_path or os.path.join(args.output_dir, f"{args.dataset}-epochs-{args.ckp}.pt")
        )
        if os.path.exists(pretrained_path):
            trainer.load(pretrained_path)
            print(f"Load Checkpoint From {pretrained_path}!")
        else:
            print(f"{pretrained_path} Not Found! The Model is same as SASRec")

        early_stopping = EarlyStopping(args.checkpoint_path, patience=10, verbose=True)
        for epoch in range(args.epochs):
            trainer.train(epoch)
            valid_scores, _ = trainer.valid(epoch, full_sort=True)
            early_stopping(np.array(valid_scores[-1:]), trainer.model)
            if early_stopping.early_stop:
                print("Early stopping")
                break

        trainer.args.train_matrix = test_rating_matrix
        print("---------------Change to test_rating_matrix!-------------------")
        trainer.model.load_state_dict(torch.load(args.checkpoint_path, map_location="cpu"))
        scores, result_info = trainer.test(0, full_sort=True)

    args_str = f"Finetune_full-{args.dataset}-{args.ckp}"
    with open(args.log_file, "a", encoding="utf-8") as f:
        f.write(args_str + "\n")
        f.write(result_info + "\n")

    metric_names = ["HR@5", "NDCG@5", "HR@10", "NDCG@10", "HR@20", "NDCG@20"]
    metrics = {name: float(value) for name, value in zip(metric_names, scores)}

    summary = {
        "dataset": args.dataset,
        "repo_root": str(REPO_ROOT),
        "data_dir": data_dir,
        "output_dir": os.path.abspath(args.output_dir),
        "checkpoint": args.checkpoint_path,
        "pretrained_path": os.path.abspath(
            args.pretrained_path or os.path.join(args.output_dir, f"{args.dataset}-epochs-{args.ckp}.pt")
        ),
        "full_sort_metrics": metrics,
        "result_info": result_info,
        "mode": "eval" if args.do_eval else "train_and_eval",
        "finetune_args": _to_json_safe(vars(args)),
    }
    summary_path = os.path.join(args.output_dir, f"Finetune_full-{args.dataset}-{args.ckp}.summary.json")
    dump_summary(summary_path, summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
