import pandas as pd
import argparse
import os
import shutil
import sys
import ast
from tqdm import tqdm
import json
import random
from attribute_feature import extract_attribute_feature
from review_feature import extract_review_feature
from image_feature import extract_image_feature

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
    ]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))

def read_meta_item(meta_item_path):
    meta_item_df = pd.read_csv(meta_item_path)
    meta_items = meta_item_df.set_index('item_id')[['title', 'imageURL', 'price', 'feature', 'description', 'brand']].fillna('').to_dict('index')
    return meta_items

def read_review(review_path):
    return pd.read_csv(review_path)

def get_feature_directly(meta_items):
    num_features, text_features = dict(), dict()
    for item_id, meta_item in meta_items.items():
        num_feature, text_feature = extract_attribute_feature(meta_item)
        num_features[item_id] = num_feature
        text_features[item_id] = text_feature
    return num_features, text_features

def save_attribute_feature(save_path, features, type):
    assert type in ['num', 'text'], f"Item attribute feature name must be in the ['num', 'text']. Your '{type}' is invalid."
    try:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        if type == 'num':
            sorted_features = dict(sorted(features.items()))
            df = pd.DataFrame.from_dict(sorted_features, orient='index').reset_index(names=['item_id'])
        elif type == 'text':
            df = pd.DataFrame(sorted(features.items()), columns=['item_id', 'feature'])
            df['feature'] = df['feature'].str.replace('\n', r'\n') # 为了阅读方便（同上）
        df.to_csv(save_path, index=False)
        print(f'item {type} attribute feature have saved to {save_path}')
    except Exception as e:
        raise RuntimeError(f'there is a problem when write item {type} attribute feature: {e}') from e

def get_feature_with_llm(meta_items, api_type, image_max_num, start_idx, end_idx, type, review_df=None):
    assert type in ['review', 'image'], f"Item feature obtained using LLM must be in the ['review', 'image']. Your '{type}' is invalid."
    features = dict()
    for item_id, meta_item in tqdm(sorted(meta_items.items())[start_idx:end_idx], desc=f'get item {type} feature from {start_idx+1} to {end_idx}'):
        item_title = meta_item['title']
        if type == 'review':
            feature = extract_review_feature(review_df, item_id, item_title, api_type, image_max_num)
        elif type == 'image':
            image_urls = meta_item['imageURL']
            if image_urls != '':
                image_urls = ast.literal_eval(image_urls)
                feature = extract_image_feature(item_title, image_urls[:image_max_num], api_type)
            else:
                feature = ''
        features[item_id] = feature
    return features

def batch_save_feature(features, save_path_prefix, save_path_suffix, start_idx, end_idx, type):
    assert type in ['review', 'image'], f"Batch saved item feature must be in the ['review', 'image']. Your '{type}' is invalid."
    try:
        save_path = f'{save_path_prefix}_{start_idx+1}_{end_idx}.{save_path_suffix}'
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        df = pd.DataFrame(list(features.items()), columns=['item_id', 'feature'])
        df[f'feature'] = df[f'feature'].str.replace('\n', r'\n')  # 为了阅读方便 （一行一个记录，方便通过行号查看记录数量）
        df.to_csv(save_path, index=False)
        print(f'item {type} feature have saved to {save_path}')
    except Exception as e:
        raise RuntimeError(f'there is a problem when write item {type} feature: {e}') from e

# 在 Amazon Review 数据集中每个物品一定是有评论的，但不一定有物品图片。评论中有可能有图片
def get_and_save_feature_with_llm(meta_items, args, type, review_df=None):
    assert type in ['review', 'image'], f"Item feature acquisition and saving using LLM must be in the ['review', 'image']. Your '{type}' is invalid."
    start_idx = getattr(args, f'item_{type}_start_idx')
    end_idx = start_idx + getattr(args, f'item_{type}_num')
    save_step = args.save_step
    for current_start_idx in range(start_idx, end_idx, save_step):
        # 获取特征
        current_end_idx = current_start_idx + save_step
        kwargs = {
            'meta_items': meta_items,
            'api_type': args.api_type,
            'start_idx': current_start_idx,
            'end_idx': current_end_idx,
            'type': type
        }
        if type == 'review':
            kwargs.update({
                'image_max_num': args.review_image_max_num,
                'review_df': review_df
            })
        elif type == 'image':
            kwargs.update({
                'image_max_num': args.item_image_max_num,
            })
        features = get_feature_with_llm(**kwargs)
        save_path_prefix = getattr(args, f'{type}_feature_save_path_prefix')
        # 保存特征
        batch_save_feature(features,
                            save_path_prefix=save_path_prefix,
                            save_path_suffix=args.feature_save_path_suffix,
                            start_idx=current_start_idx, 
                            end_idx=current_end_idx,
                            type=type)

