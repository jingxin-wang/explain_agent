import argparse
import os
import random
from collections import defaultdict


def load_histories(path):
    histories = defaultdict(list)
    max_item = 0
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            parts = raw.strip().split()
            if len(parts) != 2:
                continue
            user_id = int(parts[0])
            item_id = int(parts[1])
            histories[user_id].append(item_id)
            if item_id > max_item:
                max_item = item_id
    return histories, max_item


def sample_negatives(all_items, seen_items, count, rng):
    candidates = [item_id for item_id in all_items if item_id not in seen_items]
    if count <= 0 or not candidates:
        return []
    if len(candidates) <= count:
        return candidates
    return rng.sample(candidates, count)


def main():
    parser = argparse.ArgumentParser(description="Prepare a shared sampled-negative file for module1 recommend/eval.")
    parser.add_argument("--input_txt", required=True)
    parser.add_argument("--output_file", required=True)
    parser.add_argument("--negative_count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    histories, max_item = load_histories(args.input_txt)
    all_items = list(range(1, max_item + 1))
    rng = random.Random(args.seed)

    os.makedirs(os.path.dirname(os.path.abspath(args.output_file)), exist_ok=True)
    with open(args.output_file, "w", encoding="utf-8") as f:
        for user_id in sorted(histories):
            negatives = sample_negatives(
                all_items=all_items,
                seen_items=set(histories[user_id]),
                count=args.negative_count,
                rng=rng,
            )
            f.write(f"{user_id} {' '.join(str(item) for item in negatives)}\n")

    print(f"[prepare_sample_file] saved shared sample file to {os.path.abspath(args.output_file)}")


if __name__ == "__main__":
    main()
