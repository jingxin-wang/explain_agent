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
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

from attribute_feature import extract_attribute_feature
from review_feature import extract_review_feature
from image_feature import extract_image_feature
from combine_item_feature import get_finetune_data

DEFAULT_DATASET = "amazon_industrial_and_scientific"


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
    return p


def _apply_dataset_paths(args):
    keys = [
        "meta_item_path",
        "review_path",
        "text_attribute_feature_save_path",
        "num_attribute_feature_save_path",
        "review_feature_save_path_prefix",
        "image_feature_save_path_prefix",
        "review_base_mid_save_path_prefix",
        "review_vision_mid_save_path_prefix",
        "image_vision_mid_save_path_prefix",
        "item_feature_finetune_data_save_path",
        "vision_image_cache_dir",
    ]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
from api_module3 import call_base_llm, call_vision_llm
from review_feature import get_item_review, filter_review, str2bool_relevance
from item_feature_prompt_template import en_prompt_template
from vllm_offline import OfflineTextLLM, OfflineVisionLLM, VLLMConfig

# ===================== 读取 =====================

def read_meta_item(meta_item_path):
    meta_item_df = pd.read_csv(meta_item_path)
    meta_items = meta_item_df.set_index('item_id')[['title', 'imageURL', 'price', 'feature', 'description', 'brand']].fillna('').to_dict('index')
    return meta_items

def read_review(review_path):
    return pd.read_csv(review_path)

# ===================== Top 物品筛选 =====================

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


def select_top_items(meta_items: dict, item_top_pct: float, strategy: str = 'hybrid', review_df=None):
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
    kept = [(item_id, meta_items[item_id]) for item_id in all_item_ids if item_id in kept_item_ids]
    avg_activity = (sum(item_activity.get(item_id, 0) for item_id in kept_item_ids) / len(kept_item_ids)) if kept_item_ids else 0.0
    print(f"[Top Items] total={total}, keep_pct={item_top_pct}%, keep_count={keep_n}, "
          f"strategy={strategy}, avg_item_activity={avg_activity:.2f}")
    return kept

# ===================== 属性特征（直接计算） =====================

def get_feature_directly(meta_items):
    num_features, text_features = dict(), dict()
    for item_id, meta_item in meta_items.items():
        num_feature, text_feature = extract_attribute_feature(meta_item)
        num_features[item_id] = num_feature
        text_features[item_id] = text_feature
    return num_features, text_features

def save_attribute_feature(save_path, features, type):
    assert type in ['num', 'text'], f"Item attribute feature type must be in ['num', 'text'], got '{type}'."
    try:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        if type == 'num':
            sorted_features = dict(sorted(features.items()))
            df = pd.DataFrame.from_dict(sorted_features, orient='index').reset_index(names=['item_id'])
        else:  # text
            df = pd.DataFrame(sorted(features.items()), columns=['item_id', 'feature'])
            df['feature'] = df['feature'].str.replace('\n', r'\n')
        df.to_csv(save_path, index=False)
        print(f'item {type} attribute feature have saved to {save_path}')
    except Exception as e:
        raise RuntimeError(f'there is a problem when write item {type} attribute feature: {e}') from e

# ===================== LLM 特征（评论/图片） =====================

def get_feature_with_llm_slice(items_slice, api_type, image_max_num, type, review_df=None):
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
            feature = extract_review_feature(review_df, item_id, item_title, api_type, image_max_num)
        else:  # image
            image_urls = meta_item['imageURL']
            if image_urls != '':
                image_urls = ast.literal_eval(image_urls)
                feature = extract_image_feature(item_title, image_urls[:image_max_num], api_type)
            else:
                feature = ''
        features[item_id] = feature
    return features

