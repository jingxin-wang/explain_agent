import argparse
import ast
import csv
import datetime as dt
import os
import re
from collections import Counter, defaultdict


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare side information for FencrCode datasets.")
    parser.add_argument("--dataset_dir", required=True, help="FencrCode dataset directory.")
    parser.add_argument("--meta_item_csv", required=True, help="module1 meta_item.csv path.")
    parser.add_argument("--bins", type=int, default=5, help="Number of quantile bins for bucketed features.")
    return parser.parse_args()


def read_tsv(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path: str, rows: list[dict], fieldnames: list[str]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def normalize_text(value: str) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().split())


def parse_price(value: str) -> float | None:
    text = normalize_text(value)
    if not text:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not match:
        return None
    try:
        number = float(match.group(0))
    except ValueError:
        return None
    if number <= 0:
        return None
    return number


def parse_list_count(value: str) -> int:
    text = normalize_text(value)
    if not text:
        return 0
    try:
        parsed = ast.literal_eval(text)
    except Exception:
        parsed = None
    if isinstance(parsed, list):
        return sum(1 for item in parsed if normalize_text(item))
    return 1 if text else 0


def compute_quantile_edges(values: list[float], bins: int) -> list[float]:
    if not values:
        return []
    sorted_values = sorted(values)
    edges = []
    for idx in range(1, bins):
        pos = int(len(sorted_values) * idx / bins)
        if pos >= len(sorted_values):
            pos = len(sorted_values) - 1
        edge = sorted_values[pos]
        if not edges or edge > edges[-1]:
            edges.append(edge)
    return edges


def assign_bucket(value: float | int | None, edges: list[float]) -> int:
    if value is None:
        return 0
    for idx, edge in enumerate(edges, start=1):
        if value <= edge:
            return idx
    return len(edges) + 1


def encode_categories(values: dict[int, str]) -> dict[int, int]:
    counts = Counter(v for v in values.values() if v)
    ordered = [value for value, _ in counts.most_common()]
    mapping = {value: idx for idx, value in enumerate(ordered, start=1)}
    return {key: mapping.get(value, 0) for key, value in values.items()}


