import argparse
import ast
import json
import os
from collections import defaultdict

import pandas as pd
from tqdm import tqdm


def save_to_json(data, filename):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)


def parse_dict_like(value):
    if pd.isna(value) or value == "":
        return {}
    if isinstance(value, dict):
        return value
    try:
        return ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return {}


def get_dataset_name_from_path(review_path: str) -> str:
    norm = review_path.replace('\\', '/')
    parts = norm.split('/')
    if 'datasets' in parts:
        idx = parts.index('datasets')
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return os.path.splitext(os.path.basename(review_path))[0]


def build_user_key(author_dict, fallback_review_id):
    author_id = str(author_dict.get('id', '')).strip()
    if author_id:
        return author_id

    username = str(author_dict.get('username', '')).strip()
    location = str(author_dict.get('location', '')).strip()
    if username and location:
        return f"{username}@@{location}"
    if username:
        return username
    return f"anonymous_{fallback_review_id}"


def prepare(review_path, offering_path, dataset_name='TripAdvisor'):
    output_dir = os.path.join('outputs', dataset_name)
    os.makedirs(output_dir, exist_ok=True)
    print(f"Output directory: {output_dir}")

    print("Loading review data...")
    review_df = pd.read_csv(review_path)
    print("Loading offering metadata...")
    offering_df = pd.read_csv(offering_path)

    print("Parsing author and rating fields...")
    review_df['author_dict'] = review_df['author'].apply(parse_dict_like)
    review_df['ratings_dict'] = review_df['ratings'].apply(parse_dict_like)
    review_df['user_key'] = review_df.apply(
        lambda row: build_user_key(row['author_dict'], row['id']),
        axis=1
    )
    review_df['offering_key'] = review_df['offering_id'].astype(str)
    review_df['timestamp'] = pd.to_datetime(review_df['date'], errors='coerce')
    review_df['unix_timestamp'] = (
        review_df['timestamp'].astype('int64') // 10 ** 9
    ).where(review_df['timestamp'].notna(), 0).astype('int64')
    review_df['overall'] = review_df['ratings_dict'].apply(
        lambda x: x.get('overall', '') if isinstance(x, dict) else ''
    )

    user_map = {
        user_key: idx
        for idx, user_key in enumerate(sorted(review_df['user_key'].unique()), start=1)
    }
    item_map = {
        item_key: idx
        for idx, item_key in enumerate(sorted(review_df['offering_key'].unique(), key=lambda x: int(x)), start=1)
    }

    print("Mapping user_id and item_id...")
    review_df['user_id'] = review_df['user_key'].map(user_map)
    review_df['item_id'] = review_df['offering_key'].map(item_map)

    interactions = defaultdict(list)
    print("Building interaction sequences...")
    interaction_rows = review_df[['user_id', 'item_id', 'unix_timestamp']]
    for _, row in tqdm(interaction_rows.iterrows(), total=len(interaction_rows), desc="interactions"):
        interactions[int(row['user_id'])].append((int(row['item_id']), int(row['unix_timestamp'])))

    save_to_json(user_map, os.path.join(output_dir, 'user_map.json'))
    save_to_json(item_map, os.path.join(output_dir, 'item_map.json'))

    history_path = os.path.join(output_dir, 'history.csv')
    print("Writing history.csv ...")
    with open(history_path, 'w') as f:
        f.write("user_id,items\n")
        for user_id, items in tqdm(sorted(interactions.items()), desc="history"):
            items_sorted = sorted(items, key=lambda x: x[1])
            item_ids = [item_id for item_id, _ in items_sorted]
            f.write(f"{user_id} {','.join(map(str, item_ids))}\n")

    interact_path = os.path.join(output_dir, 'interact.csv')
    print("Writing interact.csv ...")
    with open(interact_path, 'w') as f:
        f.write('user_id,item_id,timestamp\n')
        for user_id, items in tqdm(sorted(interactions.items()), desc="interact"):
            for item_id, timestamp in sorted(items, key=lambda x: x[1]):
                f.write(f"{user_id},{item_id},{timestamp}\n")

    offering_df['offering_key'] = offering_df['id'].astype(str)
    offering_df['address_dict'] = offering_df['address'].apply(parse_dict_like)
    offering_df['details_dict'] = offering_df['details'].apply(parse_dict_like)
    offering_df = offering_df.drop_duplicates(subset=['offering_key'], keep='first')
    offering_lookup = offering_df.set_index('offering_key')

    meta_item_data = []
    print("Building meta_item.csv ...")
    for offering_key, item_id in tqdm(sorted(item_map.items(), key=lambda x: x[1]), desc="meta_item"):
        if offering_key not in offering_lookup.index:
            meta_item_data.append({
                "item_id": item_id,
                "title": "",
                "imageURL": "",
                "price": "",
                "feature": [],
                "description": [],
                "brand": ""
            })
            continue

        row = offering_lookup.loc[offering_key]
        address = row['address_dict'] if isinstance(row['address_dict'], dict) else {}
        details = row['details_dict'] if isinstance(row['details_dict'], dict) else {}

        feature = [f"{k}: {v}" for k, v in details.items() if pd.notna(v) and str(v).strip()]
        description = [
            f"hotel_class: {row['hotel_class']}",
            f"region_id: {row['region_id']}",
            f"url: {row['url']}",
            f"phone: {row['phone']}",
            f"type: {row['type']}",
        ]
        description.extend(
            f"{k}: {v}" for k, v in address.items() if pd.notna(v) and str(v).strip()
        )

        meta_item_data.append({
            "item_id": item_id,
            "title": row['name'],
            "imageURL": "",
            "price": "",
            "feature": feature,
            "description": description,
            "brand": row['type']
        })

    meta_item_df = pd.DataFrame(
        meta_item_data,
        columns=["item_id", "title", "imageURL", "price", "feature", "description", "brand"]
    )
    meta_item_df.to_csv(os.path.join(output_dir, 'meta_item.csv'), index=False)

    print("Writing review files ...")
    review_export = review_df[['user_id', 'item_id', 'overall', 'title', 'text']].copy()
    review_export = review_export.rename(columns={'title': 'summary', 'text': 'reviewText'})
    review_export['image'] = ""
    review_export = review_export.sort_values(by=['user_id', 'item_id'])
    review_export.to_csv(os.path.join(output_dir, 'all_review.csv'), index=False)

    review_export_no_line = review_export.copy()
    review_export_no_line['reviewText'] = (
        review_export_no_line['reviewText']
        .fillna('')
        .astype(str)
        .str.replace('\n', ' ', regex=True)
    )
    review_export_no_line.to_csv(os.path.join(output_dir, 'all_review_no_line.csv'), index=False)

    review_vote_df = review_df[
        review_df['num_helpful_votes'].fillna(0).astype(str).str.replace(',', '', regex=False).astype(float) > 0
    ].copy()
    review_vote_export = review_vote_df[['user_id', 'item_id', 'overall', 'title', 'text']].copy()
    review_vote_export = review_vote_export.rename(columns={'title': 'summary', 'text': 'reviewText'})
    review_vote_export['image'] = ""
    review_vote_export = review_vote_export.sort_values(by=['user_id', 'item_id'])
    review_vote_export.to_csv(os.path.join(output_dir, 'review_vote.csv'), index=False)

    review_vote_export_no_line = review_vote_export.copy()
    review_vote_export_no_line['reviewText'] = (
        review_vote_export_no_line['reviewText']
        .fillna('')
        .astype(str)
        .str.replace('\n', ' ', regex=True)
    )
    review_vote_export_no_line.to_csv(os.path.join(output_dir, 'review_vote_no_line.csv'), index=False)

    print("user num: ", len(user_map))
    print("item num: ", len(item_map))
    print("review num: ", len(review_df))
    print("review with helpful vote num: ", len(review_vote_df))


