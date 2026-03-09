import argparse
import pandas as pd
from tqdm import tqdm
from user_interest import (
    judge_review_with_base_llm,
    str2bool_good_review,
    build_good_review_prompt,
    build_review_interest_prompt,
    build_review_interest_from_signals_prompt,
    build_history_interest_prompt,
    build_history_interest_summary_prompt,
    build_user_interest_summary_prompt,
    build_single_review_interest_prompt,
    build_single_review_interest_with_image_prompt,
    clean_interest_snippet,
    postprocess_interest_pair,
)
from api_module2 import (
    configure_local_vllm,
    close_local_vllm,
    call_base_llm,
    call_base_llm_batch,
    call_vision_llm,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
import os
import shutil
import random
import json
import math
import glob
import re
import ast
import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from user_interest_prompt_template import en_prompt_template
from vllm_offline import OfflineTextLLM, OfflineVisionLLM, VLLMConfig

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
        "review_path",
        "meta_item_path",
        "history_path",
        "good_review_save_path_prefix",
        "review_base_mid_save_path_prefix",
        "review_vision_mid_save_path_prefix",
        "review_interest_save_path_prefix",
        "interact_interest_save_path_prefix",
        "user_interest_save_path_prefix",
        "user_interest_finetune_data_save_path",
        "vision_image_cache_dir",
    ]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))

finetune_cn_template = {
    "instruction": [
        "给定用户评论及历史交互，推理用户决策过程。",
        "基于提供的用户评论和历史交互记录，逐步分析并阐释用户的决策逻辑与动机。",
        "请根据用户的当前评论与其历史行为数据，推断其做出特定选择或评价背后的原因和思考路径。",
        "解构用户行为：结合即时反馈（评论）和长期模式（历史交互），还原用户的决策推导过程。",
        "扮演用户决策分析师。这份用户评论和历史交互数据揭示了用户哪些深层的需求、偏好和决策驱动因素？请详细推理。",
    ],
    "system": [
        "用户决策推理任务，用一段清晰流畅的用中文回答我，要求准确自然。",
        "请用中文直接回答下述决策问题。推理过程应清晰、准确，语言表达力求自然流畅，避免冗余。",
        "请用流畅的中文为我提供决策推理。我希望你的思考是准确的，但表达方式是自然、易于理解和执行的。",
        "用中文处理这个决策任务。你的回答应言简意赅、切中要害，同时保证推理的准确性和语言的自然度。",
        "你是一个决策助手。请根据提供的数据和指令，用中文进行严谨的推理，最终给出一个流畅、准确且易于理解的回答。",
    ],
}

finetune_en_template = {
    "instruction": [
        "Summarize the user's interests from review evidence and historical interactions.",
        "Based on the provided review evidence and historical interaction records, infer the user's stable interests.",
        "Please extract both review-based interest and history-based interest from the user's behavior data.",
        "Deconstruct user preference signals by combining review evidence and long-term interaction patterns.",
        "Act as a user preference analyst. What review-based and history-based interests does this user exhibit?"
    ],
    "system": [
        "Please respond in clear and fluent English. Output exactly two lines: review_interest and history_interest. Each line must contain only a natural and coherent English description of the corresponding interest, not a list of keywords or short phrases. Start directly with the interest content, without lead-ins like 'Based on the reviews' or 'We can infer'.",
        "Summarize the user's interests in English. Keep the answer natural and formatted as review_interest / history_interest, and make each field a coherent English description rather than a few words. Do not add any introductory wording before the content.",
        "You are a user preference assistant. Output only two English lines: review_interest and history_interest. Each line should be a fluent and coherent English description, and should not begin with boilerplate such as 'From the provided data'.",
        "Handle this user-interest summarization task in English. Be accurate and avoid extra explanation, but do not reduce the answer to keywords; each field must be a natural, coherent description that starts directly with the interest itself.",
        "Use the evidence to infer stable user interests. Return only review_interest and history_interest in natural English, with each field written as a coherent description and without introductory phrases or meta-commentary."
    ],
}

# ===================== 基础读取 =====================

def read_item_title(path):
    df = pd.read_csv(path)
    item_titles = df.set_index('item_id')[['title']].fillna('').to_dict('index')
    return item_titles

def read_review_info(path):
    df = pd.read_csv(path)
    review_info_df = df[['user_id', 'item_id', 'reviewText']].copy().to_numpy()
    return review_info_df


def read_review_table(path):
    df = pd.read_csv(path)
    if 'reviewText' not in df.columns:
        raise KeyError(f"review.csv missing required column: reviewText ({path})")
    if 'image' not in df.columns:
        df['image'] = ''
    keep_cols = ['user_id', 'item_id', 'reviewText', 'image']
    return df[keep_cols].copy()

def read_user_inters(path):
    user_interactions = dict()
    with open(path, 'r') as f:
        next(f)  # 跳过第一行
        for line in f:
            parts = line.strip().split(' ')
            if not parts or len(parts) < 2:
                continue
            user_id = int(parts[0])
            item_ids = [int(item_id) for item_id in parts[1].split(',') if item_id]
            user_interactions[user_id] = item_ids
    return user_interactions

# ===================== 范围计算与过滤 =====================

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

    # hybrid: 70% 均匀覆盖，30% 优先活跃样本
    coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
    spread_selected = _spread_select(sorted_ids, coverage_n)
    selected = set(spread_selected)
    remaining_ranked = sorted(
        (cur_id for cur_id in sorted_ids if cur_id not in selected),
        key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id)
    )
    need = keep_n - len(selected)
    for cur_id in remaining_ranked[:need]:
        selected.add(cur_id)
    if len(selected) < keep_n:
        for cur_id in sorted_ids:
            if cur_id not in selected:
                selected.add(cur_id)
                if len(selected) == keep_n:
                    break
    return selected


def _activity_stats(selected_ids, activity_map):
    if not selected_ids:
        return 0.0, 0, 0
    values = [int(activity_map.get(cur_id, 0)) for cur_id in selected_ids]
    return sum(values) / len(values), min(values), max(values)


def compute_top_id_sets(user_inters, item_titles, review_arr, user_top_pct, item_top_pct, strategy='hybrid'):
    """根据百分比计算保留的用户/物品集合。

    strategy:
    - range: 原逻辑，按 ID 升序取前 X%
    - spread: 在全 ID 范围均匀抽样
    - hybrid: 默认。70% 均匀覆盖 + 30% 活跃度优先
    """
    all_user_ids = sorted(list(user_inters.keys()))
    total_users = len(all_user_ids)
    keep_users = total_users if user_top_pct >= 100 else math.ceil(total_users * (max(0.0, user_top_pct) / 100.0))
    user_activity = {user_id: len(items) for user_id, items in user_inters.items()}
    kept_user_ids = _select_ids(all_user_ids, keep_users, user_activity, strategy)

    all_item_ids = sorted(list(item_titles.keys()))
    total_items = len(all_item_ids)
    keep_items = total_items if item_top_pct >= 100 else math.ceil(total_items * (max(0.0, item_top_pct) / 100.0))
    item_activity_counter = Counter(int(row[1]) for row in review_arr) if len(review_arr) > 0 else Counter()
    kept_item_ids = _select_ids(all_item_ids, keep_items, item_activity_counter, strategy)

    user_avg_act, user_min_act, user_max_act = _activity_stats(kept_user_ids, user_activity)
    item_avg_act, item_min_act, item_max_act = _activity_stats(kept_item_ids, item_activity_counter)

    print("[Range Check] Users: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
        total_users, user_top_pct, keep_users, strategy, user_avg_act, user_min_act, user_max_act
    ))
    print("[Range Check] Items: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
        total_items, item_top_pct, keep_items, strategy, item_avg_act, item_min_act, item_max_act
    ))

    return kept_user_ids, kept_item_ids, total_users, total_items, keep_users, keep_items

