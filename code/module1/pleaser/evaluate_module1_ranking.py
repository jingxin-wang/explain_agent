import argparse
import json
import math
import os
import sys
from pathlib import Path

import torch
from tqdm import tqdm


CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parents[2]
TRAD_ROOT = ROOT_DIR / "comparison" / "traditional_explainable_recommendation"
PLEASER_ROOT = ROOT_DIR / "comparison" / "recommendation_accuracy_baselines" / "llm_based_recommendation" / "PLEASER"
PREPARED_ROOT = ROOT_DIR / "comparison" / "recommendation_accuracy_baselines" / "prepared_data" / "Industrial_and_Scientific"
SOURCE_ROOT = ROOT_DIR / "code" / "module1" / "data" / "Industrial_and_Scientific"

if str(TRAD_ROOT) not in sys.path:
    sys.path.insert(0, str(TRAD_ROOT))
if str(PLEASER_ROOT) not in sys.path:
    sys.path.insert(0, str(PLEASER_ROOT))

from module1_eval_utils import build_summary, write_eval_results, write_recommendations, write_scores_csv, write_summary  # noqa: E402
from evaluate_ranking import encode_item_embeddings, last_token_rep, load_negative_samples, load_sequences, load_titles  # noqa: E402
from main_rec import Rec_seq  # noqa: E402
from prepare_industrial_scientific import prepare_data  # noqa: E402
from run_industrial_rec import build_runtime_args  # noqa: E402


SEQ_MIN_LEN = 6


def parse_args():
    parser = argparse.ArgumentParser(description="Export PLEASER ranking outputs in module1 format.")
    parser.add_argument("--dataset", default="Industrial_and_Scientific")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--eval_topk", type=int, default=10)
    parser.add_argument("--num_eval_negatives", type=int, default=100)
    parser.add_argument("--batch_size", type=int, default=128)
    parser.add_argument("--title_batch_size", type=int, default=256)
    parser.add_argument("--title_seq", type=int, default=15)
    parser.add_argument("--limit_users", type=int, default=-1)
    parser.add_argument("--seed", type=int, default=72)
    parser.add_argument("--device", default="cuda")
    return parser.parse_args()


def compute_metrics(ranks, ks=(1, 5, 10)):
    metrics = {"users": len(ranks)}
    total = len(ranks)
    for k in ks:
        hr = sum(rank <= k for rank in ranks) / total if total else 0.0
        ndcg = sum((1.0 / math.log2(rank + 1.0)) if rank <= k else 0.0 for rank in ranks) / total if total else 0.0
        metrics[f"hr@{k}"] = hr
        metrics[f"ndcg@{k}"] = ndcg
    metrics["mrr@10"] = sum((1.0 / rank) if rank <= 10 else 0.0 for rank in ranks) / total if total else 0.0
    return metrics


def build_sequence_tokens(tokenizer, history_titles, title_seq, seq_item=10):
    title_list = history_titles[-seq_item:]
    input_ids = []
    attention_mask = []
    for title in title_list:
        tokenized = tokenizer(
            "cls " + title,
            truncation=True,
            padding="max_length",
            max_length=title_seq,
        )
        cut = int(sum(tokenized["attention_mask"]))
        input_ids.extend(tokenized["input_ids"][:cut])
        attention_mask.extend(tokenized["attention_mask"][:cut])
    total_len = seq_item * title_seq
    input_ids.extend([0] * (total_len - len(input_ids)))
    attention_mask.extend([0] * (total_len - len(attention_mask)))
    return {
        "input_ids": input_ids,
        "attention_mask": attention_mask,
    }


