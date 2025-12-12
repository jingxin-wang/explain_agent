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

from attribute_feature import extract_attribute_feature
from review_feature import extract_review_feature
from image_feature import extract_image_feature
from combine_item_feature import get_finetune_data

# ===================== 读取 =====================

def read_meta_item(meta_item_path):
    meta_item_df = pd.read_csv(meta_item_path)
    meta_items = meta_item_df.set_index('item_id')[['title', 'imageURL', 'price', 'feature', 'description', 'brand']].fillna('').to_dict('index')
    return meta_items

def read_review(review_path):
    return pd.read_csv(review_path)

# ===================== Top 物品筛选 =====================

def select_top_items(meta_items: dict, item_top_pct: float):
    """按 item_id 升序，取前 item_top_pct% 物品，返回 [(item_id, meta_item), ...] 的列表"""
    all_items = sorted(meta_items.items(), key=lambda x: x[0])  # 按 item_id 升序
    total = len(all_items)
    if item_top_pct >= 100:
        keep_n = total
    else:
        keep_n = math.ceil(total * max(0.0, item_top_pct) / 100.0)
    kept = all_items[:keep_n]
    print(f"[Top Items] total={total}, keep_pct={item_top_pct}%, keep_count={keep_n}, "
          f"max_item_id_kept={kept[-1][0] if kept else None}")
    return kept  # list[(item_id, meta_item dict)]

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
            features = get_feature_with_llm_slice(
                items_slice=items_slice,
                api_type=args.api_type,
                image_max_num=args.review_image_max_num,
                type='review',
                review_df=review_df
            )
        else:
            features = get_feature_with_llm_slice(
                items_slice=items_slice,
                api_type=args.api_type,
                image_max_num=args.item_image_max_num,
                type='image',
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
    tmp_path = 'output/tmp/'
    os.makedirs(tmp_path, exist_ok=True)
    for _, _, file_path in chain:
        dest_path = f'output/tmp/{os.path.basename(file_path)}'
        if os.path.abspath(file_path) != os.path.abspath(save_path):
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
                # 1-based 的起点与数量，交给 get_finetune_data 内部理解或你自行维持
                single = get_finetune_data(
                    feature_path, meta_items, type=t,
                    attribute_start_idx=cfg['attribute_start_idx'],
                    attribute_num=cfg['attribute_num']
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

    start_1 = int(args.finetune_attribute_start_idx)  # 1-based
    num = int(args.finetune_attribute_num)
    if num <= 0:
        print(f"[WARN] adapted {type} attribute: num <= 0, skip.")
        return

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

    prefix, ext = os.path.splitext(path)
    adapted_save_path = f'{prefix}_{start_1}_{end_1}{ext}'
    df_slice.to_csv(adapted_save_path, index=False)
    print(f"adapted {type} attribute have saved to {adapted_save_path}, the length of it is {len(df_slice)}")

# ===================== 入口 =====================

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    # 元数据与评论
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')
    parser.add_argument('--review_path', type=str, default='data/review.csv')

    # Top 百分比控制（核心改动）
    parser.add_argument('--item_top_pct', type=float, default=100.0,
                        help='仅保留 item_id 升序前 X%% 的物品（用于 review/image 特征获取）')

    # 特征数据获取
    parser.add_argument('--feature_types', nargs='*', default=[], choices=['attribute', 'review', 'image'])
    parser.add_argument('--api_type', type=str, default='local', choices=['local', 'qwen', 'deepseek'])
    parser.add_argument('--item_image_max_num', type=int, default=sys.maxsize)
    parser.add_argument('--review_image_max_num', type=int, default=sys.maxsize)

    # 特征数据保存
    parser.add_argument('--text_attribute_feature_save_path', type=str, default='output/text_attribute_feature.csv')
    parser.add_argument('--num_attribute_feature_save_path', type=str, default='output/num_attribute_feature.csv')
    parser.add_argument('--review_feature_save_path_prefix', type=str, default='output/review_feature')  # 分片前缀
    parser.add_argument('--image_feature_save_path_prefix', type=str, default='output/image_feature')    # 分片前缀
    parser.add_argument('--feature_save_path_suffix', type=str, default='csv')  # 后缀
    parser.add_argument('--item_review_start_idx', type=int, default=0)  # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--item_image_start_idx', type=int, default=0)   # 起始下标（相对于筛后 top 列表）
    parser.add_argument('--save_step', type=int, default=25)

    # 特征数据汇总
    parser.add_argument('--combine', action='store_true', default=False)
    parser.add_argument('--combine_types', nargs='*', default=['review', 'image'])

    # 微调数据生成
    parser.add_argument('--generate_finetune_data', action='store_true', default=False)
    parser.add_argument('--finetune_attribute_start_idx', type=int, default=1)   # 1-based 起点（默认从 1 开始）
    parser.add_argument('--finetune_attribute_num', type=int, default=100)
    parser.add_argument('--item_feature_finetune_data_save_path', type=str, default='output/item_feature.json')

    args = parser.parse_args()

    # 读取
    meta_items = read_meta_item(args.meta_item_path)
    review_df = read_review(args.review_path)

    # Top 物品列表（用于 review/image）
    top_items = select_top_items(meta_items, args.item_top_pct)  # list[(item_id, meta_item)]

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