def filter_reviews_by_range(review_arr, kept_user_ids, kept_item_ids):
    """按保留集合过滤 review 三元组 (user_id, item_id, review_text)"""
    if review_arr.size == 0:
        return review_arr
    filtered = [row for row in review_arr if int(row[0]) in kept_user_ids and int(row[1]) in kept_item_ids]
    return pd.DataFrame(filtered, columns=['user_id','item_id','review']).to_numpy()

# ===================== 统计符合条件数量 =====================

def stat_eligible_counts(review_arr, user_inters, item_titles):
    """
    统计过滤后的 review_arr 中，满足用户兴趣抽取可处理条件的样本数量，
    并给出剔除原因分布。
    条件：user存在、item存在、item在该user的历史中（可index）。
    """
    total_after_filter = len(review_arr)
    ok = 0
    miss_user = 0
    miss_item = 0
    not_in_user_history = 0

    ok_user_ids = set()
    ok_item_ids = set()

    for user_id, item_id, _ in review_arr:
        user_id = int(user_id)
        item_id = int(item_id)

        if user_id not in user_inters:
            miss_user += 1
            continue
        if item_id not in item_titles:
            miss_item += 1
            continue
        try:
            _ = user_inters[user_id].index(item_id)
        except ValueError:
            not_in_user_history += 1
            continue

        ok += 1
        ok_user_ids.add(user_id)
        ok_item_ids.add(item_id)

    return {
        "total_after_filter": total_after_filter,
        "eligible": ok,
        "miss_user": miss_user,
        "miss_item": miss_item,
        "not_in_user_history": not_in_user_history,
        "eligible_unique_users": len(ok_user_ids),
        "eligible_unique_items": len(ok_item_ids),
    }


def _spread_pick(seq, keep_n):
    if keep_n <= 0 or len(seq) <= keep_n:
        return list(seq)
    positions = [round(i * (len(seq) - 1) / max(1, keep_n - 1)) for i in range(keep_n)]
    out, seen = [], set()
    for pos in positions:
        if pos not in seen:
            out.append(seq[pos])
            seen.add(pos)
    return out


def _limit_history_titles(hist_items, max_items):
    if max_items <= 0 or len(hist_items) <= max_items:
        return list(hist_items)
    return list(hist_items[-max_items:])


def _format_review_samples(review_samples):
    lines = []
    for idx, sample in enumerate(review_samples, start=1):
        item_title = sample['item_title']
        review_text = str(sample['review']).replace("\n", " ").strip()
        lines.append(f"{idx}. item: {item_title}; review: {review_text}")
    return "\n".join(lines)


def _merge_user_payload(target, ctx):
    sample = {
        'item_id': ctx['item_id'],
        'item_title': ctx['item_title'],
        'review': ctx['review'],
    }
    target['review_samples'].append(sample)
    if len(ctx['hist_items']) > len(target['hist_items']):
        target['hist_items'] = list(ctx['hist_items'])
    target['history_titles'] = list(target['hist_items'])


def _build_user_payloads_from_review_arr(review_arr, user_inters, item_titles):
    payloads = {}
    for user_id, item_id, review_text in review_arr:
        ctx = _build_user_interest_context(user_id, item_id, review_text, user_inters, item_titles)
        if ctx is None:
            continue
        user_id = ctx['user_id']
        payload = payloads.setdefault(
            user_id,
            {
                'user_id': user_id,
                'review_samples': [],
                'hist_items': list(ctx['hist_items']),
                'history_titles': list(ctx['hist_items']),
            },
        )
        _merge_user_payload(payload, ctx)
    return [payloads[user_id] for user_id in sorted(payloads.keys())]


def _build_user_payloads_from_good_review(chain, user_inters, item_titles):
    payloads = {}
    total_good_input_rows = 0
    for _, _, fp in chain:
        good_df = pd.read_csv(fp)
        for _, row in good_df.iterrows():
            if not (_is_true_like(row.get('is_eligible', False)) and _is_true_like(row.get('is_good_review', False))):
                continue
            ctx = _build_user_interest_context(row['user_id'], row['item_id'], row['review'], user_inters, item_titles)
            if ctx is None:
                continue
            total_good_input_rows += 1
            user_id = ctx['user_id']
            payload = payloads.setdefault(
                user_id,
                {
                    'user_id': user_id,
                    'review_samples': [],
                    'hist_items': list(ctx['hist_items']),
                    'history_titles': list(ctx['hist_items']),
                },
            )
            _merge_user_payload(payload, ctx)
    payload_list = [payloads[user_id] for user_id in sorted(payloads.keys())]
    return payload_list, total_good_input_rows


def _sample_user_payload(payload, args):
    review_samples = list(payload['review_samples'])
    hist_items = list(payload['hist_items'])
    if args.user_review_max_samples > 0:
        review_samples = _spread_pick(review_samples, args.user_review_max_samples)
    hist_items = _limit_history_titles(hist_items, args.user_history_max_items)
    return {
        'user_id': payload['user_id'],
        'review_samples': review_samples,
        'hist_items': hist_items,
        'history_titles': hist_items,
    }


def _parse_interest_outputs(outputs, interest_type):
    parsed = []
    for answer in outputs:
        parsed.append(postprocess_interest_pair("", answer, interest_type))
    return parsed


def _generate_user_interest_rows(user_payloads, args, desc_prefix):
    rows = []
    if not user_payloads:
        return rows

    if is_local_vllm_enabled(args.api_type):
        progress = tqdm(total=len(user_payloads), desc=desc_prefix, leave=True)
        try:
            for batch_payloads in _batched(user_payloads, args.vllm_batch_size):
                review_prompts = [
                    build_review_interest_prompt(payload['review_samples'], 1.0)
                    for payload in batch_payloads
                ]
                history_prompts = [
                    build_history_interest_prompt(payload['hist_items'], 1.0)
                    for payload in batch_payloads
                ]
                review_outputs = _parse_interest_outputs(
                    call_base_llm_batch(args.api_type, review_prompts),
                    'review_interest',
                )
                history_outputs = _parse_interest_outputs(
                    call_base_llm_batch(args.api_type, history_prompts),
                    'history_interest',
                )
                for payload, review_out, history_out in zip(batch_payloads, review_outputs, history_outputs):
                    _, review_interest = review_out
                    _, history_interest = history_out
                    if (not review_interest) and (not history_interest):
                        continue
                    rows.append({
                        'user_id': payload['user_id'],
                        'review_samples': _format_review_samples(payload['review_samples']),
                        'history_titles': str(payload['history_titles']),
                        'review_interest': review_interest,
                        'history_interest': history_interest,
                    })
                progress.update(len(batch_payloads))
        finally:
            progress.close()
        return rows

    iterator = tqdm(user_payloads, desc=desc_prefix)
    for payload in iterator:
        review_answer = call_base_llm(args.api_type, build_review_interest_prompt(payload['review_samples'], 1.0))
        _, review_interest = postprocess_interest_pair("", review_answer, 'review_interest')
        history_answer = call_base_llm(args.api_type, build_history_interest_prompt(payload['hist_items'], 1.0))
        _, history_interest = postprocess_interest_pair("", history_answer, 'history_interest')
        if (not review_interest) and (not history_interest):
            continue
        rows.append({
            'user_id': payload['user_id'],
            'review_samples': _format_review_samples(payload['review_samples']),
            'history_titles': str(payload['history_titles']),
            'review_interest': review_interest,
            'history_interest': history_interest,
        })
    return rows