def evaluate_split(model, item_embeddings, title_map, sequences, negatives, device, eval_topk, title_seq, split_name):
    ranks = []
    recommendations = {}
    scored_rows = {}

    filtered = []
    for raw_user_id, (sequence, user_negatives) in enumerate(zip(sequences, negatives), start=1):
        if len(sequence) < SEQ_MIN_LEN:
            continue
        filtered.append((raw_user_id, sequence, user_negatives))

    print(
        json.dumps(
            {
                "split": split_name,
                "users": len(filtered),
                "candidate_count": len(filtered[0][2]) + 1 if filtered else 0,
                "device": str(device),
            }
        ),
        flush=True,
    )

    for start in tqdm(range(0, len(filtered), args.batch_size), desc=f"Evaluate {split_name}", leave=False):
        batch = filtered[start : start + args.batch_size]
        token_rows = []
        for _, sequence, _ in batch:
            history_titles = [title_map[item_id] for item_id in sequence[:-1]]
            token_rows.append(build_sequence_tokens(model.tokenizer, history_titles, title_seq=title_seq))
        seq_tokens = {
            "input_ids": torch.tensor([row["input_ids"] for row in token_rows], device=device),
            "attention_mask": torch.tensor([row["attention_mask"] for row in token_rows], device=device),
        }
        with torch.no_grad():
            hidden_states = model.encoder(**seq_tokens).last_hidden_state
            seq_reps = last_token_rep(hidden_states, seq_tokens["attention_mask"]).detach().cpu()

        for seq_rep, (raw_user_id, sequence, user_negatives) in zip(seq_reps, batch):
            candidate_ids = [sequence[-1]] + user_negatives
            candidate_reps = torch.stack([item_embeddings[item_id] for item_id in candidate_ids], dim=0)
            scores = torch.matmul(candidate_reps, seq_rep)
            positive_score = scores[0]
            rank = int((scores > positive_score).sum().item()) + 1
            ranks.append(rank)

            order = torch.argsort(scores, descending=True)
            top_indices = order[:eval_topk].tolist()
            top_items = [int(candidate_ids[idx]) for idx in top_indices]
            top_scores = [float(scores[idx].item()) for idx in top_indices]
            recommendations[int(raw_user_id)] = top_items
            scored_rows[int(raw_user_id)] = list(zip(top_items, top_scores))

    return compute_metrics(ranks), recommendations, scored_rows


def main():
    global args
    args = parse_args()
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_pleaser")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

    data_root = PLEASER_ROOT / "data" / "Industrial_and_Scientific"
    if not (data_root / "user_item_title_negitem_neg_title_seq_train.pkl").exists():
        prepare_data()

    runtime_args = build_runtime_args(data_root, args)
    checkpoint_path = Path(args.checkpoint).resolve()
    device = torch.device("cpu")
    if args.device != "cpu" and torch.cuda.is_available():
        device = torch.device("cuda")

    model = Rec_seq(runtime_args)
    checkpoint = torch.load(checkpoint_path, map_location="cpu")
    model.load_state_dict(checkpoint["state_dict"], strict=True)
    model.eval()
    model.to(device)

    title_map = load_titles(SOURCE_ROOT / "meta_item.csv")
    sequences = load_sequences(PREPARED_ROOT / f"{args.dataset}.txt")
    negatives = load_negative_samples(PREPARED_ROOT / f"{args.dataset}_sample.txt")
    if args.limit_users > 0:
        sequences = sequences[: args.limit_users]
        negatives = negatives[: args.limit_users]

    item_embeddings = encode_item_embeddings(model, title_map, args.title_batch_size, device)

    valid_base_sequences = [sequence[:-1] for sequence in sequences]
    valid_metrics, _, _ = evaluate_split(
        model,
        item_embeddings,
        title_map,
        valid_base_sequences,
        negatives,
        device,
        args.eval_topk,
        args.title_seq,
        split_name="valid",
    )
    test_metrics, recommendations, scored_rows = evaluate_split(
        model,
        item_embeddings,
        title_map,
        sequences,
        negatives,
        device,
        args.eval_topk,
        args.title_seq,
        split_name="test",
    )

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    eval_results_file = output_dir / "eval_results.txt"
    summary_file = output_dir / "training_summary.json"
    topk_file = output_dir / f"top{args.eval_topk}.txt"
    score_file = output_dir / f"top{args.eval_topk}_scores.csv"

    write_eval_results(eval_results_file, valid_metrics, test_metrics)
    write_recommendations(topk_file, recommendations)
    write_scores_csv(score_file, scored_rows)

    summary = build_summary(
        dataset=args.dataset,
        rec_model="pleaser",
        input_txt=Path(args.input_txt).resolve(),
        sample_file=Path(args.sample_file).resolve(),
        eval_results_file=eval_results_file,
        eval_topk=args.eval_topk,
        num_eval_negatives=args.num_eval_negatives,
        seed=args.seed,
        model_path=checkpoint_path,
        valid_metrics=valid_metrics,
        test_metrics=test_metrics,
    )
    summary["title_batch_size"] = args.title_batch_size
    summary["title_seq"] = args.title_seq
    summary["candidate_count"] = args.num_eval_negatives + 1
    write_summary(summary_file, summary)

    print(
        json.dumps(
            {
                "dataset": args.dataset,
                "checkpoint": str(checkpoint_path),
                "valid_metrics": valid_metrics,
                "test_metrics": test_metrics,
                "output_dir": str(output_dir),
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
