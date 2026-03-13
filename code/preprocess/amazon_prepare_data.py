import gzip
import json
import os
import argparse
import pandas as pd
import numpy as np
from collections import defaultdict
from tqdm import tqdm
import time


def parse(path):
  g = gzip.open(path, 'r')
  for l in g:
    yield json.loads(l)


def getDF(path):
  i = 0
  df = {}
  for d in parse(path):
    df[i] = d
    i += 1
  return pd.DataFrame.from_dict(df, orient='index')


def save_to_json(data, filename):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)


def get_dataset_name_from_path(inter_path: str) -> str:
  """
  Extract the dataset name from a path like
  'datasets/Industrial_and_Scientific/Industrial_and_Scientific_5.json.gz'.
  If the path does not contain 'datasets', fall back to the filename stem.
  """
  norm = inter_path.replace('\\', '/')
  parts = norm.split('/')
  dataset_name = None
  if 'datasets' in parts:
    idx = parts.index('datasets')
    if idx + 1 < len(parts):
      dataset_name = parts[idx + 1]
  if not dataset_name:
    dataset_name = os.path.splitext(os.path.basename(inter_path))[0]
  return dataset_name


def prepare(inter_path, meta_path):
  # Resolve dataset name and create outputs/<dataset_name>/.
  dataset_name = get_dataset_name_from_path(inter_path)
  output_dir = os.path.join('outputs', dataset_name)
  os.makedirs(output_dir, exist_ok=True)
  print(f"Output directory: {output_dir}")

  print("Loading review data...")
  df = getDF(inter_path)
  print("Loading item metadata...")
  meta_df = getDF(meta_path)
  print("Building user and item mappings...")

  user_map, item_map = {}, {}
  interactions = defaultdict(list)

  # Build user_map and item_map.
  for user_id in df['reviewerID'].unique():
    if user_id not in user_map:
      user_map[user_id] = len(user_map) + 1
  for item_id in df['asin'].unique():
    if item_id not in item_map:
      item_map[item_id] = len(item_map) + 1

  # Collect interactions and sort them by time when writing files.
  print("Building interaction sequences...")
  for _, row in tqdm(df.iterrows(), total=len(df), desc="interactions"):
    user_id = user_map[row['reviewerID']]
    item_id = item_map[row['asin']]
    timestamp = row['unixReviewTime']
    interactions[user_id].append((item_id, timestamp))

  # Save user_map / item_map.
  print("Saving user_map.json and item_map.json ...")
  save_to_json(user_map, os.path.join(output_dir, 'user_map.json'))
  save_to_json(item_map, os.path.join(output_dir, 'item_map.json'))

  # history.csv: each line contains user_id and time-sorted item sequence.
  print("Writing history.csv ...")
  history_path = os.path.join(output_dir, 'history.csv')
  with open(history_path, 'w') as f:
    f.write("user_id,items\n")
    for user_id, items in tqdm(sorted(interactions.items()), desc="history"):
      items_sorted = sorted(items, key=lambda x: x[1])
      item_ids = [item[0] for item in items_sorted]
      items_str = ','.join(map(str, item_ids))
      f.write(f"{user_id} {items_str}\n")

  # interact.csv: all (user_id, item_id, timestamp) tuples.
  print("Writing interact.csv ...")
  interact_path = os.path.join(output_dir, 'interact.csv')
  with open(interact_path, 'w') as f:
    f.write('user_id,item_id,timestamp\n')
    for user_id, items in tqdm(sorted(interactions.items()), desc="interact"):
      items_sorted = sorted(items, key=lambda x: x[1])
      for item_id, timestamp in items_sorted:
        f.write(f"{user_id},{item_id},{timestamp}\n")

  # Item metadata.
  print("Building meta_item.csv ...")
  item_img_cnt = 0
  meta_item_data = []
  for asin, item_id in tqdm(sorted(item_map.items()), desc="meta_item"):
    meta_data = meta_df[meta_df['asin'] == asin]
    if meta_data.empty:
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

    title = meta_data['title'].iloc[0]

    if meta_data['imageURLHighRes'].iloc[0] != []:
      imageURL = meta_data['imageURLHighRes'].iloc[0]
      item_img_cnt += 1
    else:
      imageURL = ""

    if meta_data['feature'].iloc[0] != []:
      feature = meta_data['feature'].iloc[0]
    else:
      feature = ""

    if meta_data['description'].iloc[0] != []:
      description = meta_data['description'].iloc[0]
    else:
      description = ""

    price = meta_data['price'].iloc[0]
    brand = meta_data['brand'].iloc[0]

    meta_item_data.append({
      "item_id": item_id,
      "title": title,
      "imageURL": imageURL,
      "price": price,
      "feature": feature,
      "description": description,
      "brand": brand
    })

  item_item_data_df = pd.DataFrame(
    meta_item_data,
    columns=["item_id", "title", "imageURL", "price", "feature", "description", "brand"]
  )
  item_item_data_df.to_csv(os.path.join(output_dir, 'meta_item.csv'), index=False)

  # Review exports.
  print("Writing review files ...")
  all_review_data = df[['reviewerID', 'asin', 'overall', 'summary', 'reviewText', 'image']].copy()
  all_review_data['user_id'] = all_review_data['reviewerID'].map(user_map)
  all_review_data['item_id'] = all_review_data['asin'].map(item_map)
  triplet_all = all_review_data[['user_id', 'item_id', 'overall', 'summary', 'reviewText', 'image']]
  triplet_all = triplet_all.sort_values(by=['user_id', 'item_id'])
  triplet_all.to_csv(os.path.join(output_dir, 'all_review.csv'), sep=',', index=False)

  all_review_data['reviewText'] = all_review_data['reviewText'].str.replace('\n', ' ', regex=True)
  triplet_all_no_line = all_review_data[['user_id', 'item_id', 'overall', 'summary', 'reviewText', 'image']]
  triplet_all_no_line = triplet_all_no_line.sort_values(by=['user_id', 'item_id'])
  triplet_all_no_line.to_csv(os.path.join(output_dir, 'all_review_no_line.csv'), sep=',', index=False)

  # review filter as have vote
  df_vote = df[df['vote'].notna()].copy()
  review_data_vote = df_vote[['reviewerID', 'asin', 'overall', 'summary', 'reviewText', 'image']].copy()
  review_data_vote['user_id'] = review_data_vote['reviewerID'].map(user_map)
  review_data_vote['item_id'] = review_data_vote['asin'].map(item_map)
  triplet_votes = review_data_vote[['user_id', 'item_id', 'overall', 'summary', 'reviewText', 'image']]
  triplet_votes = triplet_votes.sort_values(by=['user_id', 'item_id'])
  triplet_votes.to_csv(os.path.join(output_dir, 'review_vote.csv'), sep=',', index=False)

  review_data_vote['reviewText'] = review_data_vote['reviewText'].str.replace('\n', ' ', regex=True)
  triplet_votes_no_line = review_data_vote[['user_id', 'item_id', 'overall', 'summary', 'reviewText', 'image']]
  triplet_votes_no_line = triplet_votes_no_line.sort_values(by=['user_id', 'item_id'])
  triplet_votes_no_line.to_csv(os.path.join(output_dir, 'review_vote_no_line.csv'), sep=',', index=False)

  print("user num: ", len(user_map))
  print("item num: ", len(item_map))
  print("item with image num: ", item_img_cnt)
  print("review num: ", len(df))
  print("review with image num: ", len(triplet_votes[triplet_votes['image'].notna()]))


