import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, SequentialSampler


CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from common import REPO_ROOT, S3REC_ROOT, dump_summary  # noqa: E402

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from datasets import SASRecDataset  # noqa: E402
from models import S3RecModel  # noqa: E402
from utils import check_path, get_item2attribute_json, get_user_seqs_and_sample, set_seed  # noqa: E402


def load_original_user_mapping(data_dir):
    data_dir = os.path.abspath(data_dir)
    mapping_path = os.path.join(data_dir, "user_id_mapping.json")
    if os.path.exists(mapping_path):
        with open(mapping_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        mapping = payload.get("internal_index_to_original_user_id", {})
        return {int(k): int(v) for k, v in mapping.items()}

    metadata_path = os.path.join(data_dir, "metadata.json")
    if not os.path.exists(metadata_path):
        return {}

    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    source_interactions = metadata.get("source_interactions", "")
    min_interactions = int(metadata.get("min_interactions", 0))
    if not source_interactions or not os.path.exists(source_interactions):
        return {}

    by_user = {}
    with open(source_interactions, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                user_id = int(row["user_id"])
            except Exception:
                continue
            by_user[user_id] = by_user.get(user_id, 0) + 1

    filtered_users = sorted(user_id for user_id, count in by_user.items() if count >= min_interactions)
    return {index: int(user_id) for index, user_id in enumerate(filtered_users)}


def parse_args():
    parser = argparse.ArgumentParser(description="Export sampled top-k recommendations from legacy S3Rec checkpoints.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--data_dir", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--score_output_file", required=True)
    parser.add_argument("--state_dict_path", required=True)
    parser.add_argument("--candidate_mode", default="sampled", choices=["sampled"])
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--hidden_size", type=int, default=64)
    parser.add_argument("--num_hidden_layers", type=int, default=2)
    parser.add_argument("--num_attention_heads", type=int, default=2)
    parser.add_argument("--hidden_act", default="gelu")
    parser.add_argument("--attention_probs_dropout_prob", type=float, default=0.5)
    parser.add_argument("--hidden_dropout_prob", type=float, default=0.5)
    parser.add_argument("--initializer_range", type=float, default=0.02)
    parser.add_argument("--max_seq_length", type=int, default=50)
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--gpu_id", default="0")
    parser.add_argument("--no_cuda", action="store_true")
    return parser.parse_args()


def write_outputs(output_file, score_output_file, prediction_rows):
    os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(score_output_file)), exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as txt_f:
        for user_id, item_ids, _ in prediction_rows:
            txt_f.write(f"{user_id}\t{' '.join(str(item) for item in item_ids)}\n")

    with open(score_output_file, "w", encoding="utf-8", newline="") as csv_f:
        writer = csv.writer(csv_f)
        writer.writerow(["user_id", "item_id", "score", "rank"])
        for user_id, item_ids, scores in prediction_rows:
            for rank, (item_id, score) in enumerate(zip(item_ids, scores), start=1):
                writer.writerow([user_id, item_id, f"{score:.10f}", rank])


def main():
    args = parse_args()
    set_seed(args.seed)
    check_path(os.path.dirname(os.path.abspath(args.output_file)) or ".")
    check_path(os.path.dirname(os.path.abspath(args.score_output_file)) or ".")

    os.environ["CUDA_VISIBLE_DEVICES"] = str(args.gpu_id)
    args.cuda_condition = torch.cuda.is_available() and not args.no_cuda
    device = torch.device("cuda" if args.cuda_condition else "cpu")

    data_file = os.path.join(os.path.abspath(args.data_dir), f"{args.dataset}.txt")
    sample_file = os.path.join(os.path.abspath(args.data_dir), f"{args.dataset}_sample.txt")
    item2attribute_file = os.path.join(os.path.abspath(args.data_dir), f"{args.dataset}_item2attributes.json")
    item2attribute, attribute_size = get_item2attribute_json(item2attribute_file)
    original_user_mapping = load_original_user_mapping(args.data_dir)

    user_seq, max_item, sample_seq = get_user_seqs_and_sample(data_file, sample_file)

    args.data_name = args.dataset
    args.model_name = "Finetune_sample"
    args.data_file = data_file
    args.item_size = max_item + 2
    args.mask_id = max_item + 1
    args.attribute_size = attribute_size + 1
    args.item2attribute = item2attribute
    args.log_file = os.path.join(os.path.dirname(os.path.abspath(args.output_file)), f"top{args.topk}.log.txt")

    dataset = SASRecDataset(args, user_seq, test_neg_items=sample_seq, data_type="test")
    dataloader = DataLoader(dataset, sampler=SequentialSampler(dataset), batch_size=args.batch_size)

    model = S3RecModel(args=args).to(device)
    model.load_state_dict(torch.load(args.state_dict_path, map_location="cpu"))
    model.eval()

    prediction_rows = []
    topk = args.topk

    with torch.no_grad():
        for batch in dataloader:
            user_ids, input_ids, target_pos, target_neg, answers, sample_negs = batch
            input_ids = input_ids.to(device)
            answers = answers.to(device)
            sample_negs = sample_negs.to(device)
            seq_output = model.finetune(input_ids)[:, -1, :]
            candidate_items = torch.cat((answers, sample_negs), dim=-1)
            candidate_emb = model.item_embeddings(candidate_items)
            candidate_scores_tensor = torch.bmm(candidate_emb, seq_output.unsqueeze(-1)).squeeze(-1)
            score_matrix = candidate_scores_tensor.cpu().numpy().copy()
            candidate_item_matrix = candidate_items.cpu().numpy().copy()

            effective_topk = min(topk, score_matrix.shape[1])
            if effective_topk <= 0:
                continue

            candidate_idx = np.argpartition(score_matrix, -effective_topk, axis=1)[:, -effective_topk:]
            candidate_scores = score_matrix[np.arange(len(score_matrix))[:, None], candidate_idx]
            candidate_order = np.argsort(candidate_scores, axis=1)[:, ::-1]
            batch_top_items = candidate_item_matrix[np.arange(len(candidate_item_matrix))[:, None], candidate_idx]
            batch_top_items = batch_top_items[np.arange(len(batch_top_items))[:, None], candidate_order]
            batch_top_scores = candidate_scores[np.arange(len(candidate_scores))[:, None], candidate_order]

            batch_user_index = user_ids.numpy()
            for local_idx, user_id in enumerate(batch_user_index.tolist()):
                original_user_id = int(original_user_mapping.get(int(user_id), int(user_id)))
                item_ids = [int(item) for item in batch_top_items[local_idx].tolist()]
                scores = [float(score) for score in batch_top_scores[local_idx].tolist()]
                prediction_rows.append((original_user_id, item_ids, scores))

    write_outputs(args.output_file, args.score_output_file, prediction_rows)

    summary = {
        "dataset": args.dataset,
        "repo_root": str(REPO_ROOT),
        "data_dir": os.path.abspath(args.data_dir),
        "state_dict_path": os.path.abspath(args.state_dict_path),
        "output_file": os.path.abspath(args.output_file),
        "score_output_file": os.path.abspath(args.score_output_file),
        "topk": args.topk,
        "candidate_mode": args.candidate_mode,
        "num_users": len(prediction_rows),
        "recommend_args": vars(args),
    }
    summary_path = os.path.join(
        os.path.dirname(os.path.abspath(args.output_file)),
        f"top{args.topk}.summary.json",
    )
    dump_summary(summary_path, summary)
    print(f"[legacy_recommend] recommendation results saved to {args.output_file}")
    print(f"[legacy_recommend] recommendation scores saved to {args.score_output_file}")
    print(f"[legacy_recommend] summary saved to {summary_path}")


if __name__ == "__main__":
    main()