def build_default_paths(dataset_name):
    dataset_root = os.path.join('datasets', dataset_name, 'archive')
    review_path = os.path.join(dataset_root, 'reviews.csv')
    offering_path = os.path.join(dataset_root, 'offerings.csv')
    return review_path, offering_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--dataset',
        type=str,
        default='TripAdvisor',
        help='Dataset name. Default: TripAdvisor'
    )
    parser.add_argument(
        '--review_path',
        type=str,
        default='',
        help='Optional review file path. Defaults to datasets/<dataset>/archive/reviews.csv'
    )
    parser.add_argument(
        '--offering_path',
        type=str,
        default='',
        help='Optional offering file path. Defaults to datasets/<dataset>/archive/offerings.csv'
    )
    args = parser.parse_args()

    default_review_path, default_offering_path = build_default_paths(args.dataset)
    review_path = args.review_path or default_review_path
    offering_path = args.offering_path or default_offering_path
    dataset_name = args.dataset or get_dataset_name_from_path(review_path)

    if not os.path.exists(review_path):
        raise FileNotFoundError(f'review file not found: {review_path}')
    if not os.path.exists(offering_path):
        raise FileNotFoundError(f'offering file not found: {offering_path}')

    print(f'dataset: {dataset_name}')
    print(f'review_path: {review_path}')
    print(f'offering_path: {offering_path}')
    prepare(review_path, offering_path, dataset_name=dataset_name)
