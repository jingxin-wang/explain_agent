import argparse
import csv
import os
import sys
from pathlib import Path

import numpy as np
import torch
from tqdm import tqdm


CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from common import (  # noqa: E402
    S3REC_ROOT,
    build_runtime_args,
    build_split_dicts,
    build_rating_matrices,
    load_sample_map,
    load_state_dict_flex,
    load_user_sequences,
)

if str(S3REC_ROOT) not in sys.path:
    sys.path.insert(0, str(S3REC_ROOT))

from models import S3RecModel  # noqa: E402
from utils import set_seed  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser(description="Generate sampled top-k candidates with S3Rec for module1.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--state_dict_path", required=True)
    parser.add_argument("--output_file", default="", type=str)
    parser.add_argument("--score_output_file", default="", type=str)
    parser.add_argument("--device", default="cuda", type=str)
    parser.add_argument("--topk", default=10, type=int)
    parser.add_argument("--sample_file", default="", type=str)
    parser.add_argument("--max_candidates", default=100, type=int)
    parser.add_argument("--maxlen", default=200, type=int)
    parser.add_argument("--hidden_units", default=50, type=int)
    parser.add_argument("--num_blocks", default=2, type=int)
    parser.add_argument("--num_heads", default=1, type=int)
    parser.add_argument("--dropout_rate", default=0.1, type=float)
    parser.add_argument("--seed", default=42, type=int)
    return parser.parse_args()


def generate_recommendations(model, user_ids, train, valid, test, itemnum, runtime_args, max_candidates, topk, sample_map):
    recommendations = {}
    recommendation_scores = {}
    device = next(model.parameters()).device

    for user_id in tqdm(user_ids, desc="s3rec_recommend"):
        if user_id not in train:
            continue

        seq = np.zeros([runtime_args.max_seq_length], dtype=np.int64)
        idx = runtime_args.max_seq_length - 1
        if valid.get(user_id):
            seq[idx] = valid[user_id][0]
            idx -= 1
        for item_id in reversed(train[user_id]):
            if idx < 0:
                break
            seq[idx] = item_id
            idx -= 1

        rated = set(train.get(user_id, []))
        rated.update(valid.get(user_id, []))
        rated.update(test.get(user_id, []))
        rated.add(0)

        candidate_items = []
        if test.get(user_id):
            candidate_items.append(test[user_id][0])

        if user_id in sample_map:
            for item_id in sample_map[user_id]:
                if item_id not in rated:
                    candidate_items.append(item_id)
        else:
            max_negatives = min(max_candidates, max(0, itemnum - len(rated) + (1 if test.get(user_id) else 0)))
            sampled_negatives = set()
            max_attempts = max(1000, max_negatives * 20)
            attempts = 0
            while len(sampled_negatives) < max_negatives and attempts < max_attempts:
                sampled_item = np.random.randint(1, itemnum + 1)
                if sampled_item not in rated and sampled_item not in sampled_negatives:
                    sampled_negatives.add(sampled_item)
                attempts += 1
            candidate_items.extend(sampled_negatives)

        if not candidate_items:
            continue

        seq_tensor = torch.tensor([seq], dtype=torch.long, device=device)
        candidate_tensor = torch.tensor(candidate_items, dtype=torch.long, device=device)
        with torch.no_grad():
            seq_output = model.finetune(seq_tensor)[:, -1, :].squeeze(0)
            item_embs = model.item_embeddings(candidate_tensor)
            scores = torch.matmul(item_embs, seq_output)

        top_indices = torch.argsort(scores, descending=True)[:topk].detach().cpu().numpy().tolist()
        top_items = [int(candidate_items[i]) for i in top_indices]
        top_scores = [float(scores[i].item()) for i in top_indices]

        recommendations[user_id] = top_items
        recommendation_scores[user_id] = list(zip(top_items, top_scores))

    return recommendations, recommendation_scores


def main():
    args = parse_args()
    set_seed(args.seed)

    user_ids, user_sequences, max_item = load_user_sequences(args.input_txt)
    valid_matrix, _ = build_rating_matrices(user_sequences, max_item)
    runtime_args = build_runtime_args(
        cli_args=argparse.Namespace(
            dataset=args.dataset,
            hidden_units=args.hidden_units,
            num_blocks=args.num_blocks,
            num_heads=args.num_heads,
            dropout_rate=args.dropout_rate,
            maxlen=args.maxlen,
            lr=0.0,
            batch_size=1,
            num_epochs=0,
            l2_emb=0.0,
            device=args.device,
            seed=args.seed,
            output_dir=os.path.dirname(os.path.abspath(args.state_dict_path)) or ".",
        ),
        max_item=max_item,
        num_users=len(user_ids),
        train_matrix=valid_matrix,
        checkpoint_path=args.state_dict_path,
    )

    train, valid, test = build_split_dicts(user_ids, user_sequences)
    sample_map = load_sample_map(args.sample_file) if args.sample_file else {}
    model = S3RecModel(args=runtime_args).to(runtime_args.torch_device)
    model.load_state_dict(load_state_dict_flex(args.state_dict_path), strict=False)
    model.eval()

    recs, rec_scores = generate_recommendations(
        model=model,
        user_ids=user_ids,
        train=train,
        valid=valid,
        test=test,
        itemnum=max_item,
        runtime_args=runtime_args,
        max_candidates=args.max_candidates,
        topk=args.topk,
        sample_map=sample_map,
    )

    output_file = args.output_file or f"{args.dataset}_s3rec_top{args.topk}.txt"
    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        for user_id in user_ids:
            items = recs.get(user_id, [])
            if not items:
                continue
            f.write(f"{user_id}\t{' '.join(map(str, items))}\n")
    print(f"[recommend] recommendation results saved to {output_file}")

    score_output_file = args.score_output_file or f"{args.dataset}_s3rec_top{args.topk}_scores.csv"
    os.makedirs(os.path.dirname(score_output_file) or ".", exist_ok=True)
    with open(score_output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "item_id", "score", "rank"])
        for user_id in user_ids:
            rows = rec_scores.get(user_id, [])
            for rank, (item_id, score) in enumerate(rows, start=1):
                writer.writerow([user_id, item_id, f"{score:.10f}", rank])
    print(f"[recommend] recommendation scores saved to {score_output_file}")


if __name__ == "__main__":
    main()