def build_default_paths(dataset):
  dataset = str(dataset).strip()
  inter_path = os.path.join('datasets', dataset, f'{dataset}_5.json.gz')
  meta_path = os.path.join('datasets', dataset, f'meta_{dataset}.json.gz')
  return inter_path, meta_path


if __name__ == '__main__':
  parser = argparse.ArgumentParser()
  parser.add_argument(
    '--dataset',
    type=str,
    default='Office_Products',
        help='Dataset name, e.g. Office_Products / Video_Games / Industrial_and_Scientific'
  )
  parser.add_argument(
    '--inter_path',
    type=str,
    default='',
        help='Optional interaction file path. Defaults to datasets/<dataset>/<dataset>_5.json.gz'
  )
  parser.add_argument(
    '--meta_path',
    type=str,
    default='',
        help='Optional metadata file path. Defaults to datasets/<dataset>/meta_<dataset>.json.gz'
  )
  args = parser.parse_args()

  default_inter_path, default_meta_path = build_default_paths(args.dataset)
  inter_path = args.inter_path or default_inter_path
  meta_path = args.meta_path or default_meta_path

  if not os.path.exists(inter_path):
    raise FileNotFoundError(f'inter file not found: {inter_path}')
  if not os.path.exists(meta_path):
    raise FileNotFoundError(f'meta file not found: {meta_path}')

  print(f'dataset: {args.dataset}')
  print(f'inter_path: {inter_path}')
  print(f'meta_path: {meta_path}')
  prepare(inter_path, meta_path)
