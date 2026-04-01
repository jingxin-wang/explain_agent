import argparse
import csv
import os
import sys

import pandas as pd
from tqdm import tqdm

from common import GRU4REC_ROOT, load_sample_map, load_test_contexts

if os.environ.get("GRU4REC_DISABLE_CUSTOM_OPT") == "1" and "GRU4REC_DISABLE_CUSTOM_OP" not in os.environ:
    os.environ["GRU4REC_DISABLE_CUSTOM_OP"] = "1"

if str(GRU4REC_ROOT) not in sys.path:
    sys.path.insert(0, str(GRU4REC_ROOT))

from gru4rec import GRU4Rec  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate sampled top-k recommendations from a trained GRU4Rec model.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--test_file", required=True)
    parser.add_argument("--sample_file", default="")
    parser.add_argument("--state_dict_path", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--score_output_file", required=True)
    parser.add_argument("--topk", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--num_sampled_negatives", type=int, default=100)
    return parser.parse_args()


def unique_preserve_order(values):
    seen = set()
    ordered = []
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        ordered.append(value)
    return ordered


def main() -> None:
    args = parse_args()
    test_rows = load_test_contexts(args.test_file)
    sample_map = load_sample_map(args.sample_file)
    gru = GRU4Rec.loadmodel(args.state_dict_path)

    recommend_map = {}
    score_rows = []
    known_items = set(int(item_id) for item_id in gru.itemidmap.index.tolist())

    for start in tqdm(range(0, len(test_rows), args.batch_size), desc="gru4rec_recommend", unit="batch"):
        batch_rows = test_rows[start : start + args.batch_size]
        session_ids = [session_id for session_id, _, _ in batch_rows]
        input_items = [context_item for _, context_item, _ in batch_rows]

        predictions = gru.predict_next_batch(
            session_ids,
            input_items,
            predict_for_item_ids=None,
            batch=len(batch_rows),
        )

        for col_idx, (session_id, _, target_item) in enumerate(batch_rows):
            candidates = [target_item]
            candidates.extend(sample_map.get(session_id, [])[: args.num_sampled_negatives])
            candidates = [item_id for item_id in unique_preserve_order(candidates) if item_id in known_items]
            if not candidates:
                continue

            column_scores: pd.Series = predictions.iloc[:, col_idx]
            ranked_rows = [(int(item_id), float(column_scores.loc[item_id])) for item_id in candidates]
            ranked_rows.sort(key=lambda row: row[1], reverse=True)
            top_rows = ranked_rows[: args.topk]
            recommend_map[session_id] = [item_id for item_id, _ in top_rows]
            for rank, (item_id, score) in enumerate(top_rows, start=1):
                score_rows.append((session_id, item_id, score, rank))

    os.makedirs(os.path.dirname(args.output_file) or ".", exist_ok=True)
    with open(args.output_file, "w", encoding="utf-8") as f:
        for user_id in sorted(recommend_map):
            item_text = " ".join(str(item_id) for item_id in recommend_map[user_id])
            f.write(f"{user_id}\t{item_text}\n")

    os.makedirs(os.path.dirname(args.score_output_file) or ".", exist_ok=True)
    with open(args.score_output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "item_id", "score", "rank"])
        for row in score_rows:
            writer.writerow(row)

    print(f"[gru4rec-recommend] recommendation results saved to {os.path.abspath(args.output_file)}")
    print(f"[gru4rec-recommend] score results saved to {os.path.abspath(args.score_output_file)}")


if __name__ == "__main__":
    main()
