import pandas as pd
import argparse
import os
import shutil
import sys
import ast
from tqdm import tqdm
import json
import random
import math
import glob
import re
import hashlib
from urllib.parse import urlparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from attribute_feature import extract_attribute_feature
from review_feature import extract_review_feature
from image_feature import extract_image_feature

DEFAULT_DATASET = "amazon_industrial_and_scientific"
_ATTRIBUTE_STOPWORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'but', 'by', 'for', 'from', 'in',
    'is', 'it', 'its', 'of', 'on', 'or', 'that', 'the', 'their', 'this', 'to',
    'with', 'into', 'through', 'about', 'over', 'under', 'includes', 'include',
    'item', 'product', 'features', 'feature', 'description', 'brand'
}


def _format_user_top_pct_value(user_top_pct) -> str:
    try:
        pct_tag = str(user_top_pct).strip()
    except Exception:
        pct_tag = "100.0"
    if re.fullmatch(r"\d+", pct_tag):
        return f"{pct_tag}.0"
    return pct_tag


def _format_experiment_tag(user_top_pct, recommended_item_topk) -> str:
    try:
        topk_tag = str(int(recommended_item_topk))
    except Exception:
        topk_tag = "10"
    return f"top{topk_tag}"


def _with_dataset_subdir(path: str, dataset: str, user_top_pct=None, recommended_item_topk=None) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if root == "data/":
                if tail == dataset or tail.startswith(dataset + "/"):
                    return p
                candidate = f"{root}{dataset}/{tail}"
                if os.path.exists(p) and (not os.path.exists(candidate)):
                    return p
                return candidate

            pct_tag = _format_user_top_pct_value(user_top_pct) if user_top_pct is not None else "100.0"
            exp_tag = _format_experiment_tag(user_top_pct, recommended_item_topk)
            if (
                tail == dataset
                or tail.startswith(dataset + "/")
                and (
                    tail == f"{dataset}/{pct_tag}/{exp_tag}"
                    or tail.startswith(f"{dataset}/{pct_tag}/{exp_tag}/")
                )
            ):
                return p
            if tail == dataset or tail.startswith(dataset + "/"):
                after_dataset = tail[len(dataset):].lstrip("/")
                candidate = f"{root}{dataset}/{pct_tag}/{exp_tag}"
                if after_dataset:
                    candidate += f"/{after_dataset}"
            else:
                candidate = f"{root}{dataset}/{pct_tag}/{exp_tag}/{tail}"
            if os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
    return p


def _apply_dataset_paths(args):
    keys = [
        "meta_item_path",
        "review_path",
        "recommendation_file",
        "text_attribute_feature_save_path",
        "num_attribute_feature_save_path",
        "review_feature_save_path_prefix",
        "image_feature_save_path_prefix",
        "review_base_mid_save_path_prefix",
        "review_vision_mid_save_path_prefix",
        "image_vision_mid_save_path_prefix",
        "vision_image_cache_dir",
    ]
    for key in keys:
        if hasattr(args, key):
            setattr(
                args,
                key,
                _with_dataset_subdir(
                    getattr(args, key),
                    args.dataset,
                    args.user_top_pct,
                    args.recommended_item_topk,
                ),
            )


def _resolve_recommendation_file(path: str, dataset: str, recommended_item_topk: int, rec_model: str = "sasrec") -> str:
    candidates = []
    if path:
        candidates.append(path)
    topk_tag = str(int(recommended_item_topk))
    candidates.extend([
        os.path.join("data", dataset, f"{dataset}_{rec_model}_top{topk_tag}.txt"),
        os.path.join("data", dataset, f"{dataset}_top{topk_tag}.txt"),
        os.path.join("data", dataset, f"{dataset.lower()}_{rec_model}_top{topk_tag}.txt"),
        os.path.join("data", dataset, f"{dataset.lower()}_top{topk_tag}.txt"),
        os.path.join("data", dataset, f"top{topk_tag}.txt"),
    ])
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if os.path.exists(candidate):
            return candidate
    return path
from api_module3 import call_base_llm, call_vision_llm
from review_feature import get_item_review, filter_review
from item_feature_prompt_template import en_prompt_template
from vllm_offline import OfflineTextLLM, OfflineVisionLLM, VLLMConfig

# ===================== 读取 =====================

def read_meta_item(meta_item_path):
    meta_item_df = pd.read_csv(meta_item_path)
    meta_items = meta_item_df.set_index('item_id')[['title', 'imageURL', 'price', 'feature', 'description', 'brand']].fillna('').to_dict('index')
    return meta_items

def read_review(review_path):
    return pd.read_csv(review_path)


def read_recommendation_data(recommendation_file):
    if not recommendation_file or not os.path.exists(recommendation_file):
        return {}, Counter()
    rec_by_user = {}
    rec_counter = Counter()
    with open(recommendation_file, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) <= 1:
                continue
            try:
                user_id = int(parts[0])
            except ValueError:
                continue
            item_ids = []
            for item_id in parts[1:]:
                try:
                    item_id_int = int(item_id)
                except ValueError:
                    continue
                item_ids.append(item_id_int)
                rec_counter[item_id_int] += 1
            if item_ids:
                rec_by_user[user_id] = item_ids
    return rec_by_user, rec_counter

# ===================== Top 物品筛选 =====================

def _activity_stats(selected_ids, activity_map):
    if not selected_ids:
        return 0.0, 0, 0
    values = [int(activity_map.get(cur_id, 0)) for cur_id in selected_ids]
    return sum(values) / len(values), min(values), max(values)

def _spread_select(sorted_ids, keep_n):
    if keep_n <= 0:
        return []
    if keep_n >= len(sorted_ids):
        return list(sorted_ids)
    positions = [round(i * (len(sorted_ids) - 1) / max(1, keep_n - 1)) for i in range(keep_n)]
    out, seen = [], set()
    for pos in positions:
        cur_id = sorted_ids[pos]
        if cur_id not in seen:
            out.append(cur_id)
            seen.add(cur_id)
    if len(out) < keep_n:
        for cur_id in sorted_ids:
            if cur_id not in seen:
                out.append(cur_id)
                seen.add(cur_id)
                if len(out) == keep_n:
                    break
    return out


def _select_ids(all_ids, keep_n, activity_map, strategy):
    sorted_ids = sorted(all_ids)
    if keep_n >= len(sorted_ids):
        return set(sorted_ids)
    if strategy == 'range':
        return set(sorted_ids[:keep_n])
    if strategy == 'spread':
        return set(_spread_select(sorted_ids, keep_n))
    coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
    spread_selected = _spread_select(sorted_ids, coverage_n)
    selected = set(spread_selected)
    remaining_ranked = sorted(
        (cur_id for cur_id in sorted_ids if cur_id not in selected),
        key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id)
    )
    for cur_id in remaining_ranked[:keep_n - len(selected)]:
        selected.add(cur_id)
    return selected


def select_top_items(meta_items: dict, item_top_pct: float, strategy: str = 'hybrid', review_df=None, recommendation_counter=None):
    """选择 item_top_pct% 物品。

    strategy:
    - range: 原逻辑，按 item_id 升序取前 X%
    - spread: 在全 ID 范围均匀抽样
    - hybrid: 默认。70% 均匀覆盖 + 30% 活跃度优先
    """
    all_item_ids = sorted(meta_items.keys())
    total = len(all_item_ids)
    keep_n = total if item_top_pct >= 100 else math.ceil(total * max(0.0, item_top_pct) / 100.0)
    item_activity = Counter(review_df['item_id'].tolist()) if review_df is not None and 'item_id' in review_df.columns else Counter()
    kept_item_ids = _select_ids(all_item_ids, keep_n, item_activity, strategy)
    ranked_ids = [item_id for item_id in all_item_ids if item_id in kept_item_ids]
    if recommendation_counter:
        ranked_ids.sort(key=lambda item_id: (-int(recommendation_counter.get(item_id, 0)), item_id))
        recommended_kept = sum(1 for item_id in ranked_ids if recommendation_counter.get(item_id, 0) > 0)
        print(f"[Recommendation] prioritized selected items: recommended_kept={recommended_kept}/{len(ranked_ids)}")
    kept = [(item_id, meta_items[item_id]) for item_id in ranked_ids]
    avg_activity = (sum(item_activity.get(item_id, 0) for item_id in kept_item_ids) / len(kept_item_ids)) if kept_item_ids else 0.0
    print(f"[Top Items] total={total}, keep_pct={item_top_pct}%, keep_count={keep_n}, "
          f"strategy={strategy}, avg_item_activity={avg_activity:.2f}")
    return kept


def compute_top_review_sets(meta_items, review_df, user_top_pct, item_top_pct, strategy='hybrid'):
    all_user_ids = sorted(int(x) for x in review_df['user_id'].dropna().unique().tolist()) if 'user_id' in review_df.columns else []
    user_activity = Counter(int(x) for x in review_df['user_id'].tolist()) if 'user_id' in review_df.columns else Counter()
    total_users = len(all_user_ids)
    keep_users = total_users if user_top_pct >= 100 else math.ceil(total_users * max(0.0, user_top_pct) / 100.0)
    kept_user_ids = _select_ids(all_user_ids, keep_users, user_activity, strategy) if all_user_ids else set()

    all_item_ids = sorted(meta_items.keys())
    item_activity = Counter(int(x) for x in review_df['item_id'].tolist()) if 'item_id' in review_df.columns else Counter()
    total_items = len(all_item_ids)
    keep_items = total_items if item_top_pct >= 100 else math.ceil(total_items * max(0.0, item_top_pct) / 100.0)
    kept_item_ids = _select_ids(all_item_ids, keep_items, item_activity, strategy)

    user_avg_act, user_min_act, user_max_act = _activity_stats(kept_user_ids, user_activity)
    item_avg_act, item_min_act, item_max_act = _activity_stats(kept_item_ids, item_activity)
    print("[Range Check] Users: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
        total_users, user_top_pct, keep_users, strategy, user_avg_act, user_min_act, user_max_act
    ))
    print("[Range Check] Items: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
        total_items, item_top_pct, keep_items, strategy, item_avg_act, item_min_act, item_max_act
    ))
    return kept_user_ids, kept_item_ids, total_users, total_items, keep_users, keep_items