def get_feature_with_llm_slice_parallel(items_slice, api_type, image_max_num, type, num_workers, review_df=None):
    assert type in ['review', 'image'], f"LLM feature type must be in ['review', 'image'], got '{type}'."
    if not items_slice:
        return {}

    def worker(x):
        item_id, meta_item = x
        item_title = meta_item['title']
        if type == 'review':
            feature = extract_review_feature(review_df, item_id, item_title, api_type, image_max_num)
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
                review_df=review_df
            )
        else:
            features = get_feature_with_llm_slice_parallel(
                items_slice=items_slice,
                api_type=args.api_type,
                image_max_num=args.item_image_max_num,
                type='image',
                num_workers=args.num_workers,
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


def _extract_bool(text: str) -> bool:
    if not isinstance(text, str):
        return False
    parsed = str2bool_relevance(text)
    return parsed is True


def _build_review_base_rows_vllm(items_slice, review_df, args):
    llm = _get_offline_text_llm(args)

    rows = []
    relevance_prompts = []
    relevance_meta = []

    for item_id, meta_item in items_slice:
        item_title = meta_item['title']
        reviews = get_item_review(review_df, item_id)
        filtered_reviews = filter_review(reviews)
        row = {
            'item_id': item_id,
            'item_title': item_title,
            'base_features': [],
            'vision_candidates': [],
        }
        rows.append(row)
        for review in filtered_reviews:
            review_text = review['text']
            prompt = random.choice(en_prompt_template['item_relevance']).format(
                item_title=item_title, review=review_text
            )
            relevance_prompts.append(prompt)
            relevance_meta.append({
                'row': row,
                'item_title': item_title,
                'review_text': review_text,
                'has_image': 'image' in review,
                'image_urls': _safe_review_image_urls(review.get('image')),
            })

    relevance_outputs = llm.generate_texts(
        relevance_prompts,
        max_new_tokens=args.vllm_relevance_max_tokens,
        batch_size=args.vllm_batch_size,
        desc="[REVIEW-BASE][vLLM] item_relevance",
    )

    feature_prompts = []
    feature_meta = []
    for meta, output in zip(relevance_meta, relevance_outputs):
        if not _extract_bool(output):
            continue
        if meta['has_image']:
            if meta['image_urls']:
                meta['row']['vision_candidates'].append({
                    'review_text': meta['review_text'],
                    'image_urls': meta['image_urls'][:args.review_image_max_num],
                })
            continue
        prompt = random.choice(en_prompt_template['single_review_no_image']).format(
            item_title=meta['item_title'],
            single_item_review=meta['review_text'],
        )
        feature_prompts.append(prompt)
        feature_meta.append(meta)

    feature_outputs = llm.generate_texts(
        feature_prompts,
        max_new_tokens=args.vllm_feature_max_tokens,
        batch_size=args.vllm_batch_size,
        desc="[REVIEW-BASE][vLLM] single_review_no_image",
    )

    for meta, output in zip(feature_meta, feature_outputs):
        if isinstance(output, str) and output.strip():
            meta['row']['base_features'].append(output.strip())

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
        all_features = [x for x in (base_features + vision_features) if isinstance(x, str) and x.strip()]
        max_features = max(1, int(args.vllm_finalize_max_features))
        max_feature_chars = max(1, int(args.vllm_finalize_max_feature_chars))
        all_features = [x[:max_feature_chars] for x in all_features[:max_features]]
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

    results = list(zip(item_ids, outputs))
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
        max_features = max(1, int(args.vllm_finalize_max_features))
        max_feature_chars = max(1, int(args.vllm_finalize_max_feature_chars))
        descriptions = [x[:max_feature_chars] for x in descriptions[:max_features] if isinstance(x, str) and x.strip()]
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
    relevance_prompts = []
    relevance_images = []
    relevance_meta = []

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
            prompt = random.choice(en_prompt_template['image_relevance']).format(
                item_title=item_title, review=review_text
            )
            relevance_prompts.append(prompt)
            relevance_images.append(image_urls[:args.review_image_max_num])
            relevance_meta.append({
                'row': out_row,
                'item_title': item_title,
                'review_text': review_text,
                'image_urls': image_urls[:args.review_image_max_num],
            })

    llm = _get_offline_vision_llm(args)
    relevance_outputs = llm.generate_texts(
        relevance_prompts,
        relevance_images,
        max_new_tokens=args.vllm_relevance_max_tokens,
        batch_size=args.vllm_vision_batch_size,
        desc="[REVIEW-VISION][vLLM] image_relevance",
    )

    feature_prompts = []
    feature_images = []
    feature_meta = []
    for meta, output in zip(relevance_meta, relevance_outputs):
        if not _extract_bool(output):
            continue
        prompt = random.choice(en_prompt_template['single_review_with_image']).format(
            item_title=meta['item_title'],
            single_item_review=meta['review_text'],
        )
        feature_prompts.append(prompt)
        feature_images.append(meta['image_urls'])
        feature_meta.append(meta)

    feature_outputs = llm.generate_texts(
        feature_prompts,
        feature_images,
        max_new_tokens=args.vllm_feature_max_tokens,
        batch_size=args.vllm_vision_batch_size,
        desc="[REVIEW-VISION][vLLM] single_review_with_image",
    )

    for meta, output in zip(feature_meta, feature_outputs):
        if isinstance(output, str) and output.strip():
            meta['row']['vision_features'].append(output.strip())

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
    - item_relevance（base）
    - 无图评论特征提取（base）
    - 仅记录有图且相关的候选，供阶段2 vision 使用
    """
    start_idx = args.item_review_start_idx
    end_idx_total = len(top_items)
    save_step = args.save_step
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
                filtered_reviews = filter_review(reviews)

                base_features = []
                vision_candidates = []
                for review in filtered_reviews:
                    review_text = review['text']
                    item_relevance_prompt = random.choice(en_prompt_template['item_relevance']).format(
                        item_title=item_title, review=review_text
                    )
                    is_item_relevance_str = call_base_llm(args.api_type, item_relevance_prompt)
                    is_item_relevance = str2bool_relevance(is_item_relevance_str)
                    if is_item_relevance is not True:
                        continue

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
                        base_features.append(call_base_llm(args.api_type, prompt))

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
    - 对阶段1产出的有图候选做 image_relevance + single_review_with_image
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
                    image_relevance_prompt = random.choice(en_prompt_template['image_relevance']).format(
                        item_title=item_title, review=review_text
                    )
                    is_image_rel_str = call_vision_llm(args.api_type, image_relevance_prompt, image_urls[:args.review_image_max_num])
                    if not is_image_rel_str:
                        continue
                    is_image_rel = str2bool_relevance(is_image_rel_str)
                    if is_image_rel is not True:
                        continue
                    prompt = random.choice(en_prompt_template['single_review_with_image']).format(
                        item_title=item_title, single_item_review=review_text
                    )
                    feature = call_vision_llm(args.api_type, prompt, image_urls[:args.review_image_max_num])
                    if feature:
                        vision_features.append(feature)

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
                all_features = [x for x in (base_features + vision_features) if isinstance(x, str) and x.strip()]
                if all_features:
                    review_feature_str = ''.join([f'{idx+1}. {f}\n' for idx, f in enumerate(all_features)])
                    summary_prompt = random.choice(en_prompt_template['review_summary']).format(review_features=review_feature_str)
                    return item_id, call_base_llm(args.api_type, summary_prompt)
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
    end_idx_total = len(top_items)
    save_step = args.save_step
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

def combine_feature_file(args, type):
    """严格连续链式合并；type: 'review' | 'image'"""
    assert type in ['review', 'image'], f"Combined feature type must be in ['review', 'image'], got '{type}'."
    save_path_prefix = getattr(args, f'{type}_feature_save_path_prefix')
    save_path_suffix = args.feature_save_path_suffix
    start_idx = getattr(args, f'item_{type}_start_idx')

    save_path, df_all, chain = _combine_chain(save_path_prefix, save_path_suffix, start_idx)
    df_all.to_csv(save_path, index=False)

    # 归档原分片
    tmp_path = f'output/{args.dataset}/tmp/'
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

# ===================== 微调数据生成 =====================

def _locate_combined_path_or_raise(prefix, suffix, start_idx):
    """
    基于连续链条推算应当生成的合并目标路径 prefix_{start}_{max_end}.suffix，
    若实际不存在则报错提示先执行 combine。
    """
    start_idx_plus_1 = start_idx + 1
    all_chunks = _discover_chunks(prefix, suffix)
    by_start = {s: (e, fp) for s, e, fp in all_chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    if not chain:
        raise FileNotFoundError(
            f"未找到以 start={start_idx_plus_1} 开头的分片，请先执行 --combine。"
        )
    max_end = chain[-1][1]
    candidate = f'{prefix}_{start_idx_plus_1}_{max_end}.{suffix}'
    if not os.path.exists(candidate):
        raise FileNotFoundError(
            f"合并结果不存在：{candidate}。请先执行 --combine 生成。"
        )
    return candidate

def generate_finetune_data(meta_items, args):
    types = ['text_attribute', 'review', 'image']
    type_configs = {
        'text_attribute': {
            'feature_path': args.text_attribute_feature_save_path,
            'attribute_start_idx': args.finetune_attribute_start_idx,  # 1-based 起点
            'attribute_num': args.finetune_attribute_num
        },
        'review': {
            'feature_path_prefix': args.review_feature_save_path_prefix,
            'start_idx': args.item_review_start_idx,
        },
        'image': {
            'feature_path_prefix': args.image_feature_save_path_prefix,
            'start_idx': args.item_image_start_idx,
        }
    }
    path_suffix = args.feature_save_path_suffix

    finetune_jsons = []
    for t in types:
        cfg = type_configs[t]
        if t == 'text_attribute':
            feature_path = cfg['feature_path']
        else:
            # 自动定位该类型的合并成果
            feature_path = _locate_combined_path_or_raise(
                cfg['feature_path_prefix'], path_suffix, cfg['start_idx']
            )

        assert os.path.exists(feature_path), f"{feature_path} doesn't exist"
        try:
            if t == 'text_attribute':
                attr_start_1, attr_num = resolve_attribute_slice(
                    feature_path=feature_path,
                    item_top_pct=args.item_top_pct,
                    start_idx_1=args.finetune_attribute_start_idx,
                    num=args.finetune_attribute_num
                )
                # 1-based 的起点与数量，交给 get_finetune_data 内部理解或你自行维持
                single = get_finetune_data(
                    feature_path, meta_items, type=t,
                    attribute_start_idx=attr_start_1,
                    attribute_num=attr_num
                )
            else:
                single = get_finetune_data(feature_path, meta_items, type=t)
            finetune_jsons.extend(single)
        except Exception as e:
            raise Exception(f'there is a problem when write finetune data: {e}') from e

    random.shuffle(finetune_jsons)
    save_path = args.item_feature_finetune_data_save_path
    with open(save_path, 'w') as f:
        json.dump(finetune_jsons, f, indent=4)
    print(f'{len(finetune_jsons)} records have saved to {save_path}')

    # 生成适配的 text_attribute 和 num_attribute 文件（1-based 文件名）
    save_adapted_attribute(args, type='text')
    save_adapted_attribute(args, type='num')

def save_adapted_attribute(args, type):
    """
    以 1-based 区间命名与切片：
    - --finetune_attribute_start_idx 为起始“序号”（从 1 开始）
    - --finetune_attribute_num 为“数量”
    输出文件名形如 *_<start_1>_<end_1>.csv，例如 1 与 54 -> *_1_54.csv
    """
    assert type in ['text', 'num'], f"adaptable item attribute feature must be in ['text', 'num'], got '{type}'."
    path = args.text_attribute_feature_save_path if type == 'text' else args.num_attribute_feature_save_path
    if not os.path.exists(path):
        print(f"[WARN] {type} attribute source file not found: {path}, skip adapted output.")
        return

    start_1, num = resolve_attribute_slice(
        feature_path=path,
        item_top_pct=args.item_top_pct,
        start_idx_1=args.finetune_attribute_start_idx,
        num=args.finetune_attribute_num
    )

    df = pd.read_csv(path)
    total = len(df)
    if total == 0:
        print(f"[WARN] adapted {type} attribute: empty source file, skip.")
        return

    # 1-based -> 0-based 切片
    start_0 = max(0, start_1 - 1)
    # 有效数量（防止越界）
    effective_num = max(0, min(num, total - start_0))
    if effective_num == 0:
        print(f"[WARN] adapted {type} attribute: start_1={start_1} beyond total={total}, skip.")
        return
    end_0_excl = start_0 + effective_num
    end_1 = start_1 + effective_num - 1  # 用于文件名，1-based（闭区间）

    df_slice = df.iloc[start_0:end_0_excl]

    path_dir = os.path.dirname(path)
    file_name = os.path.basename(path)
    prefix, ext = os.path.splitext(file_name)
    if os.path.basename(path_dir) == 'tmp':
        adapted_dir = os.path.dirname(path_dir)
    else:
        adapted_dir = path_dir
    adapted_save_path = os.path.join(adapted_dir, f'{prefix}_{start_1}_{end_1}{ext}')
    df_slice.to_csv(adapted_save_path, index=False)
    print(f"adapted {type} attribute have saved to {adapted_save_path}, the length of it is {len(df_slice)}")

def resolve_attribute_slice(feature_path, item_top_pct, start_idx_1=None, num=None):
    """
    解析 attribute 的 1-based 起点与数量：
    - start_idx_1: 未指定时默认 1
    - num: 未指定或<=0 时，按 item_top_pct 自动计算数量（向上取整）
    """
    df = pd.read_csv(feature_path)
    total = len(df)
    if total == 0:
        return 1, 0

    start_1 = 1 if start_idx_1 is None else max(1, int(start_idx_1))
    start_0 = start_1 - 1
    if start_0 >= total:
        return start_1, 0

    remain = total - start_0
    if (num is None) or (int(num) <= 0):
        auto_num = total if item_top_pct >= 100 else math.ceil(total * max(0.0, item_top_pct) / 100.0)
        use_num = max(0, min(auto_num, remain))
    else:
        use_num = max(0, min(int(num), remain))
    return start_1, use_num

# ===================== 入口 =====================

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, default=DEFAULT_DATASET,
                        help='数据集名称，用于自动补全 data/<dataset>/ 与 output/<dataset>/ 路径')
    # 元数据与评论
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')
    parser.add_argument('--review_path', type=str, default='data/review.csv')

    # Top 百分比控制（核心改动）
    parser.add_argument('--item_top_pct', type=float, default=100.0,
                        help='仅保留 item_id 升序前 X%% 的物品（用于 review/image 特征获取）')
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
    parser.add_argument('--vllm_relevance_max_tokens', type=int, default=8)
    parser.add_argument('--vllm_feature_max_tokens', type=int, default=192)
    parser.add_argument('--vllm_summary_max_tokens', type=int, default=256)
    parser.add_argument('--vllm_finalize_max_features', type=int, default=48,
                        help='finalize 阶段最多保留多少条 feature / description 参与汇总')
    parser.add_argument('--vllm_finalize_max_feature_chars', type=int, default=240,
                        help='finalize 阶段每条 feature / description 最多保留多少字符')
    parser.add_argument('--vision_image_cache_dir', type=str, default='output/tmp/vision_image_cache')
    parser.add_argument('--vision_download_workers', type=int, default=16)
    parser.add_argument('--vision_download_timeout', type=int, default=15)
    parser.add_argument('--vision_download_log_examples', type=int, default=5,
                        help='预下载失败时最多打印多少条失败示例；其余仅做数量汇总')
    parser.add_argument('--item_image_max_num', type=int, default=sys.maxsize)
    parser.add_argument('--review_image_max_num', type=int, default=sys.maxsize)

    # 特征数据保存
    parser.add_argument('--text_attribute_feature_save_path', type=str, default='output/tmp/text_attribute_feature.csv')
    parser.add_argument('--num_attribute_feature_save_path', type=str, default='output/tmp/num_attribute_feature.csv')
    parser.add_argument('--review_feature_save_path_prefix', type=str, default='output/review_feature')  # 分片前缀
    parser.add_argument('--image_feature_save_path_prefix', type=str, default='output/image_feature')    # 分片前缀
    # 串行流水中间结果前缀
    parser.add_argument('--review_base_mid_save_path_prefix', type=str, default='output/tmp/review_base_mid')
    parser.add_argument('--review_vision_mid_save_path_prefix', type=str, default='output/tmp/review_vision_mid')
    parser.add_argument('--image_vision_mid_save_path_prefix', type=str, default='output/tmp/image_vision_mid')
    parser.add_argument('--feature_save_path_suffix', type=str, default='csv')  # 后缀
    parser.add_argument('--item_review_start_idx', type=int, default=0)  # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--item_image_start_idx', type=int, default=0)   # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--save_step', type=int, default=1000)

    # 特征数据汇总
    parser.add_argument('--combine', action='store_true', default=False)
    parser.add_argument('--combine_types', nargs='*', default=['review', 'image'])

    # 微调数据生成
    parser.add_argument('--generate_finetune_data', action='store_true', default=False)
    parser.add_argument('--finetune_attribute_start_idx', type=int, default=None,
                        help='1-based 起点；默认自动用 1')
    parser.add_argument('--finetune_attribute_num', type=int, default=None,
                        help='attribute 数量；默认按 item_top_pct 自动计算')
    parser.add_argument('--item_feature_finetune_data_save_path', type=str, default='output/item_feature.json')

    args = parser.parse_args()
    _apply_dataset_paths(args)
    if args.num_workers < 1:
        raise ValueError('--num_workers must be >= 1')

    try:
        # 读取
        meta_items = read_meta_item(args.meta_item_path)
        review_df = read_review(args.review_path)

        # Top 物品列表（用于 review/image）
        top_items = select_top_items(meta_items, args.item_top_pct, strategy=args.subset_strategy, review_df=review_df)

        # 获取与保存特征
        feature_types = args.feature_types
        if 'attribute' in feature_types:
            # 属性特征对 Top 过滤通常不必做（保留全量更利于下游）；若需要也可在此加选择器
            num_features, text_features = get_feature_directly(meta_items)
            save_attribute_feature(args.num_attribute_feature_save_path, num_features, type='num')
            save_attribute_feature(args.text_attribute_feature_save_path, text_features, type='text')

        if 'review' in feature_types:
            get_and_save_feature_with_llm(top_items, args, type='review', review_df=review_df)

        if 'image' in feature_types:
            get_and_save_feature_with_llm(top_items, args, type='image')

        # 串行 API 流水（与 feature_types 独立，可单独执行）
        if args.get_review_base_stage:
            get_and_save_review_base_stage(top_items, review_df, args)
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
            if 'review' in combine_types:
                combine_feature_file(args, type='review')
            if 'image' in combine_types:
                combine_feature_file(args, type='image')

        # 生成微调数据
        if args.generate_finetune_data:
            generate_finetune_data(meta_items, args)
    finally:
        _close_offline_llms()
