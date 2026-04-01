import argparse
import json
import os
import sys
from pathlib import Path

from torch.utils.data import DataLoader, RandomSampler


CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from common import REPO_ROOT, S3REC_ROOT, dump_summary  # noqa: E402

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from datasets import PretrainDataset  # noqa: E402
from models import S3RecModel  # noqa: E402
from trainers import PretrainTrainer  # noqa: E402
from utils import check_path, get_item2attribute_json, get_user_seqs_long, set_seed  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser(description="Legacy sampled S3Rec pretrain wrapper for module1.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--data_dir", required=True)
    parser.add_argument("--output_dir", required=True)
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
    parser.add_argument("--epochs", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--pre_epochs", type=int, default=1)
    parser.add_argument("--pre_batch_size", type=int, default=128)
    parser.add_argument("--mask_p", type=float, default=0.2)
    parser.add_argument("--aap_weight", type=float, default=0.2)
    parser.add_argument("--mip_weight", type=float, default=1.0)
    parser.add_argument("--map_weight", type=float, default=1.0)
    parser.add_argument("--sp_weight", type=float, default=0.5)
    parser.add_argument("--weight_decay", type=float, default=0.0)
    parser.add_argument("--adam_beta1", type=float, default=0.9)
    parser.add_argument("--adam_beta2", type=float, default=0.999)
    parser.add_argument("--gpu_id", default="0")
    parser.add_argument("--no_cuda", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)
    check_path(args.output_dir)

    os.environ["CUDA_VISIBLE_DEVICES"] = str(args.gpu_id)
    args.cuda_condition = __import__("torch").cuda.is_available() and not args.no_cuda

    data_dir = os.path.abspath(args.data_dir)
    args.data_name = args.dataset
    args.model_name = "Pretrain"
    args.data_file = os.path.join(data_dir, f"{args.dataset}.txt")
    item2attribute_file = os.path.join(data_dir, f"{args.dataset}_item2attributes.json")
    user_seq, max_item, long_sequence = get_user_seqs_long(args.data_file)
    item2attribute, attribute_size = get_item2attribute_json(item2attribute_file)

    args.item_size = max_item + 2
    args.mask_id = max_item + 1
    args.attribute_size = attribute_size + 1
    args.item2attribute = item2attribute
    args.log_file = os.path.join(args.output_dir, f"Pretrain-{args.dataset}.txt")

    with open(args.log_file, "a", encoding="utf-8") as f:
        f.write(str(args) + "\n")

    model = S3RecModel(args=args)
    trainer = PretrainTrainer(model, None, None, None, args)

    saved_checkpoints = []
    for epoch in range(args.pre_epochs):
        pretrain_dataset = PretrainDataset(args, user_seq, long_sequence)
        pretrain_loader = DataLoader(
            pretrain_dataset,
            sampler=RandomSampler(pretrain_dataset),
            batch_size=args.pre_batch_size,
        )
        trainer.pretrain(epoch, pretrain_loader)
        checkpoint_path = os.path.join(args.output_dir, f"{args.dataset}-epochs-{epoch + 1}.pt")
        trainer.save(checkpoint_path)
        saved_checkpoints.append(checkpoint_path)

    summary = {
        "dataset": args.dataset,
        "repo_root": str(REPO_ROOT),
        "data_dir": data_dir,
        "output_dir": os.path.abspath(args.output_dir),
        "checkpoint": saved_checkpoints[-1] if saved_checkpoints else None,
        "saved_checkpoints": saved_checkpoints,
        "pretrain_args": vars(args),
    }
    summary_path = os.path.join(args.output_dir, "pretrain_summary.json")
    dump_summary(summary_path, summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