def filter_review_df_by_sets(review_df, kept_user_ids, kept_item_ids):
    if review_df.empty:
        return review_df.copy()
    filtered_df = review_df.copy()
    if kept_user_ids:
        filtered_df = filtered_df[filtered_df['user_id'].astype(int).isin(kept_user_ids)]
    if kept_item_ids is not None and kept_item_ids:
        filtered_df = filtered_df[filtered_df['item_id'].astype(int).isin(kept_item_ids)]
    return filtered_df.copy()


def build_recommended_item_ids(rec_by_user, kept_user_ids, meta_items, recommended_item_topk):
    if not rec_by_user:
        return []
    topk = max(1, int(recommended_item_topk))
    allowed_users = set(int(x) for x in kept_user_ids) if kept_user_ids else set(rec_by_user.keys())
    counter = Counter()
    first_seen = {}
    order = 0
    for user_id in sorted(allowed_users):
        for item_id in rec_by_user.get(user_id, [])[:topk]:
            if item_id not in meta_items:
                continue
            counter[item_id] += 1
            if item_id not in first_seen:
                first_seen[item_id] = order
                order += 1
    ranked_item_ids = sorted(counter.keys(), key=lambda item_id: (-counter[item_id], first_seen[item_id], item_id))
    return ranked_item_ids


def log_recommended_item_range(rec_by_user, kept_user_ids, recommended_item_topk, recommended_item_ids):
    kept_users = sorted(int(x) for x in kept_user_ids) if kept_user_ids else sorted(int(x) for x in rec_by_user.keys())
    topk = max(1, int(recommended_item_topk))
    user_count = len(kept_users)
    theoretical_max = user_count * topk
    unique_count = len(recommended_item_ids or [])
    print(
        "[Range Check] Recommended Items: users={}, topk_per_user={}, "
        "max_candidate_mentions={}, unique_items_after_merge={}".format(
            user_count,
            topk,
            theoretical_max,
            unique_count,
        )
    )


def build_top_review_items(meta_items, filtered_review_df, kept_item_ids, recommendation_counter=None):
    review_item_ids = set(int(x) for x in filtered_review_df['item_id'].dropna().unique().tolist()) if 'item_id' in filtered_review_df.columns else set()
    selected_ids = [item_id for item_id in sorted(meta_items.keys()) if item_id in kept_item_ids and item_id in review_item_ids]
    if recommendation_counter:
        selected_ids.sort(key=lambda item_id: (-int(recommendation_counter.get(item_id, 0)), item_id))
    print(f"[Top Review Items] items_after_user_item_intersection={len(selected_ids)}")
    return [(item_id, meta_items[item_id]) for item_id in selected_ids]


def build_items_from_recommendations(meta_items, recommended_item_ids, review_df=None):
    if not recommended_item_ids:
        return []
    review_item_ids = None
    if review_df is not None and 'item_id' in review_df.columns:
        review_item_ids = set(int(x) for x in review_df['item_id'].dropna().unique().tolist())
    selected_ids = []
    for item_id in recommended_item_ids:
        if item_id not in meta_items:
            continue
        if review_item_ids is not None and item_id not in review_item_ids:
            continue
        selected_ids.append(item_id)
    return [(item_id, meta_items[item_id]) for item_id in selected_ids]


def _item_review_count_map(review_df):
    if review_df is None or review_df.empty or 'item_id' not in review_df.columns:
        return Counter()
    item_ids = pd.to_numeric(review_df['item_id'], errors='coerce').dropna().astype(int).tolist()
    return Counter(item_ids)


def _cap_load(raw_count, max_samples):
    raw_count = max(0, int(raw_count or 0))
    max_samples = int(max_samples or 0)
    if max_samples > 0:
        return min(raw_count, max_samples)
    return raw_count


def _estimate_item_review_chunk_load(item_id, review_count_map, max_review_samples):
    return _cap_load(review_count_map.get(int(item_id), 0), max_review_samples)


def _estimate_item_image_chunk_load(meta_item, item_image_max_num):
    image_count = len(_safe_item_image_urls(meta_item.get('imageURL', '')))
    return _cap_load(image_count, item_image_max_num)


def _rebalance_items_for_chunking(items, save_step, load_fn, stage_name, load_label):
    """
    Spread heavy items across saved chunks more evenly.

    Module3 chunk runtime is dominated by sampled reviews or image counts rather
    than by the raw number of items. If high-load items cluster early, the first
    chunk can take much longer than later chunks.
    """
    pairs = list(items or [])
    if not pairs or save_step <= 0 or len(pairs) <= save_step:
        return pairs

    chunk_n = max(1, math.ceil(len(pairs) / save_step))
    chunk_sizes = [save_step] * chunk_n
    chunk_sizes[-1] = len(pairs) - save_step * (chunk_n - 1)

    ranked = sorted(
        pairs,
        key=lambda pair: (-int(load_fn(pair)), int(pair[0])),
    )

    buckets = [[] for _ in range(chunk_n)]
    bucket_loads = [0] * chunk_n
    for pair in ranked:
        available = [idx for idx in range(chunk_n) if len(buckets[idx]) < chunk_sizes[idx]]
        target_idx = min(
            available,
            key=lambda idx: (bucket_loads[idx], len(buckets[idx]), idx),
        )
        buckets[target_idx].append(pair)
        bucket_loads[target_idx] += max(0, int(load_fn(pair)))

    rebalanced = []
    for bucket in buckets:
        bucket.sort(key=lambda pair: int(pair[0]))
        rebalanced.extend(bucket)

    if chunk_n > 1:
        load_preview = ", ".join(str(load) for load in bucket_loads[:10])
        if len(bucket_loads) > 10:
            load_preview += ", ..."
        print(f"[{stage_name}] rebalanced chunk loads ({load_label}): {load_preview}")
    return rebalanced


def _maybe_rebalance_items_for_chunking(
    items,
    save_step,
    start_idx,
    save_path_prefix,
    save_path_suffix,
    load_fn,
    stage_name,
    load_label,
):
    pairs = list(items or [])
    if not pairs:
        return pairs

    if start_idx > 0:
        print(f"[{stage_name}] resume detected from index {start_idx + 1}, keep original item order")
        return pairs

    existing_chunks = _discover_chunks(save_path_prefix, save_path_suffix)
    if existing_chunks:
        print(f"[{stage_name}] existing chunk files detected ({len(existing_chunks)}), keep original item order")
        return pairs

    return _rebalance_items_for_chunking(pairs, save_step, load_fn, stage_name, load_label)


def compute_top_user_ids(review_df, user_top_pct, strategy='hybrid'):
    all_user_ids = sorted(int(x) for x in review_df['user_id'].dropna().unique().tolist()) if 'user_id' in review_df.columns else []
    user_activity = Counter(int(x) for x in review_df['user_id'].tolist()) if 'user_id' in review_df.columns else Counter()
    total_users = len(all_user_ids)
    keep_users = total_users if user_top_pct >= 100 else math.ceil(total_users * max(0.0, user_top_pct) / 100.0)
    kept_user_ids = _select_ids(all_user_ids, keep_users, user_activity, strategy) if all_user_ids else set()
    user_avg_act, user_min_act, user_max_act = _activity_stats(kept_user_ids, user_activity)
    print("[Range Check] Users: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
        total_users, user_top_pct, keep_users, strategy, user_avg_act, user_min_act, user_max_act
    ))
    return kept_user_ids

# ===================== 属性特征（直接计算） =====================


def _build_attribute_refine_prompt(meta_item, raw_text_feature):
    title = str(meta_item.get('title', '') or '').strip()
    raw_text_feature = str(raw_text_feature or '').strip() or '(empty)'
    template = random.choice(en_prompt_template['attribute_refine'])
    return template.format(title=title, raw_text_feature=raw_text_feature)


def get_feature_directly(meta_items):
    num_features, text_features = dict(), dict()
    for item_id, meta_item in meta_items.items():
        num_feature, text_feature = extract_attribute_feature(meta_item)
        num_features[item_id] = num_feature
        text_features[item_id] = text_feature
    return num_features, text_features


def rewrite_attribute_features(meta_items, text_features, args, ordered_item_ids=None, save_path=None):
    if not text_features:
        return text_features

    rewritten = {}
    if not ordered_item_ids:
        ordered_item_ids = sorted(text_features.keys())

    start_idx = max(0, int(getattr(args, 'item_attribute_start_idx', 0) or 0))
    if start_idx >= len(ordered_item_ids):
        print(f"[Warning] attribute items size={len(ordered_item_ids)}, start_idx={start_idx} out of range, skip rewrite.")
        return rewritten

    step = max(1, int(args.save_step or len(ordered_item_ids) or 1))
    path_prefix = _attribute_feature_path_prefix(save_path, args.feature_save_path_suffix) if save_path else None
    llm = _get_offline_text_llm(args) if args.text_infer_backend == 'vllm' else None

    total_to_run = len(ordered_item_ids) - start_idx
    total_chunks = math.ceil(total_to_run / step)
    print(f"[ATTRIBUTE] run plan: total_items={total_to_run}, save_step={step}, total_chunks={total_chunks}, range=[{start_idx+1},{len(ordered_item_ids)}]")

    for start in range(start_idx, len(ordered_item_ids), step):
        end = min(start + step, len(ordered_item_ids))
        chunk_ids = ordered_item_ids[start:end]
        prompts = []
        prompt_item_ids = []
        for item_id in chunk_ids:
            raw_feature = str(text_features.get(item_id, '') or '').strip()
            if not raw_feature:
                rewritten[item_id] = ''
                continue
            prompt_item_ids.append(item_id)
            prompts.append(_build_attribute_refine_prompt(meta_items.get(item_id, {}), raw_feature))

        if prompts:
            if args.text_infer_backend == 'vllm':
                outputs = llm.generate_texts(
                    prompts,
                    max_new_tokens=args.vllm_feature_max_tokens,
                    batch_size=args.vllm_batch_size,
                    desc=f"[ATTRIBUTE][vLLM] rewrite {start+1}-{end}",
                )
            else:
                outputs = []
                for prompt in tqdm(prompts, desc=f'[ATTRIBUTE][API] rewrite {start+1}-{end}'):
                    outputs.append(call_base_llm(args.api_type, prompt))

            for item_id, output in zip(prompt_item_ids, outputs):
                rewritten[item_id] = str(output or '').strip()

        if path_prefix:
            chunk_df = pd.DataFrame(
                [(item_id, str(rewritten.get(item_id, '') or '').replace('\n', r'\n')) for item_id in chunk_ids],
                columns=['item_id', 'feature']
            )
            chunk_path = f'{path_prefix}_{start+1}_{end}.{args.feature_save_path_suffix}'
            os.makedirs(os.path.dirname(chunk_path), exist_ok=True)
            chunk_df.to_csv(chunk_path, index=False)
            print(f'item text attribute feature have saved to {chunk_path}')

    return rewritten