def build_item_side_info(item_ids: list[int], meta_item_csv: str, bins: int) -> dict[int, dict]:
    meta_by_item: dict[int, dict] = {}
    with open(meta_item_csv, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                item_id = int(row["item_id"])
            except Exception:
                continue
            meta_by_item[item_id] = row

    brand_values: dict[int, str] = {}
    price_values: dict[int, float | None] = {}
    feature_count_values: dict[int, int] = {}
    image_count_values: dict[int, int] = {}

    for item_id in item_ids:
        row = meta_by_item.get(item_id, {})
        brand_values[item_id] = normalize_text(row.get("brand", ""))
        price_values[item_id] = parse_price(row.get("price", ""))
        feature_count_values[item_id] = parse_list_count(row.get("feature", ""))
        image_count_values[item_id] = parse_list_count(row.get("imageURL", ""))

    brand_ids = encode_categories(brand_values)
    price_edges = compute_quantile_edges([v for v in price_values.values() if v is not None], bins)
    feature_edges = compute_quantile_edges([float(v) for v in feature_count_values.values() if v > 0], bins)
    image_edges = compute_quantile_edges([float(v) for v in image_count_values.values() if v > 0], bins)

    result: dict[int, dict] = {}
    for item_id in item_ids:
        result[item_id] = {
            "i_brand_c": brand_ids.get(item_id, 0),
            "i_price_bin_c": assign_bucket(price_values.get(item_id), price_edges),
            "i_feature_count_bin_c": assign_bucket(
                feature_count_values[item_id] if feature_count_values[item_id] > 0 else None,
                feature_edges,
            ),
            "i_image_count_bin_c": assign_bucket(
                image_count_values[item_id] if image_count_values[item_id] > 0 else None,
                image_edges,
            ),
        }
    return result


def build_user_side_info(train_rows: list[dict], user_ids: list[int], bins: int) -> dict[int, dict]:
    user_pos_count = defaultdict(int)
    for row in train_rows:
        try:
            uid = int(row["u_id_c"])
            label = float(row["label"])
        except Exception:
            continue
        if label > 0:
            user_pos_count[uid] += 1

    edges = compute_quantile_edges([float(v) for v in user_pos_count.values() if v > 0], bins)
    result: dict[int, dict] = {}
    for user_id in user_ids:
        count = user_pos_count.get(user_id, 0)
        result[user_id] = {
            "u_activity_bin_c": assign_bucket(count if count > 0 else None, edges),
        }
    return result


def build_context_features(rows: list[dict]) -> list[dict]:
    years = []
    for row in rows:
        try:
            years.append(dt.datetime.fromtimestamp(int(row["c_time_i"]), dt.timezone.utc).year)
        except Exception:
            continue
    year_map = {year: idx for idx, year in enumerate(sorted(set(years)), start=1)}

    enriched = []
    for row in rows:
        new_row = dict(row)
        try:
            timestamp = int(row["c_time_i"])
            current = dt.datetime.fromtimestamp(timestamp, dt.timezone.utc)
            new_row["c_year_c"] = year_map.get(current.year, 0)
            new_row["c_month_c"] = current.month
            new_row["c_weekday_c"] = current.weekday() + 1
        except Exception:
            new_row["c_year_c"] = 0
            new_row["c_month_c"] = 0
            new_row["c_weekday_c"] = 0
        enriched.append(new_row)
    return enriched


def main() -> None:
    args = parse_args()
    dataset_dir = os.path.abspath(args.dataset_dir)

    item_path = os.path.join(dataset_dir, "item.csv")
    user_path = os.path.join(dataset_dir, "user.csv")
    train_path = os.path.join(dataset_dir, "train.csv")
    val_path = os.path.join(dataset_dir, "val.csv")
    test_path = os.path.join(dataset_dir, "test.csv")

    item_rows = read_tsv(item_path)
    user_rows = read_tsv(user_path)
    train_rows = read_tsv(train_path)
    val_rows = read_tsv(val_path)
    test_rows = read_tsv(test_path)

    item_ids = [int(row["i_id_c"]) for row in item_rows]
    user_ids = [int(row["u_id_c"]) for row in user_rows]

    item_side_info = build_item_side_info(item_ids=item_ids, meta_item_csv=args.meta_item_csv, bins=args.bins)
    user_side_info = build_user_side_info(train_rows=train_rows, user_ids=user_ids, bins=args.bins)

    new_item_rows = []
    for row in item_rows:
        item_id = int(row["i_id_c"])
        updated = {"i_id_c": item_id}
        updated.update(item_side_info.get(item_id, {}))
        new_item_rows.append(updated)

    new_user_rows = []
    for row in user_rows:
        user_id = int(row["u_id_c"])
        updated = {"u_id_c": user_id}
        updated.update(user_side_info.get(user_id, {}))
        new_user_rows.append(updated)

    new_train_rows = build_context_features(train_rows)
    new_val_rows = build_context_features(val_rows)
    new_test_rows = build_context_features(test_rows)

    write_tsv(
        item_path,
        new_item_rows,
        ["i_id_c", "i_brand_c", "i_price_bin_c", "i_feature_count_bin_c", "i_image_count_bin_c"],
    )
    write_tsv(user_path, new_user_rows, ["u_id_c", "u_activity_bin_c"])

    inter_fields = ["u_id_c", "i_id_c", "label", "c_time_i", "c_year_c", "c_month_c", "c_weekday_c"]
    write_tsv(train_path, new_train_rows, inter_fields)
    write_tsv(val_path, new_val_rows, inter_fields)
    write_tsv(test_path, new_test_rows, inter_fields)

    brand_nonzero = sum(1 for row in new_item_rows if int(row["i_brand_c"]) > 0)
    price_nonzero = sum(1 for row in new_item_rows if int(row["i_price_bin_c"]) > 0)
    user_nonzero = sum(1 for row in new_user_rows if int(row["u_activity_bin_c"]) > 0)
    print(
        "[fencr-side-info] "
        f"dataset_dir={dataset_dir} "
        f"items={len(new_item_rows)} "
        f"users={len(new_user_rows)} "
        f"brand_items={brand_nonzero} "
        f"priced_items={price_nonzero} "
        f"active_users={user_nonzero}"
    )


if __name__ == "__main__":
    main()
