import pandas as pd
import random
import ast
from item_feature_prompt_template import cn_prompt_template, en_prompt_template
from api_module3 import call_base_llm, call_vision_llm

min_text_num = 0  # 评论文本最小长度
max_text_num = float('inf') # 评论文本最大长度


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


def _pick_reviews(seq, keep_n, strategy):
    if keep_n <= 0 or len(seq) <= keep_n:
        return list(seq)
    if strategy == 'head':
        return list(seq[:keep_n])
    if strategy == 'tail':
        return list(seq[-keep_n:])
    return _spread_pick(seq, keep_n)

def _safe_image_urls(image_urls_raw):
    if not isinstance(image_urls_raw, list):
        return []
    return [u for u in image_urls_raw if isinstance(u, str) and u.strip()]

def get_item_review(review_df, item_id):
    item_review_df = review_df[review_df['item_id'] == item_id].copy()
    reviews = list()
    for _, item_review in item_review_df.iterrows():  # 后续可加入 评论总结（summary）
        user_id = item_review['user_id']
        review_text = item_review['reviewText']
        if not pd.isna(item_review['image']):  # 评论中附带图片
            parsed = ast.literal_eval(item_review['image'])
            reviews.append({'user_id': user_id, 'text': review_text, 'image': _safe_image_urls(parsed)})
        else:
            reviews.append({'user_id': user_id, 'text': review_text})
    return reviews

def filter_review(reviews, max_review_samples=0, sample_strategy='spread'):
    # 1. 数据清洗：处理评论重复的记录（评论用户、文本和图片都重复）
    # 2. 数据过滤：
    #       2.1 过滤空评论
    #       2.2 指定评论范围 eg. len(review_text) >= min_text_num and len(review_text) <= max_text_num  (太小的信息量不够，太大的冗余内容多，LLM上下文长导致处理困难)
    seen_review = set()
    filtered_reviews = list()
    for review in reviews:
        review_text = review['text']
        if pd.isna(review_text): continue # 过滤空评论
        if not (len(review_text) >= min_text_num and len(review_text) <= max_text_num): continue  # 指定范围
        if 'image' in review:
            image_urls_str = ','.join(review['image'])
            identifier = (review['user_id'], review_text, image_urls_str)
        else:
            identifier = (review['user_id'], review_text)
        if identifier not in seen_review:
            filtered_reviews.append(review)
            seen_review.add(identifier)
    return _pick_reviews(filtered_reviews, max_review_samples, sample_strategy)


def extract_review_feature(review_df, item_id, item_title, api_type, image_max_num, max_review_samples=0, sample_strategy='spread'):
    reviews = get_item_review(review_df, item_id)
    # 数据清洗与过滤
    filtered_reviews = filter_review(reviews, max_review_samples=max_review_samples, sample_strategy=sample_strategy)
    review_features = []
    for review in filtered_reviews:
        review_text = review['text']
        if 'image' in review:
            image_urls = _safe_image_urls(review.get('image'))
            if not image_urls:
                continue
            prompt = random.choice(en_prompt_template['single_review_with_image']).format(item_title=item_title, single_item_review=review_text)
            review_feature = call_vision_llm(api_type, prompt, image_urls[:image_max_num])
        else:
            prompt = random.choice(en_prompt_template['single_review_no_image']).format(item_title=item_title, single_item_review=review_text)
            review_feature = call_base_llm(api_type, prompt)
        review_features.append(review_feature)
    if review_features:
        review_feature_str = str()
        for idx, review_feature in enumerate(review_features):
            review_feature_str += f'{idx+1}. {review_feature}\n'
        summary_prompt = random.choice(en_prompt_template['review_summary']).format(review_features=review_feature_str)
        summarized_review_feature = call_base_llm(api_type, summary_prompt)
    else:
        summarized_review_feature = None
    return summarized_review_feature