def _attribute_feature_path_prefix(save_path, suffix):
    dot_suffix = f'.{suffix}'
    if save_path.endswith(dot_suffix):
        return save_path[:-len(dot_suffix)]
    return save_path


def save_attribute_feature(save_path, features, type, ordered_item_ids=None, save_step=None, save_path_suffix='csv'):
    assert type in ['num', 'text'], f"Item attribute feature type must be in ['num', 'text'], got '{type}'."
    try:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        if type == 'num':
            sorted_features = dict(sorted(features.items()))
            df = pd.DataFrame.from_dict(sorted_features, orient='index').reset_index(names=['item_id'])
            path_prefix = _attribute_feature_path_prefix(save_path, save_path_suffix)
            end_idx = len(ordered_item_ids) if ordered_item_ids else len(df)
            final_path = f'{path_prefix}_1_{end_idx}.{save_path_suffix}'
            df.to_csv(final_path, index=False)
            print(f'item {type} attribute feature have saved to {final_path}')
        else:  # text
            if not ordered_item_ids:
                ordered_item_ids = sorted(features.keys())
            step = max(1, int(save_step or len(ordered_item_ids) or 1))
            path_prefix = _attribute_feature_path_prefix(save_path, save_path_suffix)
            total = len(ordered_item_ids)
            for start in range(0, total, step):
                end = min(start + step, total)
                chunk_ids = ordered_item_ids[start:end]
                df = pd.DataFrame(
                    [(item_id, str(features.get(item_id, '') or '').replace('\n', r'\n')) for item_id in chunk_ids],
                    columns=['item_id', 'feature']
                )
                chunk_path = f'{path_prefix}_{start+1}_{end}.{save_path_suffix}'
                df.to_csv(chunk_path, index=False)
                print(f'item {type} attribute feature have saved to {chunk_path}')
    except Exception as e:
        raise RuntimeError(f'there is a problem when write item {type} attribute feature: {e}') from e

# ===================== LLM 特征（评论/图片） =====================

def get_feature_with_llm_slice(items_slice, api_type, image_max_num, type, args, review_df=None):
    """
    items_slice: list[(item_id, meta_item dict)]
    type: 'review' | 'image'
    """
    assert type in ['review', 'image'], f"LLM feature type must be in ['review', 'image'], got '{type}'."
    features = dict()
    if not items_slice:
        return features
    for item_id, meta_item in tqdm(items_slice, desc=f'get item {type} feature: {len(items_slice)} items'):
        item_title = meta_item['title']
        if type == 'review':
            feature = extract_review_feature(
                review_df,
                item_id,
                item_title,
                api_type,
                image_max_num,
                max_review_samples=args.item_review_max_samples,
                sample_strategy=args.item_review_sample_strategy,
            )
        else:  # image
            image_urls = meta_item['imageURL']
            if image_urls != '':
                image_urls = ast.literal_eval(image_urls)
                feature = extract_image_feature(item_title, image_urls[:image_max_num], api_type)
            else:
                feature = ''
        features[item_id] = feature
    return features

def get_feature_with_llm_slice_parallel(items_slice, api_type, image_max_num, type, num_workers, args, review_df=None):
    assert type in ['review', 'image'], f"LLM feature type must be in ['review', 'image'], got '{type}'."
    if not items_slice:
        return {}

    def worker(x):
        item_id, meta_item = x
        item_title = meta_item['title']
        if type == 'review':
            feature = extract_review_feature(
                review_df,
                item_id,
                item_title,
                api_type,
                image_max_num,
                max_review_samples=args.item_review_max_samples,
                sample_strategy=args.item_review_sample_strategy,
            )
        else:
            image_urls = meta_item['imageURL']
            if image_urls != '':
                image_urls = ast.literal_eval(image_urls)
                feature = extract_image_feature(item_title, image_urls[:image_max_num], api_type)
            else:
                feature = ''
        return item_id, feature

    results = _run_in_workers(
        inputs=items_slice,
        worker_fn=worker,
        num_workers=num_workers,
        desc=f'get item {type} feature: {len(items_slice)} items'
    )
    return {item_id: feature for item_id, feature in results}

def batch_save_feature(features, save_path_prefix, save_path_suffix, start_idx, end_idx, type):
    assert type in ['review', 'image'], f"Batch saved item feature type must be in ['review', 'image'], got '{type}'."
    try:
        save_path = f'{save_path_prefix}_{start_idx+1}_{end_idx}.{save_path_suffix}'  # 1-based 命名
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        df = pd.DataFrame(list(features.items()), columns=['item_id', 'feature'])
        df['feature'] = df['feature'].str.replace('\n', r'\n')
        df.to_csv(save_path, index=False)
        print(f'item {type} feature have saved to {save_path}')
    except Exception as e:
        raise RuntimeError(f'there is a problem when write item {type} feature: {e}') from e

def get_and_save_feature_with_llm(top_items, args, type, review_df=None):
    """
    从 item_*_start_idx 开始，一直跑到 top_items 末尾，按 save_step 分片保存。
    top_items: 经过 top% 过滤、按 item_id 升序的 list[(item_id, meta_item)]
    """
    assert type in ['review', 'image'], f"Item feature acquisition type must be in ['review', 'image'], got '{type}'."
    start_idx = getattr(args, f'item_{type}_start_idx')
    end_idx_total = len(top_items)
    save_step = args.save_step

    if start_idx >= end_idx_total:
        print(f"[Warning] top_items size={end_idx_total}, start_idx={start_idx} out of range, skip get for {type}.")
        return

    for current_start_idx in range(start_idx, end_idx_total, save_step):
        current_end_idx = min(current_start_idx + save_step, end_idx_total)

        items_slice = top_items[current_start_idx:current_end_idx]
        if type == 'review':
            features = get_feature_with_llm_slice_parallel(
                items_slice=items_slice,
                api_type=args.api_type,
                image_max_num=args.review_image_max_num,
                type='review',
                num_workers=args.num_workers,
                args=args,
                review_df=review_df
            )
        else:
            features = get_feature_with_llm_slice_parallel(
                items_slice=items_slice,
                api_type=args.api_type,
                image_max_num=args.item_image_max_num,
                type='image',
                num_workers=args.num_workers,
                args=args,
                review_df=None
            )

        save_path_prefix = getattr(args, f'{type}_feature_save_path_prefix')
        batch_save_feature(
            features,
            save_path_prefix=save_path_prefix,
            save_path_suffix=args.feature_save_path_suffix,
            start_idx=current_start_idx,
            end_idx=current_end_idx,
            type=type
        )

# ===================== 串行 API 流水线（按 module2 风格） =====================

def _json_dumps(v):
    return json.dumps(v, ensure_ascii=False)

def _json_loads(v, default):
    if pd.isna(v):
        return default
    if isinstance(v, str):
        try:
            return json.loads(v)
        except Exception:
            return default
    return default


def _clean_feature_snippet(text: str) -> str:
    text = '' if text is None else str(text)
    text = text.replace('\\n', '\n').replace('\r', '\n').strip()
    if not text:
        return ''
    text = re.sub(r'\s+', ' ', text).strip()
    lower = text.lower()
    if lower in {'n/a', 'na', 'none', 'null'}:
        return ''
    if re.search(r'[\u4e00-\u9fff]', text):
        return ''

    # Drop obvious meta/output-format leakage.
    meta_markers = (
        'stable feature:',
        'the item is ',
        'the product is ',
        'the review mentions',
        'the review indicates',
        'the movie is ',
        'this movie',
        'this film',
        'this dvd',
        'this vhs',
    )
    for marker in meta_markers:
        if lower.startswith(marker):
            return ''

    # Filter generic evaluation-only text and review/purchase chatter.
    weak_patterns = (
        r'\bgood quality\b',
        r'\bgreat quality\b',
        r'\baverage quality\b',
        r'\bworth buying\b',
        r'\bworth watching\b',
        r'\bgood product\b',
        r'\bgreat product\b',
        r'\bnice little movie\b',
        r'\bmust-see film\b',
        r'\bdecent replayability\b',
        r'\bno issues with playback\b',
        r'\bworks well\b',
        r'\bfast shipping\b',
        r'\bdelivery\b',
        r'\bseller\b',
    )
    if any(re.search(pattern, lower) for pattern in weak_patterns):
        return ''

    words = text.split()
    if len(words) < 2 or len(text) < 8:
        return ''

    # Drop ultra-generic tag-like fragments.
    generic_fragments = {
        'ending', 'episode', 'format', 'photography', 'functionality',
        'writing quality', 'film quality', 'video quality',
        'historical content', 'digital download', 'epic story',
        'level of detail', '3d format', '3d images',
    }
    if lower in generic_fragments:
        return ''

    # Long outputs are typically review/story summaries rather than features.
    if len(words) > 60:
        return ''

    # Prefer sentence-like snippets; remove leading bullets.
    text = re.sub(r'^[\-\*\u2022#\s]+', '', text).strip(" \"'")
    if not text:
        return ''
    return text