# ===================== 两阶段流水（阶段1：good_review） =====================

def _build_user_interest_context(user_id, item_id, review_text, user_inters, item_titles):
    user_id = int(user_id)
    item_id = int(item_id)

    if item_id not in item_titles or user_id not in user_inters:
        return None

    item_title = item_titles[item_id]['title']
    user_inter = user_inters[user_id]

    try:
        cut_pos = user_inter.index(item_id)
    except ValueError:
        return None

    user_hists = user_inter[:cut_pos]
    hist_items = [item_titles[cur_item_id]['title'] for cur_item_id in user_hists if cur_item_id in item_titles]
    return {
        "user_id": user_id,
        "item_id": item_id,
        "review": review_text,
        "item_title": item_title,
        "hist_items": hist_items,
    }


def get_and_save_good_review(user_inters, item_titles, review_arr, args):
    """
    阶段1：仅调用 base API 判断评论质量。
    输出字段：sample_idx, user_id, item_id, review, is_eligible, is_good_review
    """
    start_idx = getattr(args, 'user_interest_start_idx')
    end_idx = len(review_arr)
    save_step = args.good_review_save_step

    if start_idx >= end_idx:
        print(f"[Warning] 有效样本数为 {len(review_arr)}，start_idx={start_idx} 已超出可用范围，跳过 good_review。")
        return

    total_to_run = end_idx - start_idx
    total_chunks = math.ceil(total_to_run / save_step)
    print(f"[GOOD] run plan: total_samples={total_to_run}, save_step={save_step}, total_chunks={total_chunks}, range=[{start_idx+1},{end_idx}]")

    for current_start_idx in range(start_idx, end_idx, save_step):
        current_end_idx = min(current_start_idx + save_step, end_idx)
        rows = []

        samples = []
        for offset, (user_id, item_id, review_text) in enumerate(review_arr[current_start_idx:current_end_idx]):
            sample_idx = current_start_idx + offset
            ctx = _build_user_interest_context(user_id, item_id, review_text, user_inters, item_titles)
            if ctx is None:
                rows.append({
                    'sample_idx': sample_idx,
                    'user_id': int(user_id),
                    'item_id': int(item_id),
                    'review': review_text,
                    'is_eligible': False,
                    'is_good_review': False,
                })
                continue
            samples.append((sample_idx, ctx['user_id'], ctx['item_id'], ctx['review']))

        if is_local_vllm_enabled(args.api_type) and samples:
            rows.extend(_run_good_review_batch_vllm(samples, args))
        elif args.num_workers > 1 and len(samples) > 1:
            with ThreadPoolExecutor(max_workers=args.num_workers) as executor:
                future_map = {
                    executor.submit(judge_review_with_base_llm, review_text, args.api_type): (sample_idx, user_id, item_id, review_text)
                    for sample_idx, user_id, item_id, review_text in samples
                }
                for future in tqdm(as_completed(future_map), total=len(future_map), desc=f"[GOOD] {current_start_idx+1}-{current_end_idx}"):
                    sample_idx, user_id, item_id, review_text = future_map[future]
                    try:
                        is_eligible, is_good_review = future.result()
                    except Exception as exc:
                        print(f"[GOOD][WARN] sample_idx={sample_idx} failed: {exc}")
                        is_eligible, is_good_review = True, False
                    rows.append({
                        'sample_idx': sample_idx,
                        'user_id': user_id,
                        'item_id': item_id,
                        'review': review_text,
                        'is_eligible': bool(is_eligible),
                        'is_good_review': bool(is_good_review),
                    })
        else:
            for sample_idx, user_id, item_id, review_text in tqdm(samples, desc=f"[GOOD] {current_start_idx+1}-{current_end_idx}"):
                is_eligible, is_good_review = judge_review_with_base_llm(review_text, args.api_type)
                rows.append({
                    'sample_idx': sample_idx,
                    'user_id': user_id,
                    'item_id': item_id,
                    'review': review_text,
                    'is_eligible': bool(is_eligible),
                    'is_good_review': bool(is_good_review),
                })

        good_df = pd.DataFrame(rows, columns=['sample_idx', 'user_id', 'item_id', 'review', 'is_eligible', 'is_good_review'])
        if not good_df.empty:
            good_df = good_df.sort_values(by='sample_idx').reset_index(drop=True)
            good_df['review'] = good_df['review'].astype(str).str.replace('\n', r'\n')

        save_path = f'{args.good_review_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.good_review_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        good_df.to_csv(save_path, index=False)
        print(f'[GOOD] saved: {save_path} | rows={len(good_df)}')

# ===================== 两阶段流水（阶段2：user interest） =====================

def _is_true_like(value):
    if isinstance(value, bool):
        return value
    if pd.isna(value):
        return False
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'yes', 'y'}
    return False


def _batched(seq, batch_size):
    batch_size = max(1, int(batch_size))
    for start in range(0, len(seq), batch_size):
        yield seq[start:start + batch_size]


def _safe_review_image_urls(image_urls_raw):
    if image_urls_raw is None or (isinstance(image_urls_raw, float) and pd.isna(image_urls_raw)):
        return []
    if isinstance(image_urls_raw, list):
        return [u for u in image_urls_raw if isinstance(u, str) and u.strip()]
    if isinstance(image_urls_raw, str):
        text = image_urls_raw.strip()
        if not text:
            return []
        try:
            parsed = ast.literal_eval(text)
        except Exception:
            return []
        if isinstance(parsed, list):
            return [u for u in parsed if isinstance(u, str) and u.strip()]
    return []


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
        if not isinstance(url, str) or not url.strip() or url in seen:
            continue
        seen.add(url)
        valid_urls.append(url)

    if not valid_urls:
        return {}

    print(f"[PREFETCH] {desc}: unique_images={len(valid_urls)}, workers={args.vision_download_workers}")
    mapping = {}
    fail_examples = []
    success_count = 0
    fail_count = 0
    cache_hit_count = 0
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
        f"[PREFETCH] {desc} finished: requested={len(valid_urls)}, "
        f"success={success_count}, failed={fail_count}, cache_hit={cache_hit_count}"
    )
    for url, err in fail_examples:
        print(f"[WARN] image prefetch failed: {url} ({err})")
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


_TEXT_LLM = None
_VISION_LLM = None


