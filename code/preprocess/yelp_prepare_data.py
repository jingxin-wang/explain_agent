import argparse
import csv
import json
import os
import sqlite3
from collections import defaultdict
from datetime import datetime

from tqdm import tqdm


def count_lines(path):
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)


def iter_json_lines(path):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def save_to_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def parse_timestamp(date_str):
    if not date_str:
        return 0
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return int(datetime.strptime(str(date_str), fmt).timestamp())
        except ValueError:
            continue
    return 0


def safe_text(value):
    if value is None:
        return ""
    return str(value)


def flatten_dict(prefix, value, out_dict):
    if not isinstance(value, dict):
        if value is not None and str(value).strip():
            out_dict[prefix] = value
        return
    for key, sub_value in value.items():
        next_prefix = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(sub_value, dict):
            flatten_dict(next_prefix, sub_value, out_dict)
        elif sub_value is not None and str(sub_value).strip():
            out_dict[next_prefix] = sub_value


def business_to_meta_row(business, item_id, photo_map):
    business_id = business.get("business_id", "")
    categories = [
        x.strip()
        for x in safe_text(business.get("categories", "")).split(",")
        if x.strip()
    ]

    flat_attributes = {}
    flatten_dict("", business.get("attributes") or {}, flat_attributes)
    feature = [f"category: {cat}" for cat in categories]
    feature.extend(f"{k}: {v}" for k, v in sorted(flat_attributes.items()))

    hours = business.get("hours") or {}
    description = [
        f"city: {safe_text(business.get('city'))}",
        f"state: {safe_text(business.get('state'))}",
        f"postal_code: {safe_text(business.get('postal_code'))}",
        f"address: {safe_text(business.get('address'))}",
        f"latitude: {safe_text(business.get('latitude'))}",
        f"longitude: {safe_text(business.get('longitude'))}",
        f"stars: {safe_text(business.get('stars'))}",
        f"review_count: {safe_text(business.get('review_count'))}",
        f"is_open: {safe_text(business.get('is_open'))}",
    ]
    description.extend(
        f"hours.{day}: {value}"
        for day, value in sorted(hours.items())
        if value is not None and str(value).strip()
    )

    price = ""
    if "RestaurantsPriceRange2" in flat_attributes:
        price = safe_text(flat_attributes["RestaurantsPriceRange2"])

    brand = categories[0] if categories else safe_text(business.get("city"))

    return {
        "item_id": item_id,
        "title": safe_text(business.get("name")),
        "imageURL": photo_map.get(business_id, []),
        "price": price,
        "feature": feature,
        "description": description,
        "brand": brand,
    }


def load_photo_map(photo_path, photos_dir, max_photos_per_business):
    if not photo_path or not os.path.exists(photo_path):
        return {}

    photo_map = defaultdict(list)
    total_photos = count_lines(photo_path)
    for record in tqdm(iter_json_lines(photo_path), total=total_photos, desc="photos"):
        business_id = record.get("business_id", "")
        if not business_id:
            continue
        if len(photo_map[business_id]) >= max_photos_per_business:
            continue

        photo_id = record.get("photo_id", "")
        if not photo_id:
            continue

        photo_file = os.path.join(photos_dir, f"{photo_id}.jpg")
        if os.path.exists(photo_file):
            photo_map[business_id].append(os.path.abspath(photo_file))

    return dict(photo_map)