def combine_feature_file(args, type):
    assert type in ['review', 'image'], f"Combined feature must be in the ['review', 'image']. Your '{type}' is invalid."
    save_path_prefix = getattr(args, f'{type}_feature_save_path_prefix')
    save_path_suffix = args.feature_save_path_suffix
    start_idx = getattr(args, f'item_{type}_start_idx')
    end_idx = start_idx + getattr(args, f'item_{type}_num')
    save_path = f'{save_path_prefix}_{start_idx+1}_{end_idx}.{save_path_suffix}'
    save_step = args.save_step
    file_paths = list()
    for current_start_idx in range(start_idx, end_idx, save_step):
        current_end_idx = current_start_idx + save_step
        
        file_path = f'{str(save_path_prefix)}_{current_start_idx+1}_{current_end_idx}.{save_path_suffix}'
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{file_path} doesn't exist.")
        file_paths.append(file_path)
    dfs = [pd.read_csv(f'{file_path}', header=0, names=['item_id', 'feature']) for file_path in file_paths]
    df = pd.concat(dfs, ignore_index=True)
    df = df.sort_values(by='item_id')
    df.to_csv(save_path, index=False)
    # 将 temp 文件保存到 output/tmp目录下
    tmp_path = f'output/{args.dataset}/tmp/'
    os.makedirs(tmp_path, exist_ok=True)
    for file_path in file_paths:
        dest_path = f'{tmp_path}{os.path.basename(file_path)}'
        shutil.move(file_path, dest_path)
    print(f"The {type} feature has been saved to {save_path}, and the temporary files involved are also saved to {tmp_path}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, default=DEFAULT_DATASET,
                        help='数据集名称，用于自动补全 data/<dataset>/ 与 output/<dataset>/ 路径')
    # 元数据读取
    parser.add_argument('--meta_item_path', type=str, default='data/meta_item.csv')
    parser.add_argument('--review_path', type=str, default='data/review.csv')
    # 特征数据获取
    parser.add_argument('--feature_types', nargs='*', default=[], choices=['attribute', 'review', 'image'])
    parser.add_argument('--api_type', type=str, default='local', choices=['local', 'qwen', 'deepseek'])
    parser.add_argument('--item_image_max_num', type=int, default=sys.maxsize)
    parser.add_argument('--review_image_max_num', type=int, default=sys.maxsize)
    # 特征数据保存
    parser.add_argument('--text_attribute_feature_save_path', type=str, default='output/text_attribute_feature.csv')
    parser.add_argument('--num_attribute_feature_save_path', type=str, default='output/num_attribute_feature.csv')
    parser.add_argument('--review_feature_save_path_prefix', type=str, default='output/review_feature')  # 分批获取物品评论特征，前缀
    parser.add_argument('--image_feature_save_path_prefix', type=str, default='output/image_feature')  # 分批获取物品图片特征（有些物品可能没有图片），前缀
    parser.add_argument('--feature_save_path_suffix', type=str, default='csv') # 后缀
    parser.add_argument('--item_review_start_idx', type=int, default=0)
    parser.add_argument('--item_review_num', type=int, default=100)
    parser.add_argument('--item_image_start_idx', type=int, default=0)
    parser.add_argument('--item_image_num', type=int, default=100)
    parser.add_argument('--save_step', type=int, default=25)
    # 特征数据汇总
    parser.add_argument('--combine', action='store_true', default=False)
    parser.add_argument('--combine_types', nargs='*', default=['review', 'image'])
    args = parser.parse_args()
    _apply_dataset_paths(args)
    
    # 读取数据
    meta_items = read_meta_item(args.meta_item_path)
    review_df = read_review(args.review_path)
    # 分类型获取物品特征并保存
    feature_types = args.feature_types
    if 'attribute' in feature_types:
        num_features, text_features = get_feature_directly(meta_items)
        save_attribute_feature(args.num_attribute_feature_save_path, num_features, type='num')
        save_attribute_feature(args.text_attribute_feature_save_path, text_features, type='text')
    if 'review' in feature_types:
        get_and_save_feature_with_llm(meta_items, args, type='review', review_df=review_df)
    if 'image' in feature_types:
        get_and_save_feature_with_llm(meta_items, args, type='image')
    # 汇总物品特征（评论特征及图像特征）
    if args.combine:
        combine_types = args.combine_types
        if 'review' in combine_types:
            combine_feature_file(args, type='review')
        if 'image' in combine_types:
            combine_feature_file(args, type='image')
