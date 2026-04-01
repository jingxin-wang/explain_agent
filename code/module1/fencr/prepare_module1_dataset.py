import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare a module1-aligned FencrCode dataset.")
    parser.add_argument("--interact_csv", required=True)
    parser.add_argument("--sample_file", required=True)
    parser.add_argument("--output_dir", required=True)
    parser.add_argument("--negative_count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def read_interactions(path: Path) -> tuple[dict[int, list[dict]], int, int]:
    per_user: dict[int, list[dict]] = defaultdict(list)
    max_user_id = 0
    max_item_id = 0
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_id = int(row["user_id"])
            item_id = int(row["item_id"])
            timestamp = int(row["timestamp"])
            per_user[user_id].append(
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "timestamp": timestamp,
                }
            )
            max_user_id = max(max_user_id, user_id)
            max_item_id = max(max_item_id, item_id)
    for user_id in per_user:
        per_user[user_id].sort(key=lambda row: (row["timestamp"], row["item_id"]))
    return per_user, max_user_id, max_item_id


def read_sample_map(path: Path) -> dict[int, list[int]]:
    sample_map: dict[int, list[int]] = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            parts = [int(token) for token in line.strip().split() if token.strip()]
            if len(parts) <= 1:
                continue
            sample_map[parts[0]] = parts[1:]
    return sample_map


def sample_unseen_items(
    rng: random.Random,
    itemnum: int,
    rated_items: set[int],
    count: int,
) -> list[int]:
    if count <= 0:
        return []
    max_available = max(0, itemnum - len(rated_items))
    if max_available <= 0:
        return []
    target = min(count, max_available)
    sampled: set[int] = set()
    while len(sampled) < target:
        item_id = int(rng.randint(1, itemnum))
        if item_id in rated_items or item_id in sampled:
            continue
        sampled.add(item_id)
    return list(sampled)


def write_rows(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def write_eval_iids(path: Path, rows: list[list[int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["c_eval_iids_s"])
        for negatives in rows:
            writer.writerow([",".join(str(item_id) for item_id in negatives)])


def main() -> None:
    args = parse_args()
    interact_csv = Path(args.interact_csv).resolve()
    sample_file = Path(args.sample_file).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    interactions_by_user, max_user_id, max_item_id = read_interactions(interact_csv)
    sample_map = read_sample_map(sample_file)

    train_rows: list[dict] = []
    val_rows: list[dict] = []
    test_rows: list[dict] = []
    val_iids_rows: list[list[int]] = []
    test_iids_rows: list[list[int]] = []

    for user_id in range(1, max_user_id + 1):
        rows = list(interactions_by_user.get(user_id, []))
        item_history = {row["item_id"] for row in rows}
        if len(rows) < 3:
            split_train = rows
            split_val: list[dict] = []
            split_test: list[dict] = []
        else:
            split_train = rows[:-2]
            split_val = [rows[-2]]
            split_test = [rows[-1]]

        for row in split_train:
            train_rows.append(
                {
                    "u_id_c": row["user_id"],
                    "i_id_c": row["item_id"],
                    "label": 1,
                    "c_time_i": row["timestamp"],
                }
            )
        for row in split_val:
            val_rows.append(
                {
                    "u_id_c": row["user_id"],
                    "i_id_c": row["item_id"],
                    "label": 1,
                    "c_time_i": row["timestamp"],
                }
            )
            rng = random.Random(args.seed + user_id)
            val_iids_rows.append(
                sample_unseen_items(
                    rng=rng,
                    itemnum=max_item_id,
                    rated_items=item_history,
                    count=args.negative_count,
                )
            )
        for row in split_test:
            test_rows.append(
                {
                    "u_id_c": row["user_id"],
                    "i_id_c": row["item_id"],
                    "label": 1,
                    "c_time_i": row["timestamp"],
                }
            )
            negatives = sample_map.get(user_id, [])
            if not negatives:
                rng = random.Random(args.seed + 100000 + user_id)
                negatives = sample_unseen_items(
                    rng=rng,
                    itemnum=max_item_id,
                    rated_items=item_history,
                    count=args.negative_count,
                )
            test_iids_rows.append(list(negatives[: args.negative_count]))

    user_rows = [{"u_id_c": user_id} for user_id in range(0, max_user_id + 1)]
    item_rows = [{"i_id_c": item_id} for item_id in range(0, max_item_id + 1)]

    write_rows(output_dir / "user.csv", user_rows, ["u_id_c"])
    write_rows(output_dir / "item.csv", item_rows, ["i_id_c"])
    inter_fields = ["u_id_c", "i_id_c", "label", "c_time_i"]
    write_rows(output_dir / "train.csv", train_rows, inter_fields)
    write_rows(output_dir / "val.csv", val_rows, inter_fields)
    write_rows(output_dir / "test.csv", test_rows, inter_fields)
    write_eval_iids(output_dir / "val_iids.csv", val_iids_rows)
    write_eval_iids(output_dir / "test_iids.csv", test_iids_rows)

    print(
        "[fencr-prepare] "
        f"output_dir={output_dir} "
        f"users={max_user_id} "
        f"items={max_item_id} "
        f"train={len(train_rows)} "
        f"valid={len(val_rows)} "
        f"test={len(test_rows)} "
        f"test_negatives={args.negative_count}"
    )


if __name__ == "__main__":
    main()