def ensure_db_schema(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS interactions (
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            timestamp INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            overall REAL,
            summary TEXT,
            review_text TEXT,
            image TEXT,
            useful INTEGER,
            funny INTEGER,
            cool INTEGER
        )
        """
    )
    conn.commit()


def write_history_csv(conn, output_path):
    total_users = conn.execute(
        """
        SELECT COUNT(DISTINCT user_id)
        FROM interactions
        """
    ).fetchone()[0]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        f.write("user_id,items\n")
        cursor = conn.execute(
            """
            SELECT user_id, item_id
            FROM interactions
            ORDER BY user_id, timestamp, item_id
            """
        )

        current_user_id = None
        item_ids = []
        for user_id, item_id in tqdm(cursor, total=total_users, desc="history"):
            if current_user_id is None:
                current_user_id = user_id
            if user_id != current_user_id:
                f.write(f"{current_user_id} {','.join(map(str, item_ids))}\n")
                current_user_id = user_id
                item_ids = []
            item_ids.append(item_id)

        if current_user_id is not None:
            f.write(f"{current_user_id} {','.join(map(str, item_ids))}\n")


def write_interact_csv(conn, output_path):
    total_rows = conn.execute(
        """
        SELECT COUNT(*)
        FROM interactions
        """
    ).fetchone()[0]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "item_id", "timestamp"])
        cursor = conn.execute(
            """
            SELECT user_id, item_id, timestamp
            FROM interactions
            ORDER BY user_id, timestamp, item_id
            """
        )
        for row in tqdm(cursor, total=total_rows, desc="interact"):
            writer.writerow(row)


def write_review_csv(conn, output_path, remove_newlines=False, helpful_only=False):
    count_query = "SELECT COUNT(*) FROM reviews"
    if helpful_only:
        count_query += " WHERE useful > 0"
    total_rows = conn.execute(count_query).fetchone()[0]

    query = """
        SELECT user_id, item_id, overall, summary, review_text, image
        FROM reviews
    """
    if helpful_only:
        query += " WHERE useful > 0"
    query += " ORDER BY user_id, item_id"

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "item_id", "overall", "summary", "reviewText", "image"])
        cursor = conn.execute(query)
        desc = os.path.basename(output_path)
        for user_id, item_id, overall, summary, review_text, image in tqdm(cursor, total=total_rows, desc=desc):
            review_text = safe_text(review_text)
            if remove_newlines:
                review_text = review_text.replace("\r", " ").replace("\n", " ")
            writer.writerow([user_id, item_id, overall, safe_text(summary), review_text, safe_text(image)])


def write_meta_item_csv(business_path, item_map, photo_map, output_path):
    rows_by_item_id = {}
    total_businesses = count_lines(business_path)
    for business in tqdm(iter_json_lines(business_path), total=total_businesses, desc="business"):
        business_id = business.get("business_id", "")
        if business_id not in item_map:
            continue
        item_id = item_map[business_id]
        rows_by_item_id[item_id] = business_to_meta_row(business, item_id, photo_map)

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["item_id", "title", "imageURL", "price", "feature", "description", "brand"])
        for item_id in tqdm(range(1, len(item_map) + 1), desc="meta_item"):
            row = rows_by_item_id.get(
                item_id,
                {
                    "item_id": item_id,
                    "title": "",
                    "imageURL": [],
                    "price": "",
                    "feature": [],
                    "description": [],
                    "brand": "",
                },
            )
            writer.writerow(
                [
                    row["item_id"],
                    row["title"],
                    json.dumps(row["imageURL"], ensure_ascii=False),
                    row["price"],
                    json.dumps(row["feature"], ensure_ascii=False),
                    json.dumps(row["description"], ensure_ascii=False),
                    row["brand"],
                ]
            )


def prepare(
    review_path,
    business_path,
    photo_path="",
    photos_dir="",
    dataset_name="Yelp",
    max_photos_per_business=5,
):
    output_dir = os.path.join("outputs", dataset_name)
    os.makedirs(output_dir, exist_ok=True)
    print(f"Output directory: {output_dir}")

    db_path = os.path.join(output_dir, "yelp_prepare_temp.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    ensure_db_schema(conn)

    user_map = {}
    item_map = {}
    review_count = 0
    helpful_review_count = 0

    print("Loading review data and building mappings...")
    total_reviews = count_lines(review_path)
    insert_batch_interactions = []
    insert_batch_reviews = []
    for record in tqdm(iter_json_lines(review_path), total=total_reviews, desc="reviews"):
        raw_user_id = record.get("user_id", "")
        raw_item_id = record.get("business_id", "")
        if not raw_user_id or not raw_item_id:
            continue

        if raw_user_id not in user_map:
            user_map[raw_user_id] = len(user_map) + 1
        if raw_item_id not in item_map:
            item_map[raw_item_id] = len(item_map) + 1

        user_id = user_map[raw_user_id]
        item_id = item_map[raw_item_id]
        timestamp = parse_timestamp(record.get("date", ""))
        overall = record.get("stars", "")
        review_text = safe_text(record.get("text", ""))
        useful = int(record.get("useful", 0) or 0)
        funny = int(record.get("funny", 0) or 0)
        cool = int(record.get("cool", 0) or 0)

        insert_batch_interactions.append((user_id, item_id, timestamp))
        insert_batch_reviews.append((user_id, item_id, overall, "", review_text, "", useful, funny, cool))
        review_count += 1
        if useful > 0:
            helpful_review_count += 1

        if len(insert_batch_interactions) >= 10000:
            conn.executemany(
                "INSERT INTO interactions(user_id, item_id, timestamp) VALUES (?, ?, ?)",
                insert_batch_interactions,
            )
            conn.executemany(
                """
                INSERT INTO reviews(user_id, item_id, overall, summary, review_text, image, useful, funny, cool)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                insert_batch_reviews,
            )
            conn.commit()
            insert_batch_interactions.clear()
            insert_batch_reviews.clear()

    if insert_batch_interactions:
        conn.executemany(
            "INSERT INTO interactions(user_id, item_id, timestamp) VALUES (?, ?, ?)",
            insert_batch_interactions,
        )
        conn.executemany(
            """
            INSERT INTO reviews(user_id, item_id, overall, summary, review_text, image, useful, funny, cool)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            insert_batch_reviews,
        )
        conn.commit()

    print("Creating SQLite indexes...")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_interactions_user_time ON interactions(user_id, timestamp, item_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_reviews_user_item ON reviews(user_id, item_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_reviews_useful ON reviews(useful, user_id, item_id)")
    conn.commit()

    print("Loading Yelp photos...")
    photo_map = load_photo_map(photo_path, photos_dir, max_photos_per_business)

    print("Saving user_map.json and item_map.json ...")
    save_to_json(user_map, os.path.join(output_dir, "user_map.json"))
    save_to_json(item_map, os.path.join(output_dir, "item_map.json"))

    print("Writing history.csv ...")
    write_history_csv(conn, os.path.join(output_dir, "history.csv"))

    print("Writing interact.csv ...")
    write_interact_csv(conn, os.path.join(output_dir, "interact.csv"))

    print("Building meta_item.csv ...")
    write_meta_item_csv(
        business_path=business_path,
        item_map=item_map,
        photo_map=photo_map,
        output_path=os.path.join(output_dir, "meta_item.csv"),
    )

    print("Writing review files ...")
    write_review_csv(conn, os.path.join(output_dir, "all_review.csv"), remove_newlines=False, helpful_only=False)
    write_review_csv(conn, os.path.join(output_dir, "all_review_no_line.csv"), remove_newlines=True, helpful_only=False)
    write_review_csv(conn, os.path.join(output_dir, "review_vote.csv"), remove_newlines=False, helpful_only=True)
    write_review_csv(conn, os.path.join(output_dir, "review_vote_no_line.csv"), remove_newlines=True, helpful_only=True)

    image_business_count = sum(1 for urls in photo_map.values() if urls)

    print("user num: ", len(user_map))
    print("item num: ", len(item_map))
    print("item with image num: ", image_business_count)
    print("review num: ", review_count)
    print("review with helpful vote num: ", helpful_review_count)

    conn.close()
    if os.path.exists(db_path):
        os.remove(db_path)


def build_default_paths():
    dataset_root = os.path.join("datasets", "Yelp")
    json_root = os.path.join(dataset_root, "Yelp-JSON", "Yelp JSON", "yelp_dataset")
    photo_root = os.path.join(dataset_root, "Yelp-Photos", "Yelp Photos", "yelp_photos")
    review_path = os.path.join(json_root, "yelp_academic_dataset_review.json")
    business_path = os.path.join(json_root, "yelp_academic_dataset_business.json")
    photo_path = os.path.join(photo_root, "photos.json")
    photos_dir = os.path.join(photo_root, "photos")
    return review_path, business_path, photo_path, photos_dir


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--review_path",
        type=str,
        default="",
        help="Optional review file path. Defaults to datasets/Yelp/.../yelp_academic_dataset_review.json",
    )
    parser.add_argument(
        "--business_path",
        type=str,
        default="",
        help="Optional business file path. Defaults to datasets/Yelp/.../yelp_academic_dataset_business.json",
    )
    parser.add_argument(
        "--photo_path",
        type=str,
        default="",
        help="Optional photo metadata path. Defaults to datasets/Yelp/.../photos.json",
    )
    parser.add_argument(
        "--photos_dir",
        type=str,
        default="",
        help="Optional photo directory. Defaults to datasets/Yelp/.../photos",
    )
    parser.add_argument(
        "--max_photos_per_business",
        type=int,
        default=5,
        help="Maximum number of business photos stored in meta_item.csv",
    )
    args = parser.parse_args()

    default_review_path, default_business_path, default_photo_path, default_photos_dir = build_default_paths()
    review_path = args.review_path or default_review_path
    business_path = args.business_path or default_business_path
    photo_path = args.photo_path or default_photo_path
    photos_dir = args.photos_dir or default_photos_dir
    dataset_name = "Yelp"

    if not os.path.exists(review_path):
        raise FileNotFoundError(f"review file not found: {review_path}")
    if not os.path.exists(business_path):
        raise FileNotFoundError(f"business file not found: {business_path}")
    if photo_path and not os.path.exists(photo_path):
        print(f"[WARN] photo metadata file not found, continue without photos: {photo_path}")
        photo_path = ""
    if photos_dir and not os.path.exists(photos_dir):
        print(f"[WARN] photo directory not found, continue without images: {photos_dir}")
        photos_dir = ""

    print(f"dataset: {dataset_name}")
    print(f"review_path: {review_path}")
    print(f"business_path: {business_path}")
    print(f"photo_path: {photo_path}")
    print(f"photos_dir: {photos_dir}")
    prepare(
        review_path=review_path,
        business_path=business_path,
        photo_path=photo_path,
        photos_dir=photos_dir,
        dataset_name=dataset_name,
        max_photos_per_business=args.max_photos_per_business,
    )