def _get_offline_text_llm(args):
    global _TEXT_LLM
    if _TEXT_LLM is None:
        if not args.vllm_model_path:
            raise ValueError("--vllm_model_path is required when --text_infer_backend vllm is used.")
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
                "--vllm_vision_model_path or --vllm_model_path is required when --vision_infer_backend vllm is used."
            )
        print(
            "[vLLM] init vision model:",
            model_path,
            (
                f"(max_model_len={args.vllm_max_model_len}, max_num_seqs={args.vllm_max_num_seqs}, "
                f"max_images={args.vllm_max_images_per_prompt})"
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


def _close_stage_llms():
    global _TEXT_LLM, _VISION_LLM
    for llm in (_TEXT_LLM, _VISION_LLM):
        if llm is not None:
            try:
                llm.close()
            except Exception:
                pass
    _TEXT_LLM = None
    _VISION_LLM = None


def _normalize_review_text(review_text):
    return str(review_text or "").replace("\\n", "\n").replace("\r", "\n").strip()


def _eligible_review_rows(review_df, user_inters, item_titles):
    rows = []
    for sample_idx, row in enumerate(review_df.itertuples(index=False)):
        user_id = int(getattr(row, "user_id"))
        item_id = int(getattr(row, "item_id"))
        review_text = _normalize_review_text(getattr(row, "reviewText"))
        ctx = _build_user_interest_context(user_id, item_id, review_text, user_inters, item_titles)
        if ctx is None:
            continue
        image_urls = _safe_review_image_urls(getattr(row, "image", ''))
        rows.append({
            'sample_idx': sample_idx,
            'user_id': user_id,
            'item_id': item_id,
            'item_title': ctx['item_title'],
            'review_text': review_text,
            'hist_items': list(ctx['hist_items']),
            'image_urls': image_urls,
        })
    return rows


def _build_user_payloads_from_review_rows(review_rows):
    payloads = {}
    for row in review_rows:
        user_id = int(row['user_id'])
        payload = payloads.setdefault(
            user_id,
            {
                'user_id': user_id,
                'review_samples': [],
                'hist_items': list(row['hist_items']),
                'history_titles': list(row['hist_items']),
            },
        )
        payload['review_samples'].append({
            'item_id': row['item_id'],
            'item_title': row['item_title'],
            'review': row['review_text'],
            'review_text': row['review_text'],
            'image_urls': list(row.get('image_urls', [])),
        })
        if len(row['hist_items']) > len(payload['hist_items']):
            payload['hist_items'] = list(row['hist_items'])
            payload['history_titles'] = list(row['hist_items'])
    return [payloads[user_id] for user_id in sorted(payloads.keys())]


def _filter_user_payloads_for_save(user_payloads, kept_user_ids):
    kept_user_ids = set(kept_user_ids or [])
    if not kept_user_ids:
        return list(user_payloads)
    return [payload for payload in user_payloads if int(payload['user_id']) in kept_user_ids]


def _run_good_review_batch_vllm(samples, args):
    rows = []
    pending = {}
    for sample_idx, user_id, item_id, review_text in samples:
        pending[sample_idx] = {
            'sample_idx': sample_idx,
            'user_id': user_id,
            'item_id': item_id,
            'review': review_text,
            'is_eligible': True,
            'is_good_review': False,
        }

    progress = tqdm(total=len(samples), desc="[GOOD][vLLM]", leave=True)
    try:
        ordered_ids = list(pending.keys())
        next_pending = {}
        progress.set_postfix_str(f"pending={len(ordered_ids)}")
        for batch_ids in _batched(ordered_ids, args.vllm_batch_size):
            prompts = [
                build_good_review_prompt(pending[sample_idx]['review'], 1.0)
                for sample_idx in batch_ids
            ]
            try:
                outputs = call_base_llm_batch(args.api_type, prompts)
            except Exception as exc:
                tqdm.write(f"[GOOD][WARN] batch failed: {exc}")
                for sample_idx in batch_ids:
                    next_pending[sample_idx] = pending[sample_idx]
                continue
            finalized_now = 0
            for sample_idx, output in zip(batch_ids, outputs):
                parsed = str2bool_good_review(output)
                if parsed is None:
                    next_pending[sample_idx] = pending[sample_idx]
                    continue
                row = pending[sample_idx]
                row['is_good_review'] = bool(parsed)
                rows.append(row)
                finalized_now += 1
            if finalized_now:
                progress.update(finalized_now)
            progress.refresh()
        pending = next_pending
    finally:
        unresolved = len(pending)
        if unresolved:
            progress.update(unresolved)
        progress.close()

    rows.extend(pending.values())
    rows.sort(key=lambda x: x['sample_idx'])
    return rows


def get_and_save_user_interest_from_good_review(user_inters, item_titles, args):
    """
    阶段2：读取阶段1结果，按用户聚合并抽取用户兴趣。
    """
    start_idx_plus_1 = args.user_interest_start_idx + 1
    good_chunks = _discover_chunks(args.good_review_save_path_prefix, args.good_review_save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in good_chunks}

    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1

    print(f"[USER-INTEREST] discovered good_review chunks total={len(good_chunks)}; chained from start={start_idx_plus_1}: {len(chain)}")
    if not chain:
        raise FileNotFoundError(
            f"未找到以 start={start_idx_plus_1} 开头的连续 good_review 分片。"
            f"请先运行 --get_good_review 生成 {args.good_review_save_path_prefix}_{start_idx_plus_1}_XXXX.{args.good_review_save_path_suffix}"
        )

    user_payloads, total_good_input_rows = _build_user_payloads_from_good_review(chain, user_inters, item_titles)
    user_payloads = _filter_user_payloads_for_save(user_payloads, getattr(args, 'kept_user_ids', None))
    print(f"[USER-INTEREST] run plan: good_rows={total_good_input_rows}, eligible_users={len(user_payloads)}, save_step={args.save_step}")

    start_idx = args.user_interest_start_idx
    end_idx = len(user_payloads)
    if start_idx >= end_idx:
        print(f"[Warning] eligible user count={end_idx}, user_interest_start_idx={start_idx} out of range, skip.")
        return

    for current_start_idx in range(start_idx, end_idx, args.save_step):
        current_end_idx = min(current_start_idx + args.save_step, end_idx)
        chunk_payloads = [
            _sample_user_payload(payload, args)
            for payload in user_payloads[current_start_idx:current_end_idx]
        ]
        rows = _generate_user_interest_rows(chunk_payloads, args, f"[USER-INTEREST] {current_start_idx+1}-{current_end_idx}")
        interest_df = pd.DataFrame(rows, columns=['user_id', 'review_samples', 'history_titles', 'review_interest', 'history_interest'])
        save_path = f'{args.user_interest_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.user_interest_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        interest_df.to_csv(save_path, index=False)
        print(f'[USER-INTEREST] saved: {save_path} | rows={len(interest_df)} | user_input_rows={len(chunk_payloads)}')

# ===================== 兼容旧流程：单阶段立即跑完 =====================

def get_and_save_user_interest(user_inters, item_titles, review_arr, args):
    get_and_save_good_review(user_inters, item_titles, review_arr, args)
    get_and_save_user_interest_from_good_review(user_inters, item_titles, args)


def _extract_bool(text: str) -> bool:
    parsed = str2bool_good_review(text)
    return parsed is True


def _generate_interest_with_retries(prompts, args, interest_type, desc, show_progress=True):
    if not prompts:
        return []

    outputs = [""] * len(prompts)
    pending = list(range(len(prompts)))
    max_attempts = max(1, int(getattr(args, "interest_retry_max_attempts", 1)))

    for attempt in range(1, max_attempts + 1):
        if not pending:
            break
        current_prompts = [prompts[idx] for idx in pending]
        attempt_desc = desc if max_attempts == 1 else f"{desc} [attempt {attempt}/{max_attempts}]"
        if args.text_infer_backend == 'vllm':
            batch_outputs = _get_offline_text_llm(args).generate_texts(
                current_prompts,
                max_new_tokens=args.vllm_summary_max_tokens,
                batch_size=args.vllm_batch_size,
                desc=attempt_desc,
                show_progress=show_progress,
            )
        else:
            iterator = current_prompts if not show_progress else tqdm(current_prompts, desc=attempt_desc)
            batch_outputs = [call_base_llm(args.api_type, prompt) for prompt in iterator]

        next_pending = []
        for idx, output in zip(pending, batch_outputs):
            outputs[idx] = output
            _, cleaned = postprocess_interest_pair("", output, interest_type)
            if not cleaned:
                next_pending.append(idx)
        pending = next_pending

    return outputs


def _extract_interest_text(output, interest_type):
    _, cleaned = postprocess_interest_pair("", output, interest_type)
    if cleaned:
        return cleaned
    return clean_interest_snippet("" if output is None else str(output))


def _format_review_signal_samples(signal_rows):
    lines = []
    for idx, row in enumerate(signal_rows, start=1):
        item_title = str(row.get('item_title', '')).strip()
        review_signal = str(row.get('review_signal', '')).strip()
        if not review_signal:
            continue
        lines.append(f"{idx}. item: {item_title}; review: {review_signal}")
    return "\n".join(lines)


def _build_review_base_rows_vllm(user_payloads, args):
    llm = _get_offline_text_llm(args)
    rows = []
    interest_prompts = []
    interest_meta = []
    for payload in user_payloads:
        row = {
            'user_id': payload['user_id'],
            'base_interests': [],
            'vision_candidates': [],
        }
        rows.append(row)
        for sample in payload['review_samples']:
            if sample['image_urls']:
                row['vision_candidates'].append({
                    'item_title': sample['item_title'],
                    'review_text': sample['review_text'],
                    'image_urls': sample['image_urls'][:args.review_image_max_num],
                })
            else:
                interest_prompts.append(build_single_review_interest_prompt(sample['item_title'], sample['review_text']))
                interest_meta.append(row)

    if interest_prompts:
        interest_outputs = llm.generate_texts(
            interest_prompts,
            max_new_tokens=args.vllm_interest_max_tokens,
            batch_size=args.vllm_batch_size,
            desc="[REVIEW-BASE][vLLM] single_review_interest",
        )
        for row, output in zip(interest_meta, interest_outputs):
            cleaned = clean_interest_snippet(output)
            if cleaned:
                row['base_interests'].append(cleaned)
    return rows


def get_and_save_review_base_stage(review_df, user_inters, item_titles, args):
    review_rows = _eligible_review_rows(review_df, user_inters, item_titles)
    user_payloads = _build_user_payloads_from_review_rows(review_rows)
    user_payloads = _filter_user_payloads_for_save(user_payloads, getattr(args, 'kept_user_ids', None))
    start_idx = args.review_start_idx
    end_idx = len(user_payloads)
    save_step = args.save_step
    if start_idx >= end_idx:
        print(f"[Warning] eligible user count={end_idx}, review_start_idx={start_idx} out of range, skip.")
        return
    print(f"[REVIEW-BASE] run plan: total_users={end_idx - start_idx}, save_step={save_step}, range=[{start_idx+1},{end_idx}]")

    for current_start_idx in range(start_idx, end_idx, save_step):
        current_end_idx = min(current_start_idx + save_step, end_idx)
        chunk_payloads = user_payloads[current_start_idx:current_end_idx]
        if args.text_infer_backend == 'vllm':
            rows = _build_review_base_rows_vllm(chunk_payloads, args)
        else:
            def worker(payload):
                out_row = {
                    'user_id': payload['user_id'],
                    'base_interests': [],
                    'vision_candidates': [],
                }
                for sample in payload['review_samples']:
                    if sample['image_urls']:
                        out_row['vision_candidates'].append({
                            'item_title': sample['item_title'],
                            'review_text': sample['review_text'],
                            'image_urls': sample['image_urls'][:args.review_image_max_num],
                        })
                        continue
                    prompt = build_single_review_interest_prompt(sample['item_title'], sample['review_text'])
                    cleaned = clean_interest_snippet(call_base_llm(args.api_type, prompt))
                    if cleaned:
                        out_row['base_interests'].append(cleaned)
                return out_row

            rows = _run_in_workers(
                inputs=chunk_payloads,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[REVIEW-BASE] {current_start_idx+1}-{current_end_idx}",
            )

        out_df = pd.DataFrame(rows)
        out_df['base_interests'] = out_df['base_interests'].apply(_json_dumps)
        out_df['vision_candidates'] = out_df['vision_candidates'].apply(_json_dumps)
        save_path = f'{args.review_base_mid_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.review_mid_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        out_df.to_csv(save_path, index=False)
        print(f"[REVIEW-BASE] saved: {save_path} | rows={len(out_df)}")


def _build_review_vision_rows_vllm(records, args, local_image_map):
    llm = _get_offline_vision_llm(args)
    rows = []
    feature_prompts = []
    feature_images = []
    feature_meta = []
    for row in records:
        out_row = {
            'user_id': int(row['user_id']),
            'base_interests': _json_loads(row.get('base_interests', ''), []),
            'vision_interests': [],
        }
        rows.append(out_row)
        for cand in _json_loads(row.get('vision_candidates', ''), []):
            if not isinstance(cand, dict):
                continue
            image_urls = [local_image_map.get(url) for url in _safe_review_image_urls(cand.get('image_urls'))[:args.review_image_max_num]]
            image_urls = [u for u in image_urls if isinstance(u, str) and u.strip()]
            if not image_urls:
                continue
            feature_prompts.append(build_single_review_interest_with_image_prompt(cand.get('item_title', ''), cand.get('review_text', '')))
            feature_images.append(image_urls)
            feature_meta.append(out_row)

    if feature_prompts:
        feature_outputs = llm.generate_texts(
            feature_prompts,
            feature_images,
            max_new_tokens=args.vllm_interest_max_tokens,
            batch_size=args.vllm_vision_batch_size,
            desc="[REVIEW-VISION][vLLM] single_review_interest",
        )
        for out_row, output in zip(feature_meta, feature_outputs):
            cleaned = clean_interest_snippet(output)
            if cleaned:
                out_row['vision_interests'].append(cleaned)
    return rows


def get_and_save_review_vision_stage(args):
    start_idx_plus_1 = args.review_start_idx + 1
    base_chunks = _discover_chunks(args.review_base_mid_save_path_prefix, args.review_mid_save_path_suffix)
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
                for cand in _json_loads(row.get('vision_candidates', ''), []):
                    if isinstance(cand, dict):
                        urls.extend(_safe_review_image_urls(cand.get('image_urls'))[:args.review_image_max_num])
            local_image_map = _prefetch_images_to_local(urls, args, desc=f"[REVIEW-VISION] {s}-{e}")
            out_rows = _build_review_vision_rows_vllm(records, args, local_image_map)
        else:
            def worker(row):
                out_row = {
                    'user_id': int(row['user_id']),
                    'base_interests': _json_loads(row.get('base_interests', ''), []),
                    'vision_interests': [],
                }
                for cand in _json_loads(row.get('vision_candidates', ''), []):
                    if not isinstance(cand, dict):
                        continue
                    review_text = cand.get('review_text', '')
                    image_urls = _safe_review_image_urls(cand.get('image_urls'))[:args.review_image_max_num]
                    if not image_urls:
                        continue
                    prompt = build_single_review_interest_with_image_prompt(cand.get('item_title', ''), review_text)
                    cleaned = clean_interest_snippet(call_vision_llm(args.api_type, prompt, image_urls))
                    if cleaned:
                        out_row['vision_interests'].append(cleaned)
                return out_row

            out_rows = _run_in_workers(
                inputs=records,
                worker_fn=worker,
                num_workers=args.num_workers,
                desc=f"[REVIEW-VISION] {s}-{e}",
            )
        out_df = pd.DataFrame(out_rows)
        out_df['base_interests'] = out_df['base_interests'].apply(_json_dumps)
        out_df['vision_interests'] = out_df['vision_interests'].apply(_json_dumps)
        save_path = f'{args.review_vision_mid_save_path_prefix}_{s}_{e}.{args.review_mid_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        out_df.to_csv(save_path, index=False)
        print(f"[REVIEW-VISION] saved: {save_path} | rows={len(out_df)}")


def get_and_save_review_finalize_stage(review_df, user_inters, item_titles, args):
    start_idx_plus_1 = args.review_start_idx + 1
    vision_chunks = _discover_chunks(args.review_vision_mid_save_path_prefix, args.review_mid_save_path_suffix)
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
        prompts = []
        metas = []
        rows = []
        for record in records:
            user_id = int(record['user_id'])
            review_signals = []
            for text in _json_loads(record.get('base_interests', ''), []):
                cleaned = clean_interest_snippet(text)
                if cleaned:
                    review_signals.append({'item_title': 'review', 'review_signal': cleaned})
            for text in _json_loads(record.get('vision_interests', ''), []):
                cleaned = clean_interest_snippet(text)
                if cleaned:
                    review_signals.append({'item_title': 'review', 'review_signal': cleaned})
            review_evidence = _format_review_signal_samples(review_signals)
            rows.append({
                'user_id': user_id,
                'review_interest': '',
            })
            if not review_evidence:
                continue
            prompts.append(build_review_interest_from_signals_prompt(review_evidence))
            metas.append(rows[-1])

        outputs = _generate_interest_with_retries(
            prompts,
            args,
            'review_interest',
            desc=f"[REVIEW-FINAL] {s}-{e}",
            show_progress=True,
        )

        for meta, output in zip(metas, outputs):
            _, review_interest = postprocess_interest_pair("", output, 'review_interest')
            meta['review_interest'] = review_interest

        out_df = pd.DataFrame(rows, columns=['user_id', 'review_interest'])
        save_path = f'{args.review_interest_save_path_prefix}_{s}_{e}.{args.user_interest_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        out_df.to_csv(save_path, index=False)
        print(f"[REVIEW-FINAL] saved: {save_path} | rows={len(out_df)}")


def _segment_hist_items(hist_items, segment_size):
    segment_size = max(1, int(segment_size))
    hist_items = list(hist_items)
    return [hist_items[start:start + segment_size] for start in range(0, len(hist_items), segment_size)]


def get_and_save_interact_stage(review_df, user_inters, item_titles, args):
    user_payloads = _build_user_payloads_from_review_rows(_eligible_review_rows(review_df, user_inters, item_titles))
    user_payloads = _filter_user_payloads_for_save(user_payloads, getattr(args, 'kept_user_ids', None))
    start_idx = args.user_interest_start_idx
    end_idx = len(user_payloads)
    if start_idx >= end_idx:
        print(f"[Warning] eligible user count={end_idx}, user_interest_start_idx={start_idx} out of range, skip interact stage.")
        return

    for current_start_idx in range(start_idx, end_idx, args.save_step):
        current_end_idx = min(current_start_idx + args.save_step, end_idx)
        chunk_payloads = user_payloads[current_start_idx:current_end_idx]
        rows = []
        seg_prompts = []
        seg_meta = []
        row_map = {}

        for payload in chunk_payloads:
            row = {
                'user_id': payload['user_id'],
                'history_titles': str(payload['history_titles']),
                'history_interest': '',
            }
            rows.append(row)
            row_map[payload['user_id']] = row
            hist_items = list(payload['hist_items'])
            segments = _segment_hist_items(hist_items, args.user_history_segment_size)
            for seg in segments:
                seg_prompts.append(build_history_interest_prompt(seg, 1.0))
                seg_meta.append(payload['user_id'])

        seg_outputs = []
        if seg_prompts:
            if args.text_infer_backend == 'vllm':
                seg_outputs = _get_offline_text_llm(args).generate_texts(
                    seg_prompts,
                    max_new_tokens=args.vllm_interest_max_tokens,
                    batch_size=args.vllm_batch_size,
                    desc=f"[INTERACT][SEG] {current_start_idx+1}-{current_end_idx}",
                    show_progress=True,
                )
            else:
                seg_outputs = [
                    call_base_llm(args.api_type, prompt)
                    for prompt in tqdm(seg_prompts, desc=f"[INTERACT][SEG] {current_start_idx+1}-{current_end_idx}")
                ]

        partial_map = {payload['user_id']: [] for payload in chunk_payloads}
        for user_id, output in zip(seg_meta, seg_outputs):
            history_interest = _extract_interest_text(output, 'history_interest')
            if history_interest:
                partial_map[user_id].append(history_interest)

        final_prompts = []
        final_meta = []
        for payload in chunk_payloads:
            user_id = payload['user_id']
            partial_summaries = partial_map.get(user_id, [])
            if not partial_summaries:
                final_prompts.append(build_history_interest_prompt(payload['hist_items'], 1.0))
                final_meta.append((user_id, partial_summaries, True))
                continue
            final_prompts.append(build_history_interest_summary_prompt(partial_summaries))
            final_meta.append((user_id, partial_summaries, False))

        final_outputs = _generate_interest_with_retries(
            final_prompts,
            args,
            'history_interest',
            desc=f"[INTERACT][FINAL] {current_start_idx+1}-{current_end_idx}",
            show_progress=True,
        )

        for (user_id, partial_summaries, used_direct_history), output in zip(final_meta, final_outputs):
            final_interest = _extract_interest_text(output, 'history_interest')
            if not final_interest and partial_summaries:
                final_interest = max(partial_summaries, key=len)
            row_map[user_id]['history_interest'] = final_interest

        out_df = pd.DataFrame(rows, columns=['user_id', 'history_titles', 'history_interest'])
        save_path = f'{args.interact_interest_save_path_prefix}_{current_start_idx+1}_{current_end_idx}.{args.user_interest_save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        out_df.to_csv(save_path, index=False)
        print(f"[INTERACT] saved: {save_path} | rows={len(out_df)}")

# ===================== 分片发现与合并（连续链条） =====================

_RANGE_RE = re.compile(r'.*_(\d+)_(\d+)\.[^.]+$')

def _discover_chunks(save_path_prefix, save_path_suffix):
    """
    返回与 prefix/suffix 匹配的所有分片 (start, end, path)；不做起点过滤。
    """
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

def combine_user_interest_file(args):
    start_idx_plus_1 = args.user_interest_start_idx + 1
    review_chunks = _discover_chunks(args.review_interest_save_path_prefix, args.user_interest_save_path_suffix)
    interact_chunks = _discover_chunks(args.interact_interest_save_path_prefix, args.user_interest_save_path_suffix)

    def _build_chain(chunks):
        by_start = {s: (e, fp) for s, e, fp in chunks}
        chain = []
        cur_start = start_idx_plus_1
        while cur_start in by_start:
            e, fp = by_start[cur_start]
            chain.append((cur_start, e, fp))
            cur_start = e + 1
        return chain

    review_chain = _build_chain(review_chunks)
    interact_chain = _build_chain(interact_chunks)
    print(f"[COMBINE] review_chain={len(review_chain)}, interact_chain={len(interact_chain)}, start={start_idx_plus_1}")

    if review_chain:
        review_df = pd.concat([pd.read_csv(fp) for _, _, fp in review_chain], ignore_index=True)
    else:
        review_df = pd.DataFrame(columns=['user_id', 'review_interest'])
    if interact_chain:
        interact_df = pd.concat([pd.read_csv(fp) for _, _, fp in interact_chain], ignore_index=True)
    else:
        interact_df = pd.DataFrame(columns=['user_id', 'history_titles', 'history_interest'])

    if review_df.empty and interact_df.empty:
        raise FileNotFoundError("未找到 review/interact 用户兴趣分片，请先运行对应阶段。")

    review_save_path = None
    if not review_df.empty:
        review_df = review_df[['user_id', 'review_interest']].copy()
        review_df['review_interest'] = review_df['review_interest'].fillna('').astype(str).str.strip()
        review_df = review_df.rename(columns={'review_interest': 'interest'})
        review_df = review_df.sort_values(by=['user_id']).drop_duplicates(subset=['user_id'], keep='last')
        review_max_end = review_chain[-1][1]
        review_save_path = f'{args.review_interest_save_path_prefix}_{start_idx_plus_1}_{review_max_end}.{args.user_interest_save_path_suffix}'
        os.makedirs(os.path.dirname(review_save_path), exist_ok=True)
        review_df.to_csv(review_save_path, index=False)
        print(f"[COMBINE] saved review_interest: {review_save_path} | rows={len(review_df)}")

    interact_save_path = None
    if not interact_df.empty:
        interact_df = interact_df[['user_id', 'history_interest']].copy()
        interact_df['history_interest'] = interact_df['history_interest'].fillna('').astype(str).str.strip()
        interact_df = interact_df.rename(columns={'history_interest': 'interest'})
        interact_df = interact_df.sort_values(by=['user_id']).drop_duplicates(subset=['user_id'], keep='last')
        interact_max_end = interact_chain[-1][1]
        interact_save_path = f'{args.interact_interest_save_path_prefix}_{start_idx_plus_1}_{interact_max_end}.{args.user_interest_save_path_suffix}'
        os.makedirs(os.path.dirname(interact_save_path), exist_ok=True)
        interact_df.to_csv(interact_save_path, index=False)
        print(f"[COMBINE] saved history_interest: {interact_save_path} | rows={len(interact_df)}")

    tmp_path = f'output/{args.dataset}/tmp/'
    os.makedirs(tmp_path, exist_ok=True)
    for chain, keep_path in ((review_chain, review_save_path), (interact_chain, interact_save_path)):
        for _, _, file_path in chain:
            dest_path = f'{tmp_path}{os.path.basename(file_path)}'
            if (keep_path is None) or (os.path.abspath(file_path) != os.path.abspath(keep_path)):
                shutil.move(file_path, dest_path)
    print("[COMBINE] done: merged shards into separate review/history interest files.")

# ===================== 生成微调数据（自动定位合并成果） =====================

def _locate_combined_file(save_path_prefix, save_path_suffix, start_idx_plus_1):
    """
    选择与起点 start_idx_plus_1 对应的“最长连续链条”的合并目标名：
    prefix_{start}_{max_end}.suffix
    若该目标文件尚不存在，返回该路径（供上游生成或报错提示）。
    """
    all_chunks = _discover_chunks(save_path_prefix, save_path_suffix)
    by_start = {s: (e, fp) for s, e, fp in all_chunks}

    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1

    if not chain:
        return None

    max_end = chain[-1][1]
    candidate = f'{save_path_prefix}_{start_idx_plus_1}_{max_end}.{save_path_suffix}'
    return candidate if os.path.exists(candidate) else candidate

def generate_finetune_data(user_inters, item_titles, args):
    start_idx_plus_1 = args.user_interest_start_idx + 1
    user_interest_path = _locate_combined_file(args.user_interest_save_path_prefix, args.user_interest_save_path_suffix, start_idx_plus_1)
    if (user_interest_path is None) or (not os.path.exists(user_interest_path)):
        raise FileNotFoundError(
            "未找到合并后的用户兴趣文件。请先运行 --combine（或确认合并文件已生成）：\n"
            f"  期望路径：{args.user_interest_save_path_prefix}_{start_idx_plus_1}_END.{args.user_interest_save_path_suffix}"
        )

    df = pd.read_csv(user_interest_path)
    finetune_jsons = []

    for _, row in df.iterrows():
        user_id = int(row['user_id'])
        user_interest = "" if pd.isna(row.get('user_interest', '')) else str(row.get('user_interest', '')).strip()

        if not user_interest:
            continue

        if user_id not in user_inters:
            continue

        hist_items = [item_titles[cur_item_id]['title'] for cur_item_id in user_inters[user_id] if cur_item_id in item_titles]
        history_titles = str(_limit_history_titles(hist_items, args.user_history_max_items))

        input_text = f'user historical interactions: {history_titles}'
        output_text = f"user_interest: {user_interest}"

        finetune_jsons.append({
            'instruction': random.choice(finetune_en_template['instruction']),
            'input': input_text,
            'output': output_text,
            'system': random.choice(finetune_en_template['system'])
        })

    print(f'user interest finetune data len: {len(finetune_jsons)}')
    random.shuffle(finetune_jsons)
    save_path = args.user_interest_finetune_data_save_path
    with open(save_path, 'w') as f:
        json.dump(finetune_jsons, f, indent=4)
    print(f'{len(finetune_jsons)} user interest records have saved to {save_path}')

# ===================== 入口 =====================

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, default=DEFAULT_DATASET,
                        help='数据集名称，用于自动补全 data/<dataset>/ 与 output/<dataset>/ 路径')
    # 数据读取
    parser.add_argument('--get', action='store_true', default=False,
                        help='兼容入口：先筛高质量评论，再抽取用户兴趣')
    parser.add_argument('--get_good_review', action='store_true', default=False,
                        help='阶段1：仅调用base API，判断是否good review并落盘')
    parser.add_argument('--get_user_interest_from_good_review', action='store_true', default=False,
                        help='阶段2：读取good_review中间结果，聚合成用户兴趣')
    parser.add_argument('--get_review_base_stage', action='store_true', default=False)
    parser.add_argument('--get_review_vision_stage', action='store_true', default=False)
    parser.add_argument('--get_review_finalize_stage', action='store_true', default=False)
    parser.add_argument('--get_interact_stage', action='store_true', default=False)

    parser.add_argument('--review_path', type=str, default='data/review.csv')
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')
    parser.add_argument('--history_path', type=str, default='data/history.csv')

    # 范围控制（按ID升序，取前百分比）
    parser.add_argument('--user_top_pct', type=float, default=100.0,
                        help='仅保留用户ID升序前X%%，默认100表示不过滤')
    parser.add_argument('--item_top_pct', type=float, default=100.0,
                        help='仅保留物品ID升序前Y%%，默认100表示不过滤')
    parser.add_argument('--subset_strategy', type=str, default='hybrid', choices=['range', 'spread', 'hybrid'],
                        help='top%% 子集选择策略：range=按最小ID截前X%%；spread=全范围均匀抽样；hybrid=70%%覆盖+30%%活跃优先')

    # API与并发
    parser.add_argument('--api_type', type=str, default='local', choices=['local', 'qwen', 'deepseek'])
    parser.add_argument('--text_infer_backend', type=str, default='api', choices=['api', 'vllm'],
                        help='local 模式下使用 OpenAI 兼容 API 或直接使用本地 vLLM')
    parser.add_argument('--vision_infer_backend', type=str, default='api', choices=['api', 'vllm'])
    parser.add_argument('--num_workers', type=int, default=1,
                        help='同一阶段内并发请求数（单模型多请求），用于提升GPU利用率')
    parser.add_argument('--vllm_model_path', type=str, default='',
                        help='--text_infer_backend vllm 时使用的 base 模型路径')
    parser.add_argument('--vllm_vision_model_path', type=str, default='',
                        help='--vision_infer_backend vllm 时使用的视觉模型路径')
    parser.add_argument('--vllm_tensor_parallel_size', type=int, default=1)
    parser.add_argument('--vllm_gpu_memory_utilization', type=float, default=0.85)
    parser.add_argument('--vllm_max_model_len', type=int, default=4096)
    parser.add_argument('--vllm_max_num_seqs', type=int, default=256)
    parser.add_argument('--vllm_max_images_per_prompt', type=int, default=4)
    parser.add_argument('--vllm_vision_batch_size', type=int, default=64)
    parser.add_argument('--vllm_vision_image_max_side', type=int, default=1280)
    parser.add_argument('--vllm_vision_image_max_pixels', type=int, default=1048576)
    parser.add_argument('--vllm_dtype', type=str, default='auto')
    parser.add_argument('--vllm_base_max_tokens', type=int, default=128)
    parser.add_argument('--vllm_judge_max_tokens', type=int, default=8)
    parser.add_argument('--vllm_interest_max_tokens', type=int, default=128)
    parser.add_argument('--vllm_summary_max_tokens', type=int, default=128)
    parser.add_argument('--vllm_batch_size', type=int, default=64,
                        help='离线 vLLM 单次 generate 的内部批大小')
    parser.add_argument('--interest_retry_max_attempts', type=int, default=3,
                        help='兴趣总结输出不符合格式时的最大重试次数（包含首次请求）')
    parser.add_argument('--user_review_max_samples', type=int, default=5,
                        help='每个用户最多保留多少条评论样本用于评论兴趣抽取')
    parser.add_argument('--user_history_max_items', type=int, default=30,
                        help='每个用户最多保留多少个历史交互物品用于历史兴趣抽取')
    parser.add_argument('--user_history_segment_size', type=int, default=20,
                        help='interact 兴趣抽取时每段历史交互的最大物品数')
    parser.add_argument('--review_image_max_num', type=int, default=4)
    parser.add_argument('--vision_image_cache_dir', type=str, default='output/tmp/vision_image_cache')
    parser.add_argument('--vision_download_workers', type=int, default=16)
    parser.add_argument('--vision_download_timeout', type=int, default=15)
    parser.add_argument('--vision_download_log_examples', type=int, default=5)

    # good_review 阶段落盘
    parser.add_argument('--good_review_save_path_prefix', type=str, default='output/good_review')
    parser.add_argument('--good_review_save_path_suffix', type=str, default='csv')
    parser.add_argument('--good_review_save_step', type=int, default=1000,
                        help='good_review 阶段分片步长（默认1000）')

    # review/interact 分阶段落盘
    parser.add_argument('--review_base_mid_save_path_prefix', type=str, default='output/tmp/review_base_mid')
    parser.add_argument('--review_vision_mid_save_path_prefix', type=str, default='output/tmp/review_vision_mid')
    parser.add_argument('--review_interest_save_path_prefix', type=str, default='output/review_interest')
    parser.add_argument('--interact_interest_save_path_prefix', type=str, default='output/interact_interest')
    parser.add_argument('--review_mid_save_path_suffix', type=str, default='csv')
    parser.add_argument('--review_start_idx', type=int, default=0)

    # user interest 阶段落盘
    parser.add_argument('--user_interest_save_path_prefix', type=str, default='output/user_interest')
    parser.add_argument('--user_interest_save_path_suffix', type=str, default='csv')
    parser.add_argument('--user_interest_start_idx', type=int, default=0)
    parser.add_argument('--save_step', type=int, default=25)

    # 用户兴趣数据汇总（基于 user_interest 分片）
    parser.add_argument('--combine', action='store_true', default=False)

    # 微调数据生成
    parser.add_argument('--generate_finetune_data', action='store_true', default=False)
    parser.add_argument('--user_interest_finetune_data_save_path', type=str, default='output/user_interest.json')

    # 仅统计
    parser.add_argument('--stat', action='store_true', default=False,
                        help='仅统计符合条件的样本数量与原因分布；若未指定其它动作则统计后退出')

    args = parser.parse_args()
    _apply_dataset_paths(args)

    if args.num_workers < 1:
        raise ValueError('--num_workers must be >= 1')
    if args.good_review_save_step < 1:
        raise ValueError('--good_review_save_step must be >= 1')
    if args.save_step < 1:
        raise ValueError('--save_step must be >= 1')
    if args.vllm_batch_size < 1:
        raise ValueError('--vllm_batch_size must be >= 1')
    if args.vllm_vision_batch_size < 1:
        raise ValueError('--vllm_vision_batch_size must be >= 1')
    if args.api_type == 'local' and args.text_infer_backend == 'vllm' and args.num_workers > 1:
        print('[vLLM] text backend is vllm; force num_workers=1 to avoid concurrent access to one offline engine.')
        args.num_workers = 1

    configure_local_vllm(
        enabled=(args.api_type == 'local' and args.text_infer_backend == 'vllm'),
        base_model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        base_max_tokens=args.vllm_base_max_tokens,
    )

    try:
        if args.get_good_review or args.get_user_interest_from_good_review or args.get:
            warmup_local_vllm(args.api_type, 'base')
        if args.api_type == 'local' and args.text_infer_backend == 'vllm' and (
            args.get_review_base_stage
            or args.get_review_finalize_stage
            or args.get_interact_stage
        ):
            _get_offline_text_llm(args)
        if args.api_type == 'local' and args.vision_infer_backend == 'vllm' and args.get_review_vision_stage:
            _get_offline_vision_llm(args)

        # 读取数据
        item_titles = read_item_title(args.meta_item_path)
        review_df = read_review_table(args.review_path)
        review_arr = read_review_info(args.review_path)
        user_inters = read_user_inters(args.history_path)

        # 范围计算与过滤
        kept_user_ids, kept_item_ids, total_users, total_items, keep_users, keep_items = compute_top_id_sets(
            user_inters=user_inters,
            item_titles=item_titles,
            review_arr=review_arr,
            user_top_pct=args.user_top_pct,
            item_top_pct=args.item_top_pct,
            strategy=args.subset_strategy,
        )
        args.kept_user_ids = kept_user_ids
        args.kept_item_ids = kept_item_ids
        filtered_review_arr = filter_reviews_by_range(review_arr, kept_user_ids, kept_item_ids)

        # 统计（可与其它动作并存；若仅stat则退出）
        if args.stat:
            stats = stat_eligible_counts(filtered_review_arr, user_inters, item_titles)
            print("[STAT] After pct-filter:")
            print(f"  reviews_total_after_filter = {stats['total_after_filter']}")
            print(f"  eligible_for_interest     = {stats['eligible']}")
            print(f"  eligible_unique_users     = {stats['eligible_unique_users']}")
            print(f"  eligible_unique_items     = {stats['eligible_unique_items']}")
            print("[STAT] Exclusion breakdown:")
            print(f"  miss_user            = {stats['miss_user']}")
            print(f"  miss_item            = {stats['miss_item']}")
            print(f"  not_in_user_history  = {stats['not_in_user_history']}")
            print("[STAT] Range summary:")
            print(f"  users_kept / total = {keep_users} / {total_users}")
            print(f"  items_kept / total = {keep_items} / {total_items}")
            if not (args.get or args.get_good_review or args.get_user_interest_from_good_review or args.combine or args.generate_finetune_data):
                raise SystemExit(0)

        # 单阶段（旧）
        if args.get:
            get_and_save_user_interest(user_inters, item_titles, review_arr, args)

        # 两阶段：第一阶段
        if args.get_good_review:
            get_and_save_good_review(user_inters, item_titles, review_arr, args)

        # 两阶段：第二阶段
        if args.get_user_interest_from_good_review:
            get_and_save_user_interest_from_good_review(user_inters, item_titles, args)

        if args.get_review_base_stage:
            get_and_save_review_base_stage(review_df, user_inters, item_titles, args)

        if args.get_review_vision_stage:
            get_and_save_review_vision_stage(args)

        if args.get_review_finalize_stage:
            get_and_save_review_finalize_stage(review_df, user_inters, item_titles, args)

        if args.get_interact_stage:
            get_and_save_interact_stage(review_df, user_inters, item_titles, args)

        # 合并（连续链条）
        if args.combine:
            combine_user_interest_file(args)

        # 生成微调数据（基于合并成果）
        if args.generate_finetune_data:
            generate_finetune_data(user_inters, item_titles, args)
    finally:
        close_local_vllm()
        _close_stage_llms()
