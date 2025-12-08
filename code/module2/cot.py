from cot_prompt_template import en_prompt_template
from api_module2 import call_base_llm, call_reasoning_llm
import random
import pandas as pd
import ast

min_text_num = 0  # 评论文本最小长度
max_text_num = float('inf') # 评论文本最大长度

def good_review_judge(review_text):
    # 高质量评论需满足条件（初步筛选）
    # 1. 非空
    # 2. 评论数据范围 eg. len(review_text) >= min_text_num and len(review_text) <= max_text_num  (太小的信息量不够，太大的冗余内容多，LLM上下文长导致处理困难)
    if pd.isna(review_text): return False
    if not (len(review_text) >= min_text_num and len(review_text) <= max_text_num): return False
    return True

def str2bool_good_review(is_good_review_str):
    if isinstance(is_good_review_str, bool):
        return is_good_review_str
    if isinstance(is_good_review_str, str):
        try:
            is_good_review = ast.literal_eval(is_good_review_str.strip().capitalize())
            if isinstance(is_good_review, bool):
                return is_good_review
        except SyntaxError:
            pass
    return None

def extract_cot(item_title, hist_items, review_text, api_type):
    if not good_review_judge(review_text): return False, None, None
    good_review_prompt = random.choice(en_prompt_template['good_review_judge']).format(review=review_text)
    is_good_review_str = call_base_llm(api_type, good_review_prompt)
    is_good_review = str2bool_good_review(is_good_review_str)
    if is_good_review != True: return False, None, None

    prompt = random.choice(en_prompt_template['cot']).format(item_title=item_title, review=review_text, hist_items=hist_items)
    cot, answer = call_reasoning_llm(api_type, prompt)
    return True, cot, answer