def _clean_review_feature_summary(text: str) -> str:
    text = '' if text is None else str(text)
    text = text.replace('\\n', '\n').replace('\r', '\n').strip()
    if not text:
        return ''
    text = re.sub(r'\s+', ' ', text).strip()
    lower = text.lower()
    if lower in {'n/a', 'na', 'none', 'null'}:
        return ''
    if re.search(r'[\u4e00-\u9fff]', text):
        return ''

    meta_markers = (
        'summary:',
        'review summary:',
        'based on the review features',
        'based on review features',
        'the review features show',
        'the extracted features indicate',
    )
    for marker in meta_markers:
        if lower.startswith(marker):
            text = text[len(marker):].lstrip(" :,-")
            lower = text.lower()

    weak_patterns = (
        r'\bgood quality\b',
        r'\bgreat quality\b',
        r'\bexcellent movie\b',
        r'\bworth buying\b',
        r'\bworth watching\b',
        r'\bmust-see\b',
        r'\bworks well\b',
        r'\bgripping\b',
        r'\bengaging\b',
        r'\bthought-provoking\b',
        r'\bdo not disappoint\b',
        r'\bgreat production values\b',
        r'\bspectacular performance\b',
        r'\bexcellent acting\b',
        r'\bgood acting\b',
        r'\bwell-written\b',
        r'\bbeautiful cinematography\b',
        r'\bhighly recommended\b',
        r'\boscar-worthy\b',
    )

    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', text) if s.strip()]
    if not sentences:
        sentences = [text]

    kept = []
    seen = set()
    for sentence in sentences:
        sentence_lower = sentence.lower()
        if any(re.search(pattern, sentence_lower) for pattern in weak_patterns):
            continue
        sentence_key = re.sub(r'\W+', ' ', sentence_lower).strip()
        if not sentence_key or sentence_key in seen:
            continue
        seen.add(sentence_key)
        kept.append(sentence)
        if len(kept) >= 2:
            break

    if not kept:
        return ''

    text = ' '.join(kept).strip()
    words = text.split()
    if len(words) > 90:
        text = ' '.join(words[:90]).rstrip(' ,;:')
        if text and text[-1] not in '.!?':
            text += '.'

    if len(text.split()) < 5:
        return ''
    return text

def _safe_item_image_urls(image_urls_raw):
    if (image_urls_raw is None) or (image_urls_raw == ''):
        return []
    if isinstance(image_urls_raw, list):
        return [u for u in image_urls_raw if isinstance(u, str) and u.strip()]
    if isinstance(image_urls_raw, str):
        try:
            parsed = ast.literal_eval(image_urls_raw)
            if not isinstance(parsed, list):
                return []
            return [u for u in parsed if isinstance(u, str) and u.strip()]
        except Exception:
            return []
    return []

def _safe_review_image_urls(image_urls_raw):
    if not isinstance(image_urls_raw, list):
        return []
    return [u for u in image_urls_raw if isinstance(u, str) and u.strip()]


def _cache_path_for_url(image_url: str, cache_dir: str) -> str:
    suffix = os.path.splitext(image_url.split("?")[0])[1].lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        suffix = ".jpg"
    digest = hashlib.md5(image_url.encode("utf-8")).hexdigest()
    return os.path.join(cache_dir, f"{digest}{suffix}")


