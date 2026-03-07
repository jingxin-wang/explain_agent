import pandas as pd
import random
import ast
from item_feature_prompt_template import cn_prompt_template, en_prompt_template
from api_module3 import call_base_llm, call_vision_llm

min_text_num = 0  # 评论文本最小长度
max_text_num = float('inf') # 评论文本最大长度

def str2bool_relevance(relevance_str):
    if isinstance(relevance_str, bool): 
        return relevance_str
    if isinstance(relevance_str, str):
        text = relevance_str.strip()
        lower = text.lower()
        if lower in {"true", "yes", "1"}:
            return True
        if lower in {"false", "no", "0"}:
            return False
        # Be tolerant to extra generated text such as "True." / "False\nbecause ..."
        if lower.startswith("true"):
            return True
        if lower.startswith("false"):
            return False
        try:
            relevance = ast.literal_eval(text.capitalize())
            if isinstance(relevance, bool):
                return relevance
        except (SyntaxError, ValueError):
            pass
    return None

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

def filter_review(reviews):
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
    return filtered_reviews


def extract_review_feature(review_df, item_id, item_title, api_type, image_max_num):
    reviews = get_item_review(review_df, item_id)
    # 数据清洗与过滤
    filtered_reviews = filter_review(reviews)
    review_features = []
    for review in filtered_reviews:
        review_text = review['text']
        # 判断 物品 与 评论 相关性
        item_relevance_prompt = random.choice(en_prompt_template['item_relevance']).format(item_title=item_title, review=review_text)
        is_item_elevance_str = call_base_llm(api_type, item_relevance_prompt)
        is_item_relevance = str2bool_relevance(is_item_elevance_str)
        if is_item_relevance == None: continue # 若模型解析错误或者解析的不是bool变量则跳过这条评论
        if is_item_relevance:
            if 'image' in review:
                image_urls = _safe_image_urls(review.get('image'))
                if not image_urls:
                    continue
                # 判断 评论文本 与 附带图像 相关性
                image_relevance_prompt = random.choice(en_prompt_template['image_relevance']).format(item_title=item_title, review=review_text)
                is_image_relevance_str = call_vision_llm(api_type, image_relevance_prompt, image_urls[:image_max_num])  # 最好使用 qwen-vl 大参数模型 api 对于判断评论文本和图片相关性更好。最大支持 max_image_nums 张图片
                is_image_relevance = str2bool_relevance(is_image_relevance_str)
                if is_image_relevance == None: continue # 若模型解析错误或者解析的不是bool变量则跳过这条评论
                if is_image_relevance:
                    prompt = random.choice(en_prompt_template['single_review_with_image']).format(item_title=item_title, single_item_review=review_text)
                    review_feature = call_vision_llm(api_type, prompt, image_urls[:image_max_num])
                else:
                    prompt = random.choice(en_prompt_template['single_review_no_image']).format(item_title=item_title, single_item_review=review_text)
                    review_feature = call_base_llm(api_type, prompt)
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
