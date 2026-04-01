import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


def load_interactions(path):
    by_user = defaultdict(list)
    all_items = set()
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = int(row["user_id"])
            item_id = int(row["item_id"])
            timestamp = int(row["timestamp"])
            by_user[user_id].append((timestamp, item_id))
            all_items.add(item_id)
    for user_id in by_user:
        by_user[user_id].sort(key=lambda x: (x[0], x[1]))
        by_user[user_id] = [item_id for _, item_id in by_user[user_id]]
    return by_user, sorted(all_items)


def load_item_attributes(path):
    item_to_attr = {}
    attr_to_id = {}
    next_attr_id = 1
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            item_id = int(row["item_id"])
            attrs = []
            brand = (row.get("brand") or "").strip()
            if brand:
                token = f"brand::{brand}"
                if token not in attr_to_id:
                    attr_to_id[token] = next_attr_id
                    next_attr_id += 1
                attrs.append(attr_to_id[token])
            if not attrs:
                token = f"item::{item_id}"
                if token not in attr_to_id:
                    attr_to_id[token] = next_attr_id
                    next_attr_id += 1
                attrs.append(attr_to_id[token])
            item_to_attr[str(item_id)] = attrs
    return item_to_attr


def sample_negatives(user_sequence, all_items, negative_count, rng):
    rated = set(user_sequence)
    candidates = [item_id for item_id in all_items if item_id not in rated]
    if len(candidates) <= negative_count:
        return candidates
    return rng.sample(candidates, negative_count)


def write_sequence_lines(path, sequences):
    with open(path, "w", encoding="utf-8") as f:
        for new_user_id, seq in enumerate(sequences, start=1):
            f.write(f"{new_user_id} {' '.join(str(item) for item in seq)}\n")


def write_sample_lines(path, sequences, all_items, negative_count, seed):
    rng = random.Random(seed)
    with open(path, "w", encoding="utf-8") as f:
        for new_user_id, seq in enumerate(sequences, start=1):
            negatives = sample_negatives(seq, all_items, negative_count, rng)
            f.write(f"{new_user_id} {' '.join(str(item) for item in negatives)}\n")


def main():
    parser = argparse.ArgumentParser(description="Prepare legacy sampled S3Rec data under module1.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--input_csv", required=True)
    parser.add_argument("--meta_csv", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--min_interactions", type=int, default=6)
    parser.add_argument("--negative_count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20260329)
    args = parser.parse_args()

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    by_user, all_items = load_interactions(args.input_csv)
    item_attrs = load_item_attributes(args.meta_csv)

    filtered_users = sorted(user_id for user_id, seq in by_user.items() if len(seq) >= args.min_interactions)
    sequences = [by_user[user_id] for user_id in filtered_users]

    seq_path = output_dir / f"{args.dataset}.txt"
    sample_path = output_dir / f"{args.dataset}_sample.txt"
    attr_path = output_dir / f"{args.dataset}_item2attributes.json"
    metadata_path = output_dir / "metadata.json"
    mapping_path = output_dir / "user_id_mapping.json"

    write_sequence_lines(seq_path, sequences)
    write_sample_lines(sample_path, sequences, all_items, args.negative_count, args.seed)
    with open(attr_path, "w", encoding="utf-8") as f:
        json.dump(item_attrs, f)
    user_mapping = {
        "internal_index_to_original_user_id": {
            str(index): int(user_id) for index, user_id in enumerate(filtered_users)
        },
        "sequence_line_id_to_original_user_id": {
            str(index): int(user_id) for index, user_id in enumerate(filtered_users, start=1)
        },
    }
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(user_mapping, f, indent=2)

    metadata = {
        "dataset": args.dataset,
        "source_interactions": str(Path(args.input_csv).resolve()),
        "source_meta": str(Path(args.meta_csv).resolve()),
        "output_dir": str(output_dir),
        "num_users": len(sequences),
        "num_items": len(all_items),
        "min_interactions": args.min_interactions,
        "negative_count": args.negative_count,
        "seed": args.seed,
        "user_mapping_file": str(mapping_path),
        "train_events": sum(len(seq) - 2 for seq in sequences),
        "valid_events": len(sequences),
        "test_events": len(sequences),
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
