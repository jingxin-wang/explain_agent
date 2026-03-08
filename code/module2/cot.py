from cot_prompt_template import en_prompt_template
from api_module2 import call_base_llm, call_reasoning_llm
import random
import pandas as pd
import ast
from openai import BadRequestError
import re

min_text_num = 0  # 评论文本最小长度
max_text_num = float('inf') # 评论文本最大长度
GOOD_REVIEW_KEEP_RATIOS = (1.0, 0.8, 0.6, 0.4, 0.25, 0.1, 0.05)
REASONING_KEEP_RATIOS = (1.0, 0.8, 0.6, 0.4, 0.25, 0.1, 0.05)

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
        text = is_good_review_str.strip()
        lower = text.lower()
        if lower in {"true", "yes", "1"}:
            return True
        if lower in {"false", "no", "0"}:
            return False
        if lower.startswith("true"):
            return True
        if lower.startswith("false"):
            return False
        try:
            is_good_review = ast.literal_eval(text.capitalize())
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


def _normalize_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text).strip()


def _split_sentences(text: str):
    text = _normalize_text(text)
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+", text)
    out = [p.strip(" \"'") for p in parts if p.strip(" \"'")]
    return out


def _clip_sentence(text: str, max_chars: int = 160) -> str:
    text = _normalize_text(text)
    if len(text) <= max_chars:
        return text
    clipped = text[:max_chars].rstrip()
    last_space = clipped.rfind(" ")
    if last_space >= max_chars * 0.6:
        clipped = clipped[:last_space]
    return clipped.rstrip(" ,;:-")


def format_user_preference_summary(text: str) -> str:
    text = str(text or "").strip()
    if not text:
        return ""

    # Preserve already-structured outputs while normalizing values.
    structured = {}
    for line in str(text).splitlines():
        clean = line.strip()
        if ":" not in clean:
            continue
        key, value = clean.split(":", 1)
        key_norm = key.strip().lower().replace(" ", "_")
        if key_norm in {"preference_focus", "decision_basis", "fit_signal"}:
            structured[key_norm] = _clip_sentence(value)
    if structured:
        pref = structured.get("preference_focus", "")
        basis = structured.get("decision_basis", pref)
        fit = structured.get("fit_signal", basis or pref)
        if pref or basis or fit:
            return (
                f"preference_focus: {pref}\n"
                f"decision_basis: {basis}\n"
                f"fit_signal: {fit}"
            ).strip()

    sentences = _split_sentences(text)
    if not sentences:
        sentence = _clip_sentence(text)
        return (
            f"preference_focus: {sentence}\n"
            f"decision_basis: {sentence}\n"
            f"fit_signal: {sentence}"
        )

    pref = _clip_sentence(sentences[0])
    basis = _clip_sentence(sentences[1] if len(sentences) > 1 else sentences[0])
    if len(sentences) > 2:
        fit = _clip_sentence(" ".join(sentences[2:]))
    else:
        fit = _clip_sentence(sentences[-1])
    return (
        f"preference_focus: {pref}\n"
        f"decision_basis: {basis}\n"
        f"fit_signal: {fit}"
    )


def _postprocess_cot_and_answer(cot: str, answer: str):
    cot = _normalize_text(cot)
    answer_source = answer if _normalize_text(answer) else cot
    answer = format_user_preference_summary(answer_source)
    return cot, answer


def build_good_review_prompt(review_text, keep_ratio=1.0):
    review_for_prompt = _truncate_text(review_text, keep_ratio)
    template = random.choice(en_prompt_template['good_review_judge'])
    return template.format(review=review_for_prompt)


def build_cot_prompt(item_title, hist_items, review_text, keep_ratio=1.0):
    review_for_prompt = _truncate_text(review_text, keep_ratio)
    hist_items_for_prompt = hist_items
    if isinstance(hist_items, list):
        keep_n = max(1, int(len(hist_items) * keep_ratio))
        hist_items_for_prompt = hist_items[-keep_n:]
    template = random.choice(en_prompt_template['cot'])
    return template.format(
        item_title=item_title,
        review=review_for_prompt,
        hist_items=hist_items_for_prompt,
    )


def parse_reasoning_output(response: str):
    if not isinstance(response, str):
        return "", ""
    pattern = r'<think>(.*?)</think>(.*)'
    match = re.search(pattern, response, re.DOTALL)
    if match:
        thought = match.group(1).strip()
        answer = match.group(2).strip()
        return _postprocess_cot_and_answer(thought, answer)
    if "</think>" in response:
        left, right = response.split("</think>", 1)
        thought = left.replace("<think>", "").strip()
        answer = right.strip()
        return _postprocess_cot_and_answer(thought, answer)
    return _postprocess_cot_and_answer("", response)


def postprocess_reasoning_pair(cot: str, answer: str):
    return _postprocess_cot_and_answer(cot, answer)

def judge_review_with_base_llm(review_text, api_type):
    """
    阶段1：仅做评论质量判断。
    返回 (is_eligible, is_good_review)。
    """
    if not good_review_judge(review_text):
        return False, False

    # 当本地 vLLM 的 max-model-len 较小时，自动缩短 review 以避免 400(input_tokens)。
    for keep_ratio in GOOD_REVIEW_KEEP_RATIOS:
        try:
            good_review_prompt = build_good_review_prompt(review_text, keep_ratio)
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
    for keep_ratio in REASONING_KEEP_RATIOS:
        try:
            prompt = build_cot_prompt(item_title, hist_items, review_text, keep_ratio)
            cot, answer = call_reasoning_llm(api_type, prompt)
            return _postprocess_cot_and_answer(cot, answer)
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
