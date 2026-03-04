from cot_prompt_template import en_prompt_template
from api_module2 import call_base_llm, call_reasoning_llm
import random
import pandas as pd
import ast
from openai import BadRequestError

min_text_num = 0  # 评论文本最小长度
max_text_num = float('inf') # 评论文本最大长度

def good_review_judge(review_text):
    # 高质量评论需满足条件（初步筛选）
    # 1. 非空
    # 2. 评论数据范围 eg. len(review_text) >= min_text_num and len(review_text) <= max_text_num  (太小的信息量不够，太大的冗余内容多，LLM上下文长导致处理困难)
    if pd.isna(review_text):
        return False
    if not (len(review_text) >= min_text_num and len(review_text) <= max_text_num):
        return False
    return True

def str2bool_good_review(is_good_review_str):
    if isinstance(is_good_review_str, bool):
        return is_good_review_str
    if isinstance(is_good_review_str, str):
        try:
            is_good_review = ast.literal_eval(is_good_review_str.strip().capitalize())
            if isinstance(is_good_review, bool):
                return is_good_review
        except (SyntaxError, ValueError):
            pass
    return None

def _is_context_too_long_error(exc: Exception) -> bool:
    msg = str(exc)
    return ('context length' in msg.lower()) or ('input_tokens' in msg.lower())

def _truncate_text(text: str, keep_ratio: float) -> str:
    if not isinstance(text, str):
        return text
    keep_ratio = max(0.1, min(1.0, keep_ratio))
    keep_len = max(1, int(len(text) * keep_ratio))
    return text[:keep_len]

def judge_review_with_base_llm(review_text, api_type):
    """
    阶段1：仅做评论质量判断。
    返回 (is_eligible, is_good_review)。
    """
    if not good_review_judge(review_text):
        return False, False

    # 当本地 vLLM 的 max-model-len 较小时，自动缩短 review 以避免 400(input_tokens)。
    review_for_prompt = review_text
    for keep_ratio in [1.0, 0.8, 0.6, 0.4, 0.25]:
        try:
            review_for_prompt = _truncate_text(review_text, keep_ratio)
            good_review_prompt = random.choice(en_prompt_template['good_review_judge']).format(review=review_for_prompt)
            is_good_review_str = call_base_llm(api_type, good_review_prompt)
            is_good_review = str2bool_good_review(is_good_review_str)
            return True, (is_good_review is True)
        except BadRequestError as exc:
            if _is_context_too_long_error(exc):
                continue
            raise
    return True, False

def extract_cot_from_reasoning(item_title, hist_items, review_text, api_type):
    """
    阶段2：仅做推理模型生成。
    """
    # 同样给 reasoning 阶段做一次自动降载，避免长历史/长评论导致上下文超限。
    hist_items_for_prompt = hist_items
    review_for_prompt = review_text
    for keep_ratio in [1.0, 0.8, 0.6, 0.4]:
        try:
            review_for_prompt = _truncate_text(review_text, keep_ratio)
            if isinstance(hist_items, list):
                keep_n = max(1, int(len(hist_items) * keep_ratio))
                hist_items_for_prompt = hist_items[-keep_n:]
            prompt = random.choice(en_prompt_template['cot']).format(
                item_title=item_title,
                review=review_for_prompt,
                hist_items=hist_items_for_prompt
            )
            cot, answer = call_reasoning_llm(api_type, prompt)
            return cot, answer
        except BadRequestError as exc:
            if _is_context_too_long_error(exc):
                continue
            raise
    return "", ""

def extract_cot(item_title, hist_items, review_text, api_type):
    """
    兼容旧流程：单样本内先base再reasoning。
    """
    is_eligible, is_good_review = judge_review_with_base_llm(review_text, api_type)
    if not (is_eligible and is_good_review):
        return False, None, None

    cot, answer = extract_cot_from_reasoning(item_title, hist_items, review_text, api_type)
    return True, cot, answer