def _download_image_to_cache(image_url: str, cache_dir: str, timeout: int):
    image_url = str(image_url or "").strip()
    if not image_url:
        return image_url, None, False, ValueError("empty image path")

    parsed = urlparse(image_url)
    is_remote_url = parsed.scheme in {"http", "https"}
    if (not is_remote_url) and os.path.exists(image_url):
        return image_url, image_url, True, None

    try:
        import requests
    except ImportError as exc:
        raise ImportError("requests is required for threaded image prefetch.") from exc

    save_path = _cache_path_for_url(image_url, cache_dir)
    if os.path.exists(save_path):
        return image_url, save_path, True, None

    try:
        response = requests.get(image_url, timeout=timeout)
        response.raise_for_status()
        os.makedirs(cache_dir, exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(response.content)
        return image_url, save_path, False, None
    except Exception as exc:
        return image_url, None, False, exc


def _prefetch_images_to_local(image_urls, args, desc):
    valid_urls = []
    seen = set()
    for url in image_urls:
        if not isinstance(url, str) or not url.strip():
            continue
        if url in seen:
            continue
        seen.add(url)
        valid_urls.append(url)

    if not valid_urls:
        return {}

    print(f"[PREFETCH] {desc}: unique_images={len(valid_urls)}, workers={args.vision_download_workers}")
    mapping = {}
    success_count = 0
    cache_hit_count = 0
    fail_count = 0
    fail_examples = []
    with ThreadPoolExecutor(max_workers=max(1, args.vision_download_workers)) as executor:
        futures = {
            executor.submit(
                _download_image_to_cache,
                url,
                args.vision_image_cache_dir,
                args.vision_download_timeout,
            ): url
            for url in valid_urls
        }
        for future in tqdm(as_completed(futures), total=len(futures), desc=f"{desc} download_images"):
            url = futures[future]
            try:
                _, local_path, from_cache, err = future.result()
                if err is not None:
                    fail_count += 1
                    if len(fail_examples) < max(0, args.vision_download_log_examples):
                        fail_examples.append((url, str(err)))
                    continue
                mapping[url] = local_path
                success_count += 1
                if from_cache:
                    cache_hit_count += 1
            except Exception as exc:
                fail_count += 1
                if len(fail_examples) < max(0, args.vision_download_log_examples):
                    fail_examples.append((url, str(exc)))
    print(
        f"[PREFETCH] {desc} finished: "
        f"requested={len(valid_urls)}, success={success_count}, failed={fail_count}, cache_hit={cache_hit_count}"
    )
    if fail_examples:
        print(f"[WARN] {desc} image prefetch failures (showing {len(fail_examples)} example(s)):")
        for url, err in fail_examples:
            print(f"[WARN]   {url} ({err})")
    return mapping

def _run_in_workers(inputs, worker_fn, num_workers, desc):
    if not inputs:
        return []
    if num_workers <= 1 or len(inputs) <= 1:
        out = []
        for x in tqdm(inputs, desc=desc):
            try:
                out.append(worker_fn(x))
            except Exception as exc:
                print(f"[WARN] {desc} failed: {exc}")
        return out

    out = [None] * len(inputs)
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        future_map = {executor.submit(worker_fn, x): idx for idx, x in enumerate(inputs)}
        for future in tqdm(as_completed(future_map), total=len(future_map), desc=desc):
            idx = future_map[future]
            try:
                out[idx] = future.result()
            except Exception as exc:
                print(f"[WARN] {desc} failed: {exc}")
    return [x for x in out if x is not None]


_TEXT_LLM = None
_VISION_LLM = None


def _get_offline_text_llm(args):
    global _TEXT_LLM
    if _TEXT_LLM is None:
        if not args.vllm_model_path:
            raise ValueError(
                "--vllm_model_path is required when --text_infer_backend vllm is used."
            )
        print(
            "[vLLM] init text model:",
            args.vllm_model_path,
            f"(max_model_len={args.vllm_max_model_len}, max_num_seqs={args.vllm_max_num_seqs})",
        )
        _TEXT_LLM = OfflineTextLLM(
            VLLMConfig(
                model_path=args.vllm_model_path,
                tensor_parallel_size=args.vllm_tensor_parallel_size,
                gpu_memory_utilization=args.vllm_gpu_memory_utilization,
                max_model_len=args.vllm_max_model_len,
                max_num_seqs=args.vllm_max_num_seqs,
                dtype=args.vllm_dtype,
            )
        )
    return _TEXT_LLM


def _get_offline_vision_llm(args):
    global _VISION_LLM
    if _VISION_LLM is None:
        model_path = args.vllm_vision_model_path or args.vllm_model_path
        if not model_path:
            raise ValueError(
                "--vllm_vision_model_path or --vllm_model_path is required when "
                "--vision_infer_backend vllm is used."
            )
        print(
            "[vLLM] init vision model:",
            model_path,
            (
                f"(max_model_len={args.vllm_max_model_len}, max_num_seqs={args.vllm_max_num_seqs}, "
                f"max_images={args.vllm_max_images_per_prompt}, max_image_side={args.vllm_vision_image_max_side}, "
                f"max_image_pixels={args.vllm_vision_image_max_pixels})"
            ),
        )
        _VISION_LLM = OfflineVisionLLM(
            VLLMConfig(
                model_path=model_path,
                tensor_parallel_size=args.vllm_tensor_parallel_size,
                gpu_memory_utilization=args.vllm_gpu_memory_utilization,
                max_model_len=args.vllm_max_model_len,
                max_num_seqs=args.vllm_max_num_seqs,
                dtype=args.vllm_dtype,
                max_images_per_prompt=args.vllm_max_images_per_prompt,
                vision_image_max_side=args.vllm_vision_image_max_side,
                vision_image_max_pixels=args.vllm_vision_image_max_pixels,
            )
        )
    return _VISION_LLM


def _close_offline_llms():
    global _TEXT_LLM, _VISION_LLM
    for llm in (_TEXT_LLM, _VISION_LLM):
        if llm is None:
            continue
        try:
            llm.close()
        except Exception:
            pass
    _TEXT_LLM = None
    _VISION_LLM = None


def _warmup_requested_offline_llms(args):
    need_text = (
        args.text_infer_backend == 'vllm'
        and (
            'attribute' in args.feature_types
            or 'review' in args.feature_types
            or args.get_review_base_stage
            or args.get_review_finalize_stage
            or args.get_image_finalize_stage
        )
    )
    need_vision = (
        args.vision_infer_backend == 'vllm'
        and (
            'image' in args.feature_types
            or args.get_review_vision_stage
            or args.get_image_vision_stage
        )
    )
    if need_text:
        _get_offline_text_llm(args)
    if need_vision:
        _get_offline_vision_llm(args)


def _build_review_base_rows_vllm(items_slice, review_df, args):
    llm = _get_offline_text_llm(args)

    rows = []
    feature_prompts = []
    feature_meta = []

    for item_id, meta_item in items_slice:
        item_title = meta_item['title']
        reviews = get_item_review(review_df, item_id)
        filtered_reviews = filter_review(
            reviews,
            max_review_samples=args.item_review_max_samples,
            sample_strategy=args.item_review_sample_strategy,
        )
        row = {
            'item_id': item_id,
            'item_title': item_title,
            'base_features': [],
            'vision_candidates': [],
        }
        rows.append(row)
        for review in filtered_reviews:
            review_text = review['text']
            image_urls = _safe_review_image_urls(review.get('image'))
            if image_urls:
                row['vision_candidates'].append({
                    'review_text': review_text,
                    'image_urls': image_urls[:args.review_image_max_num],
                })
                continue
            prompt = random.choice(en_prompt_template['single_review_no_image']).format(
                item_title=item_title,
                single_item_review=review_text,
            )
            feature_prompts.append(prompt)
            feature_meta.append(row)

    feature_outputs = llm.generate_texts(
        feature_prompts,
        max_new_tokens=args.vllm_feature_max_tokens,
        batch_size=args.vllm_batch_size,
        desc="[REVIEW-BASE][vLLM] single_review_no_image",
    )

    for row, output in zip(feature_meta, feature_outputs):
        cleaned = _clean_feature_snippet(output)
        if cleaned:
            row['base_features'].append(cleaned)

    return [
        {
            'item_id': row['item_id'],
            'item_title': row['item_title'],
            'base_features': _json_dumps(row['base_features']),
            'vision_candidates': _json_dumps(row['vision_candidates']),
        }
        for row in rows
    ]


def _build_review_finalize_results_vllm(records, args):
    llm = _get_offline_text_llm(args)

    prompts = []
    item_ids = []
    empty_item_ids = []
    for row in records:
        item_id = int(row['item_id'])
        base_features = _json_loads(row['base_features'], [])
        vision_features = _json_loads(row['vision_features'], [])
        all_features = []
        for x in (base_features + vision_features):
            cleaned = _clean_feature_snippet(x)
            if cleaned:
                all_features.append(cleaned)
        if not all_features:
            empty_item_ids.append(item_id)
            continue
        review_feature_str = ''.join([f'{idx+1}. {f}\n' for idx, f in enumerate(all_features)])
        prompt = random.choice(en_prompt_template['review_summary']).format(review_features=review_feature_str)
        prompts.append(prompt)
        item_ids.append(item_id)

    outputs = llm.generate_texts(
        prompts,
        max_new_tokens=args.vllm_summary_max_tokens,
        batch_size=args.vllm_batch_size,
        desc="[REVIEW-FINAL][vLLM] review_summary",
    )

    cleaned_outputs = [(_clean_review_feature_summary(output) or None) for output in outputs]
    results = list(zip(item_ids, cleaned_outputs))
    results.extend((item_id, None) for item_id in empty_item_ids)
    return results


def _build_image_finalize_results_vllm(records, args):
    llm = _get_offline_text_llm(args)

    prompts = []
    item_ids = []
    empty_item_ids = []
    for row in records:
        item_id = int(row['item_id'])
        item_title = row['item_title']
        descriptions = _json_loads(row['descriptions'], [])
        descriptions = [x for x in descriptions if isinstance(x, str) and x.strip()]
        if not descriptions:
            empty_item_ids.append(item_id)
            continue
        descriptions_str = ''.join([f'{idx+1}. {d}' for idx, d in enumerate(descriptions)])
        prompt = random.choice(en_prompt_template['image_summary']).format(
            item_title=item_title, descriptions=descriptions_str
        )
        prompts.append(prompt)
        item_ids.append(item_id)

    outputs = llm.generate_texts(
        prompts,
        max_new_tokens=args.vllm_summary_max_tokens,
        batch_size=args.vllm_batch_size,
        desc="[IMAGE-FINAL][vLLM] image_summary",
    )

    results = list(zip(item_ids, outputs))
    results.extend((item_id, '') for item_id in empty_item_ids)
    return results


def _build_review_vision_rows_vllm(records, args, local_image_map):
    rows = []
    feature_prompts = []
    feature_images = []
    feature_meta = []

    for row in records:
        item_id = int(row['item_id'])
        item_title = row['item_title']
        base_features = _json_loads(row['base_features'], [])
        vision_candidates = _json_loads(row['vision_candidates'], [])
        out_row = {
            'item_id': item_id,
            'item_title': item_title,
            'base_features': base_features,
            'vision_features': [],
        }
        rows.append(out_row)
        for cand in vision_candidates:
            if not isinstance(cand, dict):
                continue
            review_text = cand.get('review_text', '')
            image_urls = _safe_review_image_urls(cand.get('image_urls'))
            image_urls = [local_image_map.get(url) for url in image_urls[:args.review_image_max_num]]
            image_urls = [u for u in image_urls if isinstance(u, str) and u.strip()]
            if not image_urls:
                continue
            prompt = random.choice(en_prompt_template['single_review_with_image']).format(
                item_title=item_title,
                single_item_review=review_text,
            )
            feature_prompts.append(prompt)
            feature_images.append(image_urls[:args.review_image_max_num])
            feature_meta.append({
                'row': out_row,
                'image_urls': image_urls[:args.review_image_max_num],
            })

    llm = _get_offline_vision_llm(args)
    feature_outputs = llm.generate_texts(
        feature_prompts,
        feature_images,
        max_new_tokens=args.vllm_feature_max_tokens,
        batch_size=args.vllm_vision_batch_size,
        desc="[REVIEW-VISION][vLLM] single_review_with_image",
    )

    for meta, output in zip(feature_meta, feature_outputs):
        cleaned = _clean_feature_snippet(output)
        if cleaned:
            meta['row']['vision_features'].append(cleaned)

    return [
        {
            'item_id': row['item_id'],
            'item_title': row['item_title'],
            'base_features': _json_dumps(row['base_features']),
            'vision_features': _json_dumps(row['vision_features']),
        }
        for row in rows
    ]


def _build_image_vision_rows_vllm(items_slice, args, local_image_map):
    rows = []
    prompts = []
    images = []
    metas = []
    for item_id, meta_item in items_slice:
        item_title = meta_item['title']
        image_urls = _safe_item_image_urls(meta_item.get('imageURL', ''))
        row = {
            'item_id': item_id,
            'item_title': item_title,
            'descriptions': [],
        }
        rows.append(row)
        local_paths = [local_image_map.get(url) for url in image_urls[:args.item_image_max_num]]
        local_paths = [u for u in local_paths if isinstance(u, str) and u.strip()]
        for image_url in local_paths:
            prompt = random.choice(en_prompt_template['image_unerstanding']).format(item_title=item_title)
            prompts.append(prompt)
            images.append([image_url])
            metas.append(row)

    llm = _get_offline_vision_llm(args)
    outputs = llm.generate_texts(
        prompts,
        images,
        max_new_tokens=args.vllm_feature_max_tokens,
        batch_size=args.vllm_vision_batch_size,
        desc="[IMAGE-VISION][vLLM] image_understanding",
    )

    for row, output in zip(metas, outputs):
        if isinstance(output, str) and output.strip():
            row['descriptions'].append(output.strip())

    return [
        {
            'item_id': row['item_id'],
            'item_title': row['item_title'],
            'descriptions': _json_dumps(row['descriptions']),
        }
        for row in rows
    ]

def get_and_save_review_base_stage(top_items, review_df, args):
    """
    阶段1（base-only）：
    - 无图评论特征提取（base）
    - 仅记录有图评论候选，供阶段2 vision 使用
    """
    start_idx = args.item_review_start_idx
    save_step = args.save_step
    review_count_map = _item_review_count_map(review_df)
    top_items = _maybe_rebalance_items_for_chunking(
        top_items,
        save_step=save_step,
        start_idx=start_idx,
        save_path_prefix=args.review_base_mid_save_path_prefix,
        save_path_suffix=args.feature_save_path_suffix,
        load_fn=lambda pair: _estimate_item_review_chunk_load(
            pair[0],
            review_count_map,
            args.item_review_max_samples,
        ),
        stage_name="REVIEW-BASE",
        load_label="sampled reviews",
    )
    end_idx_total = len(top_items)
    if start_idx >= end_idx_total:
        print(f"[Warning] top_items size={end_idx_total}, review start_idx={start_idx} out of range, skip.")
        return

    total_to_run = end_idx_total - start_idx
    total_chunks = math.ceil(total_to_run / save_step)
    print(f"[REVIEW-BASE] run plan: total_items={total_to_run}, save_step={save_step}, total_chunks={total_chunks}, range=[{start_idx+1},{end_idx_total}]")

    for current_start_idx in range(start_idx, end_idx_total, save_step):
        current_end_idx = min(current_start_idx + save_step, end_idx_total)
        items_slice = top_items[current_start_idx:current_end_idx]

        if args.text_infer_backend == 'vllm':
            rows = _build_review_base_rows_vllm(items_slice, review_df, args)
        else:
            def worker(x):
                item_id, meta_item = x
                item_title = meta_item['title']
                reviews = get_item_review(review_df, item_id)
                filtered_reviews = filter_review(
                    reviews,
                    max_review_samples=args.item_review_max_samples,
                    sample_strategy=args.item_review_sample_strategy,
                )

                base_features = []
                vision_candidates = []
                for review in filtered_reviews:
                    review_text = review['text']
                    if 'image' in review:
                        safe_urls = _safe_review_image_urls(review.get('image'))
                        if not safe_urls:
                            continue
                        vision_candidates.append({
                            'review_text': review_text,
                            'image_urls': safe_urls[:args.review_image_max_num]
                        })
                    else:
                        prompt = random.choice(en_prompt_template['single_review_no_image']).format(
                            item_title=item_title, single_item_review=review_text
                        )
                        cleaned = _clean_feature_snippet(call_base_llm(args.api_type, prompt))
                        if cleaned:
                            base_features.append(cleaned)

                return {
                    'item_id': item_id,
                    'item_title': item_title,
                    'base_features': _json_dumps(base_features),
                    'vision_candidates': _json_dumps(vision_candidates),
                }

            rows = _run_in_workers(
                inputs=items_slice,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[REVIEW-BASE] {current_start_idx+1}-{current_end_idx}"
            )

        df = pd.DataFrame(rows, columns=['item_id', 'item_title', 'base_features', 'vision_candidates'])
        save_path = f'{args.review_base_mid_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.feature_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        df.to_csv(save_path, index=False)
        print(f"[REVIEW-BASE] saved: {save_path} | rows={len(df)}")

def get_and_save_review_vision_stage(args):
    """
    阶段2（vision-only）：
    - 对阶段1产出的有图候选做 single_review_with_image
    - 输出 vision_features，等待阶段3 base 汇总
    """
    start_idx_plus_1 = args.item_review_start_idx + 1
    base_chunks = _discover_chunks(args.review_base_mid_save_path_prefix, args.feature_save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in base_chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    print(f"[REVIEW-VISION] discovered base-mid chunks={len(base_chunks)}, chained={len(chain)} from start={start_idx_plus_1}")
    if not chain:
        raise FileNotFoundError("未找到 review base 阶段中间结果，请先运行 --get_review_base_stage。")

    for s, e, fp in chain:
        in_df = pd.read_csv(fp)
        records = list(in_df.to_dict('records'))
        if args.vision_infer_backend == 'vllm':
            urls = []
            for row in records:
                vision_candidates = _json_loads(row['vision_candidates'], [])
                for cand in vision_candidates:
                    if not isinstance(cand, dict):
                        continue
                    urls.extend(_safe_review_image_urls(cand.get('image_urls'))[:args.review_image_max_num])
            local_image_map = _prefetch_images_to_local(urls, args, desc=f"[REVIEW-VISION] {s}-{e}")
            out_rows = _build_review_vision_rows_vllm(records, args, local_image_map)
        else:
            def worker(row):
                item_id = int(row['item_id'])
                item_title = row['item_title']
                base_features = _json_loads(row['base_features'], [])
                vision_candidates = _json_loads(row['vision_candidates'], [])

                vision_features = []
                for cand in vision_candidates:
                    if not isinstance(cand, dict):
                        continue
                    review_text = cand.get('review_text', '')
                    image_urls = _safe_review_image_urls(cand.get('image_urls'))
                    if not image_urls:
                        continue
                    prompt = random.choice(en_prompt_template['single_review_with_image']).format(
                        item_title=item_title, single_item_review=review_text
                    )
                    cleaned = _clean_feature_snippet(
                        call_vision_llm(args.api_type, prompt, image_urls[:args.review_image_max_num])
                    )
                    if cleaned:
                        vision_features.append(cleaned)

                return {
                    'item_id': item_id,
                    'item_title': item_title,
                    'base_features': _json_dumps(base_features),
                    'vision_features': _json_dumps(vision_features),
                }

            out_rows = _run_in_workers(
                inputs=records,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[REVIEW-VISION] {s}-{e}"
            )

        out_df = pd.DataFrame(out_rows, columns=['item_id', 'item_title', 'base_features', 'vision_features'])
        save_path = f'{args.review_vision_mid_save_path_prefix}_{s}_{e}.{args.feature_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        out_df.to_csv(save_path, index=False)
        print(f"[REVIEW-VISION] saved: {save_path} | rows={len(out_df)}")

def get_and_save_review_finalize_stage(args):
    """
    阶段3（base-only）：
    - 融合 base_features + vision_features
    - 调用 review_summary 生成最终 review_feature 分片
    """
    start_idx_plus_1 = args.item_review_start_idx + 1
    vision_chunks = _discover_chunks(args.review_vision_mid_save_path_prefix, args.feature_save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in vision_chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    print(f"[REVIEW-FINAL] discovered vision-mid chunks={len(vision_chunks)}, chained={len(chain)} from start={start_idx_plus_1}")
    if not chain:
        raise FileNotFoundError("未找到 review vision 阶段中间结果，请先运行 --get_review_vision_stage。")

    for s, e, fp in chain:
        in_df = pd.read_csv(fp)
        records = list(in_df.to_dict('records'))

        if args.text_infer_backend == 'vllm':
            results = _build_review_finalize_results_vllm(records, args)
        else:
            def worker(row):
                item_id = int(row['item_id'])
                base_features = _json_loads(row['base_features'], [])
                vision_features = _json_loads(row['vision_features'], [])
                all_features = []
                for x in (base_features + vision_features):
                    cleaned = _clean_feature_snippet(x)
                    if cleaned:
                        all_features.append(cleaned)
                if all_features:
                    review_feature_str = ''.join([f'{idx+1}. {f}\n' for idx, f in enumerate(all_features)])
                    summary_prompt = random.choice(en_prompt_template['review_summary']).format(review_features=review_feature_str)
                    summary = call_base_llm(args.api_type, summary_prompt)
                    return item_id, (_clean_review_feature_summary(summary) or None)
                return item_id, None

            results = _run_in_workers(
                inputs=records,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[REVIEW-FINAL] {s}-{e}"
            )
        features = {item_id: feature for item_id, feature in results}

        batch_save_feature(
            features=features,
            save_path_prefix=args.review_feature_save_path_prefix,
            save_path_suffix=args.feature_save_path_suffix,
            start_idx=s-1,
            end_idx=e,
            type='review'
        )

def get_and_save_image_vision_stage(top_items, args):
    """
    阶段1（vision-only）：
    - 对每张图做 image_understanding，保存 descriptions 列表
    """
    start_idx = args.item_image_start_idx
    save_step = args.save_step
    top_items = _maybe_rebalance_items_for_chunking(
        top_items,
        save_step=save_step,
        start_idx=start_idx,
        save_path_prefix=args.image_vision_mid_save_path_prefix,
        save_path_suffix=args.feature_save_path_suffix,
        load_fn=lambda pair: _estimate_item_image_chunk_load(
            pair[1],
            args.item_image_max_num,
        ),
        stage_name="IMAGE-VISION",
        load_label="sampled images",
    )
    end_idx_total = len(top_items)
    if start_idx >= end_idx_total:
        print(f"[Warning] top_items size={end_idx_total}, image start_idx={start_idx} out of range, skip.")
        return
    total_to_run = end_idx_total - start_idx
    total_chunks = math.ceil(total_to_run / save_step)
    print(f"[IMAGE-VISION] run plan: total_items={total_to_run}, save_step={save_step}, total_chunks={total_chunks}, range=[{start_idx+1},{end_idx_total}]")

    for current_start_idx in range(start_idx, end_idx_total, save_step):
        current_end_idx = min(current_start_idx + save_step, end_idx_total)
        items_slice = top_items[current_start_idx:current_end_idx]
        if args.vision_infer_backend == 'vllm':
            urls = []
            for _, meta_item in items_slice:
                urls.extend(_safe_item_image_urls(meta_item.get('imageURL', ''))[:args.item_image_max_num])
            local_image_map = _prefetch_images_to_local(
                urls,
                args,
                desc=f"[IMAGE-VISION] {current_start_idx+1}-{current_end_idx}",
            )
            rows = _build_image_vision_rows_vllm(items_slice, args, local_image_map)
        else:
            def worker(x):
                item_id, meta_item = x
                item_title = meta_item['title']
                image_urls = _safe_item_image_urls(meta_item.get('imageURL', ''))
                descriptions = []
                for image_url in image_urls[:args.item_image_max_num]:
                    prompt = random.choice(en_prompt_template['image_unerstanding']).format(item_title=item_title)
                    desc = call_vision_llm(args.api_type, prompt, [image_url])
                    if desc:
                        descriptions.append(desc)
                return {
                    'item_id': item_id,
                    'item_title': item_title,
                    'descriptions': _json_dumps(descriptions),
                }

            rows = _run_in_workers(
                inputs=items_slice,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[IMAGE-VISION] {current_start_idx+1}-{current_end_idx}"
            )

        df = pd.DataFrame(rows, columns=['item_id', 'item_title', 'descriptions'])
        save_path = f'{args.image_vision_mid_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.feature_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        df.to_csv(save_path, index=False)
        print(f"[IMAGE-VISION] saved: {save_path} | rows={len(df)}")

def get_and_save_image_finalize_stage(args):
    """
    阶段2（base-only）：
    - 汇总 descriptions，生成最终 image_feature 分片
    """
    start_idx_plus_1 = args.item_image_start_idx + 1
    vision_chunks = _discover_chunks(args.image_vision_mid_save_path_prefix, args.feature_save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in vision_chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    print(f"[IMAGE-FINAL] discovered vision-mid chunks={len(vision_chunks)}, chained={len(chain)} from start={start_idx_plus_1}")
    if not chain:
        raise FileNotFoundError("未找到 image vision 阶段中间结果，请先运行 --get_image_vision_stage。")

    for s, e, fp in chain:
        in_df = pd.read_csv(fp)
        records = list(in_df.to_dict('records'))

        if args.text_infer_backend == 'vllm':
            results = _build_image_finalize_results_vllm(records, args)
        else:
            def worker(row):
                item_id = int(row['item_id'])
                item_title = row['item_title']
                descriptions = _json_loads(row['descriptions'], [])
                if descriptions:
                    descriptions_str = ''.join([f'{idx+1}. {d}' for idx, d in enumerate(descriptions)])
                    summary_prompt = random.choice(en_prompt_template['image_summary']).format(
                        item_title=item_title, descriptions=descriptions_str
                    )
                    return item_id, call_base_llm(args.api_type, summary_prompt)
                return item_id, ''

            results = _run_in_workers(
                inputs=records,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[IMAGE-FINAL] {s}-{e}"
            )
        features = {item_id: feature for item_id, feature in results}

        batch_save_feature(
            features=features,
            save_path_prefix=args.image_feature_save_path_prefix,
            save_path_suffix=args.feature_save_path_suffix,
            start_idx=s-1,
            end_idx=e,
            type='image'
        )

# ===================== combine：连续链式发现与合并 =====================

_RANGE_RE = re.compile(r'.*_(\d+)_(\d+)\.[^.]+$')

def _discover_chunks(save_path_prefix, save_path_suffix):
    """返回与 prefix/suffix 匹配的所有分片 (start, end, path)，不做起点过滤。"""
    pattern = f"{save_path_prefix}_*_*." + save_path_suffix
    files = glob.glob(pattern)
    out = []
    for fp in files:
        m = _RANGE_RE.match(fp)
        if not m:
            continue
        s, e = int(m.group(1)), int(m.group(2))
        out.append((s, e, fp))
    out.sort(key=lambda x: (x[0], x[1]))
    return out

def _combine_chain(save_path_prefix, save_path_suffix, start_idx):
    """从 start = start_idx+1 开始，按严格连续链条组合，返回 (save_path, df_all)"""
    start_idx_plus_1 = start_idx + 1
    all_chunks = _discover_chunks(save_path_prefix, save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in all_chunks}

    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1

    print(f"[COMBINE] discovered total={len(all_chunks)} chunk(s); chained from start={start_idx_plus_1}: {len(chain)}")
    for s, e, fp in chain:
        print(f"  - {os.path.basename(fp)} (start={s}, end={e})")

    if not chain:
        raise FileNotFoundError(
            f"未找到以 start={start_idx_plus_1} 开头的连续分片。"
            f"请确认存在 {save_path_prefix}_{start_idx_plus_1}_XXXX.{save_path_suffix}。"
        )

    max_end = chain[-1][1]
    save_path = f'{save_path_prefix}_{start_idx_plus_1}_{max_end}.{save_path_suffix}'

    dfs = []
    for _, _, fp in chain:
        df = pd.read_csv(fp, header=0, names=['item_id', 'feature'])
        dfs.append(df)
    df_all = pd.concat(dfs, ignore_index=True).sort_values(by='item_id')
    return save_path, df_all, chain


def _clean_combined_feature_df(df):
    if df.empty:
        return df.copy()
    out = df.copy()
    out['item_id'] = pd.to_numeric(out['item_id'], errors='coerce')
    out = out[out['item_id'].notna()]
    out['item_id'] = out['item_id'].astype(int)
    out['feature'] = out['feature'].fillna('').astype(str).str.strip()
    empty_like = {'', '[]', '{}', 'nan', 'none', 'null'}
    out = out[~out['feature'].str.lower().isin(empty_like)]
    out = out.drop_duplicates(subset=['item_id'], keep='first')
    out = out.sort_values(by='item_id').reset_index(drop=True)
    return out


def _normalize_attribute_text_feature(text, max_chars=4000):
    text = str(text or '').replace('\\n', '\n').strip()
    if not text:
        return ''

    brand_match = re.search(r"this item's brand is\s*(.*?)(?:,|\.|$)", text, flags=re.IGNORECASE)
    brand = brand_match.group(1).strip() if brand_match else ''

    desc_match = re.search(r"it'?s description includes:\s*(.*)$", text, flags=re.IGNORECASE | re.DOTALL)
    desc_text = desc_match.group(1).strip() if desc_match else text
    desc_text = re.sub(r'^\s*\d+\.\s*', '', desc_text)
    desc_text = re.sub(r'\n\s*\d+\.\s*', ' ', desc_text)
    desc_text = re.sub(r'\s+', ' ', desc_text).strip(" ,;")

    feature_match = re.search(r"the feature of this item includes:\s*(.*?)(?:it'?s description includes:|$)", text, flags=re.IGNORECASE | re.DOTALL)
    feature_text = ''
    if feature_match:
        feature_text = feature_match.group(1).strip()
        feature_text = re.sub(r'^\s*\d+\.\s*', '', feature_text)
        feature_text = re.sub(r'\n\s*\d+\.\s*', '; ', feature_text)
        feature_text = re.sub(r'\s+', ' ', feature_text).strip(" ,;")

    pieces = []
    if brand:
        pieces.append(f"Brand: {brand}.")
    if feature_text:
        pieces.append(feature_text.rstrip('.;') + '.')
    if desc_text:
        pieces.append(desc_text.rstrip('.;') + '.')

    cleaned = ' '.join(pieces) if pieces else re.sub(r'\s+', ' ', text)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    if max_chars and len(cleaned) > max_chars:
        clipped = cleaned[:max_chars].rsplit(' ', 1)[0].rstrip(' ,;')
        cleaned = (clipped if clipped else cleaned[:max_chars]).rstrip('.')
        cleaned += '.'
    return cleaned


def _clean_text_attribute_feature_df(df, max_chars=4000):
    out = _clean_combined_feature_df(df[['item_id', 'feature']])
    if out.empty:
        return out, 0, 0
    template_mask = out['feature'].fillna('').astype(str).str.contains(
        r"this item's brand is|the feature of this item includes|it'?s description includes:",
        case=False,
        regex=True,
    )
    long_mask = out['feature'].fillna('').astype(str).str.len() > max_chars
    out['feature'] = out['feature'].map(lambda x: _normalize_attribute_text_feature(x, max_chars=max_chars))
    out = _clean_combined_feature_df(out)
    return out, int(template_mask.sum()), int(long_mask.sum())

def combine_feature_file(args, type):
    """严格连续链式合并；type: 'review' | 'image'"""
    assert type in ['review', 'image'], f"Combined feature type must be in ['review', 'image'], got '{type}'."
    save_path_prefix = getattr(args, f'{type}_feature_save_path_prefix')
    save_path_suffix = args.feature_save_path_suffix
    start_idx = getattr(args, f'item_{type}_start_idx')

    save_path, df_all, chain = _combine_chain(save_path_prefix, save_path_suffix, start_idx)
    before_len = len(df_all)
    df_all = _clean_combined_feature_df(df_all)
    df_all.to_csv(save_path, index=False)
    print(f"[COMBINE] cleaned {type}: kept_rows={len(df_all)}/{before_len}")

    # 归档原分片
    tmp_path = _with_dataset_subdir('output/tmp', args.dataset, args.user_top_pct, args.recommended_item_topk)
    tmp_path = os.path.join(tmp_path, '')
    os.makedirs(tmp_path, exist_ok=True)
    for _, _, file_path in chain:
        dest_path = f'{tmp_path}{os.path.basename(file_path)}'
        if os.path.abspath(file_path) != os.path.abspath(save_path):
            shutil.move(file_path, dest_path)

    # 归档对应链路的中间结果
    if type == 'review':
        mid_prefixes = [
            args.review_base_mid_save_path_prefix,
            args.review_vision_mid_save_path_prefix,
        ]
        mid_start_idx = args.item_review_start_idx
    else:
        mid_prefixes = [
            args.image_vision_mid_save_path_prefix,
        ]
        mid_start_idx = args.item_image_start_idx

    for mid_prefix in mid_prefixes:
        try:
            _, _, mid_chain = _combine_chain(mid_prefix, save_path_suffix, mid_start_idx)
        except FileNotFoundError:
            continue
        for _, _, file_path in mid_chain:
            dest_path = f'{tmp_path}{os.path.basename(file_path)}'
            if os.path.exists(file_path) and os.path.abspath(file_path) != os.path.abspath(dest_path):
                shutil.move(file_path, dest_path)

    print(f"The {type} feature has been saved to {save_path}, and the temporary files involved are also saved to {tmp_path}")


def combine_attribute_feature_file(args, type, expected_total=None):
    assert type in ['text', 'num'], f"Combined attribute feature type must be in ['text', 'num'], got '{type}'."
    src_path = args.text_attribute_feature_save_path if type == 'text' else args.num_attribute_feature_save_path
    src_files = []
    if os.path.exists(src_path):
        src_files = [src_path]
    else:
        src_prefix = _attribute_feature_path_prefix(src_path, args.feature_save_path_suffix)
        chunks = _discover_chunks(src_prefix, args.feature_save_path_suffix)
        src_files = [fp for _, _, fp in chunks]
    if not src_files:
        raise FileNotFoundError(f"attribute feature source not found: {src_path}")

    df = pd.concat([pd.read_csv(fp) for fp in src_files], ignore_index=True)
    if 'item_id' not in df.columns:
        raise ValueError(f"attribute feature file missing item_id column: {src_path}")

    if type == 'text':
        if 'feature' not in df.columns:
            raise ValueError(f"text attribute feature file missing feature column: {src_path}")
        before_len = len(df)
        df, template_rewrites, long_clips = _clean_text_attribute_feature_df(df[['item_id', 'feature']])
        end_idx = max(0, int(expected_total)) if expected_total is not None else len(df)
        save_path = os.path.join(
            os.path.dirname(os.path.dirname(src_path)) if os.path.basename(os.path.dirname(src_path)) == 'tmp' else os.path.dirname(src_path),
            f'text_attribute_feature_1_{end_idx}.{args.feature_save_path_suffix}'
        )
        df.to_csv(save_path, index=False)
        print(
            f"[COMBINE] cleaned text attribute: kept_rows={len(df)}/{before_len}, "
            f"template_rewrites={template_rewrites}, long_clips={long_clips}"
        )
    else:
        df = df.copy()
        df['item_id'] = pd.to_numeric(df['item_id'], errors='coerce')
        df = df[df['item_id'].notna()]
        df['item_id'] = df['item_id'].astype(int)
        value_cols = [c for c in df.columns if c not in {'item_id', 'title'}]
        if value_cols:
            keep_mask = pd.Series(False, index=df.index)
            for col in value_cols:
                col_values = df[col].fillna('').astype(str).str.strip().str.lower()
                keep_mask = keep_mask | (~col_values.isin({'', 'nan', 'none', 'null'}))
            df = df[keep_mask]
        else:
            df = df.iloc[0:0]
        df = df.drop_duplicates(subset=['item_id'], keep='first').sort_values(by='item_id').reset_index(drop=True)
        end_idx = max(0, int(expected_total)) if expected_total is not None else len(df)
        save_path = os.path.join(
            os.path.dirname(os.path.dirname(src_path)) if os.path.basename(os.path.dirname(src_path)) == 'tmp' else os.path.dirname(src_path),
            f'num_attribute_feature_1_{end_idx}.{args.feature_save_path_suffix}'
        )

    tmp_path = _with_dataset_subdir('output/tmp', args.dataset, args.user_top_pct, args.recommended_item_topk)
    tmp_path = os.path.join(tmp_path, '')
    os.makedirs(tmp_path, exist_ok=True)
    for file_path in src_files:
        dest_path = os.path.join(tmp_path, os.path.basename(file_path))
        if os.path.abspath(file_path) != os.path.abspath(dest_path):
            shutil.move(file_path, dest_path)
    df.to_csv(save_path, index=False)
    print(f"The {type} attribute feature has been saved to {save_path}, and the source file is archived to {tmp_path}")

# ===================== 入口 =====================

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, default=DEFAULT_DATASET,
                        help='数据集名称，用于自动补全 data/<dataset>/ 与 output/<dataset>/ 路径')
    # 元数据与评论
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')
    parser.add_argument('--review_path', type=str, default='data/review.csv')
    parser.add_argument('--recommendation_file', type=str, default='',
                        help='推荐结果文件；若存在，则直接按被保留用户的推荐物品集合处理，优先于 item_top_pct')
    parser.add_argument('--recommended_item_topk', type=int, default=10,
                        help='推荐文件存在时，仅保留前多少个推荐物品用于特征提取')

    # Top 百分比控制（核心改动）
    parser.add_argument('--user_top_pct', type=float, default=100.0,
                        help='仅保留 review 中 user_id 升序前 X%% 的用户（用于 review 特征获取）')
    parser.add_argument('--item_top_pct', type=float, default=100.0,
                        help='仅在没有可用推荐文件时生效：保留 item_id 升序前 X%% 的物品（用于 review/image 特征获取）')
    parser.add_argument('--subset_strategy', type=str, default='hybrid', choices=['range', 'spread', 'hybrid'],
                        help='top%% 子集选择策略：range=按最小ID截前X%%；spread=全范围均匀抽样；hybrid=70%%覆盖+30%%活跃优先')

    # 特征数据获取
    parser.add_argument('--feature_types', nargs='*', default=[], choices=['attribute', 'review', 'image'])
    # 串行 API 流水阶段（推荐显存有限场景）
    parser.add_argument('--get_review_base_stage', action='store_true', default=False)
    parser.add_argument('--get_review_vision_stage', action='store_true', default=False)
    parser.add_argument('--get_review_finalize_stage', action='store_true', default=False)
    parser.add_argument('--get_image_vision_stage', action='store_true', default=False)
    parser.add_argument('--get_image_finalize_stage', action='store_true', default=False)

    parser.add_argument('--api_type', type=str, default='local', choices=['local', 'qwen', 'deepseek'])
    parser.add_argument('--text_infer_backend', type=str, default='api', choices=['api', 'vllm'],
                        help='纯文本阶段（review base/finalize）使用 API 还是直接本地 vLLM 离线批推理')
    parser.add_argument('--vision_infer_backend', type=str, default='api', choices=['api', 'vllm'],
                        help='多模态阶段（review/image vision）使用 API 还是直接本地 vLLM 离线批推理')
    parser.add_argument('--num_workers', type=int, default=1,
                        help='同一阶段内并发请求数（按 item 并发）')
    parser.add_argument('--vllm_model_path', type=str, default='',
                        help='--text_infer_backend vllm 时使用的本地模型路径或 HF 模型名')
    parser.add_argument('--vllm_vision_model_path', type=str, default='',
                        help='--vision_infer_backend vllm 时使用的本地视觉模型路径或 HF 模型名')
    parser.add_argument('--vllm_batch_size', type=int, default=256)
    parser.add_argument('--vllm_vision_batch_size', type=int, default=64)
    parser.add_argument('--vllm_tensor_parallel_size', type=int, default=1)
    parser.add_argument('--vllm_gpu_memory_utilization', type=float, default=0.85)
    parser.add_argument('--vllm_max_model_len', type=int, default=16384)
    parser.add_argument('--vllm_max_num_seqs', type=int, default=256)
    parser.add_argument('--vllm_max_images_per_prompt', type=int, default=4)
    parser.add_argument('--vllm_vision_image_max_side', type=int, default=1280,
                        help='多模态离线推理时图片最长边会先缩放到该值以内，降低视觉 token 数')
    parser.add_argument('--vllm_vision_image_max_pixels', type=int, default=1048576,
                        help='多模态离线推理时图片总像素会先限制到该值以内，降低视觉 token 数')
    parser.add_argument('--vllm_dtype', type=str, default='auto')
    parser.add_argument('--vllm_feature_max_tokens', type=int, default=192)
    parser.add_argument('--vllm_summary_max_tokens', type=int, default=256)
    parser.add_argument('--vision_image_cache_dir', type=str, default='output/tmp/vision_image_cache')
    parser.add_argument('--vision_download_workers', type=int, default=16)
    parser.add_argument('--vision_download_timeout', type=int, default=15)
    parser.add_argument('--vision_download_log_examples', type=int, default=5,
                        help='预下载失败时最多打印多少条失败示例；其余仅做数量汇总')
    parser.add_argument('--item_image_max_num', type=int, default=sys.maxsize)
    parser.add_argument('--review_image_max_num', type=int, default=sys.maxsize)
    parser.add_argument('--item_review_max_samples', type=int, default=0,
                        help='每个物品最多使用多少条 review 提取评论特征；<=0 表示保留全部 review')
    parser.add_argument('--item_review_sample_strategy', type=str, default='spread', choices=['spread', 'head', 'tail'],
                        help='物品评论固定采样策略：spread=稳定均匀抽样；head=保留最早若干条；tail=保留最近若干条')

    # 特征数据保存
    parser.add_argument('--text_attribute_feature_save_path', type=str, default='output/text_attribute_feature.csv')
    parser.add_argument('--num_attribute_feature_save_path', type=str, default='output/num_attribute_feature.csv')
    parser.add_argument('--review_feature_save_path_prefix', type=str, default='output/review_feature')  # 分片前缀
    parser.add_argument('--image_feature_save_path_prefix', type=str, default='output/image_feature')    # 分片前缀
    # 串行流水中间结果前缀
    parser.add_argument('--review_base_mid_save_path_prefix', type=str, default='output/tmp/review_base_mid')
    parser.add_argument('--review_vision_mid_save_path_prefix', type=str, default='output/tmp/review_vision_mid')
    parser.add_argument('--image_vision_mid_save_path_prefix', type=str, default='output/tmp/image_vision_mid')
    parser.add_argument('--feature_save_path_suffix', type=str, default='csv')  # 后缀
    parser.add_argument('--item_review_start_idx', type=int, default=0)  # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--item_image_start_idx', type=int, default=0)   # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--item_attribute_start_idx', type=int, default=0)  # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--save_step', type=int, default=1000)

    # 特征数据汇总
    parser.add_argument('--combine', action='store_true', default=False)
    parser.add_argument('--combine_types', nargs='*', default=['review', 'image'], choices=['review', 'image', 'attribute'])

    args = parser.parse_args()
    _apply_dataset_paths(args)
    args.recommendation_file = _resolve_recommendation_file(
        args.recommendation_file,
        args.dataset,
        args.recommended_item_topk,
    )
    if args.num_workers < 1:
        raise ValueError('--num_workers must be >= 1')

    try:
        # 读取
        meta_items = read_meta_item(args.meta_item_path)
        review_df = read_review(args.review_path)
        rec_by_user, recommendation_counter = read_recommendation_data(args.recommendation_file)
        _warmup_requested_offline_llms(args)
        if recommendation_counter:
            print(f"[Recommendation] file={args.recommendation_file}")

        kept_user_ids = compute_top_user_ids(
            review_df=review_df,
            user_top_pct=args.user_top_pct,
            strategy=args.subset_strategy,
        )
        recommended_item_ids = build_recommended_item_ids(
            rec_by_user,
            kept_user_ids,
            meta_items,
            args.recommended_item_topk,
        )
        if recommended_item_ids:
            log_recommended_item_range(
                rec_by_user,
                kept_user_ids,
                args.recommended_item_topk,
                recommended_item_ids,
            )

        # 推荐文件存在时，直接按推荐物品集合处理；否则退回 item_top_pct 逻辑
        if recommended_item_ids:
            top_items = build_items_from_recommendations(meta_items, recommended_item_ids)
            top_review_items = build_items_from_recommendations(meta_items, recommended_item_ids, review_df=review_df)
        else:
            top_items = select_top_items(
                meta_items,
                args.item_top_pct,
                strategy=args.subset_strategy,
                review_df=review_df,
                recommendation_counter=recommendation_counter,
            )
            top_review_items = build_items_from_recommendations(
                meta_items,
                [item_id for item_id, _ in top_items],
                review_df=review_df,
            )

        # 获取与保存特征
        feature_types = args.feature_types
        if 'attribute' in feature_types:
            selected_meta_items = {item_id: meta_item for item_id, meta_item in top_items}
            selected_item_ids = [item_id for item_id, _ in top_items]
            print(f"[ATTRIBUTE] selected_items={len(selected_meta_items)}")
            num_features, text_features = get_feature_directly(selected_meta_items)
            text_features = rewrite_attribute_features(
                selected_meta_items,
                text_features,
                args,
                ordered_item_ids=selected_item_ids,
                save_path=args.text_attribute_feature_save_path,
            )
            save_attribute_feature(
                args.num_attribute_feature_save_path,
                num_features,
                type='num',
                ordered_item_ids=selected_item_ids,
                save_path_suffix=args.feature_save_path_suffix,
            )

        if 'review' in feature_types:
            get_and_save_feature_with_llm(top_review_items, args, type='review', review_df=review_df)

        if 'image' in feature_types:
            get_and_save_feature_with_llm(top_items, args, type='image')

        # 串行 API 流水（与 feature_types 独立，可单独执行）
        if args.get_review_base_stage:
            get_and_save_review_base_stage(top_review_items, review_df, args)
        if args.get_review_vision_stage:
            get_and_save_review_vision_stage(args)
        if args.get_review_finalize_stage:
            get_and_save_review_finalize_stage(args)

        if args.get_image_vision_stage:
            get_and_save_image_vision_stage(top_items, args)
        if args.get_image_finalize_stage:
            get_and_save_image_finalize_stage(args)

        # 合并（连续链式）
        if args.combine:
            combine_types = args.combine_types
            if 'attribute' in combine_types:
                combine_attribute_feature_file(args, type='text', expected_total=len(top_items))
                combine_attribute_feature_file(args, type='num', expected_total=len(top_items))
            if 'review' in combine_types:
                combine_feature_file(args, type='review')
            if 'image' in combine_types:
                combine_feature_file(args, type='image')

    finally:
        _close_offline_llms()
