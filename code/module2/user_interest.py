from user_interest_prompt_template import en_prompt_template
from api_module2 import call_base_llm
import random
import pandas as pd
import ast
from openai import BadRequestError
import re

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


def _clip_sentence(text: str, max_chars: int = 0) -> str:
    text = _normalize_text(text)
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    clipped = text[:max_chars].rstrip()
    last_space = clipped.rfind(" ")
    if last_space >= max_chars * 0.6:
        clipped = clipped[:last_space]
    return clipped.rstrip(" ,;:-")


def _prepare_summary_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").replace("\r", "\n")
    text = re.sub(r"</?think>", " ", text, flags=re.I)
    return text.strip()


def _canonical_summary_key(raw_key: str) -> str:
    key = re.sub(r"[^a-z]+", "", str(raw_key or "").lower())
    mapping = {
        "preferencefocus": "preference_focus",
        "preference": "preference_focus",
        "decisionbasis": "decision_basis",
        "decision": "decision_basis",
        "basis": "decision_basis",
        "fitsignal": "fit_signal",
        "fit": "fit_signal",
        "signal": "fit_signal",
    }
    return mapping.get(key, "")


def _clean_summary_value(text: str, max_chars: int = 0) -> str:
    text = _normalize_text(text)
    if not text:
        return ""
    text = re.split(
        r"(?i)\b(?:review\s*[_ -]*interest|history\s*[_ -]*interest|user\s*[_ -]*interest|preference\s*[_ -]*focus|decision\s*[_ -]*basis|fit\s*[_ -]*signal)\s*:",
        text,
        maxsplit=1,
    )[0].strip()
    changed = True
    while changed and text:
        changed = False
        text_new = re.sub(r"^[\-\*\u2022#\s]+", "", text).strip()
        text_new = re.sub(r"^\*+\s*", "", text_new).strip()
        text_new = re.sub(
            r"^\**(Review Interest|History Interest|User Interest|Preference Focus|Decision Basis|Fit Signal)\**\s*:\s*",
            "",
            text_new,
            flags=re.I,
        ).strip()
        if text_new != text:
            changed = True
            text = text_new
    text = text.strip(" \"'")
    text = _strip_reasoning_preface(text)
    text = _trim_incomplete_tail(text)
    return _clip_sentence(text, max_chars)


def _is_usable_summary_value(text: str, min_chars: int = 10, min_words: int = 3) -> bool:
    text = _normalize_text(text)
    if not text or len(text) < min_chars:
        return False
    lower = text.lower()
    if _looks_like_reasoning_preface(text):
        return False
    if any(token in lower for token in ["let me", "okay, so", "i need to figure out"]):
        return False
    if not re.search(r"[a-z]", lower):
        return False
    if len(text.split()) < min_words:
        return False
    bad_suffixes = (
        " the", " a", " an", " and", " or", " but", " because", " for", " with",
        " to", " of", " in", " on", " at", " by", " from", " that", " which",
        " suitable", " various", " creative", " organizational", "educational",
        "reliable", "portable", "durable",
    )
    if any(lower.endswith(suffix) for suffix in bad_suffixes):
        return False
    return True


def _fallback_summary_value(candidates, default: str = "") -> str:
    for candidate in candidates:
        cleaned = _clean_summary_value(candidate)
        if _is_usable_summary_value(cleaned):
            return cleaned
    return _clean_summary_value(default)


def _normalized_field_signature(text: str) -> str:
    text = _normalize_text(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"\b(the|a|an|this|that|these|those|user|they|their|item|product|reason|purchased|bought|selected|chose)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _fields_too_similar(*values: str) -> bool:
    sigs = [_normalized_field_signature(v) for v in values if _normalize_text(v)]
    if len(sigs) < 2:
        return False
    unique = set(sigs)
    if len(unique) == 1:
        return True
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            a, b = sigs[i], sigs[j]
            if not a or not b:
                continue
            short, long = (a, b) if len(a) <= len(b) else (b, a)
            if short and short in long and len(short) >= int(0.7 * len(long)):
                return True
    return False


def _repair_summary_fields(pref: str, basis: str, fit: str, source_text: str):
    sentences = [s for s in _split_sentences(source_text) if not _looks_like_reasoning_preface(s)]
    candidates = [_clean_summary_value(s) for s in sentences]
    candidates = [c for c in candidates if _is_usable_summary_value(c)]

    def maybe_replace(current: str, used):
        if _is_usable_summary_value(current) and current not in used:
            return current
        for cand in candidates:
            if cand not in used:
                return cand
        return current

    used = set()
    pref = maybe_replace(pref, used)
    if pref:
        used.add(pref)
    basis = maybe_replace(basis, used)
    if basis:
        used.add(basis)
    fit = maybe_replace(fit, used)
    return pref, basis, fit


def _tokenize_keywords(text: str):
    text = _normalize_text(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return {tok for tok in text.split() if len(tok) >= 4}


def _jaccard_similarity(a: str, b: str) -> float:
    sa = _tokenize_keywords(a)
    sb = _tokenize_keywords(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, len(sa | sb))


def _looks_incomplete(text: str) -> bool:
    text = _normalize_text(text)
    if not text:
        return True
    low = text.lower()
    if low.endswith((
        " and", " or", " with", " for", " to", " of", " in", " on", " about",
        " because", " however", " but", " which", " that", " suitable",
        " various", " creative", " organizational", " educational", " reliable",
        " portable", " durable", " indicating that it", " they also talk about",
        " because it serves as", " aligns with", " aligns with their",
    )):
        return True
    if len(text.split()) < 6:
        return True
    if not text.endswith((".", "!", "?")) and len(text) > 80:
        return True
    return False


def _select_distinct_candidate(current: str, other_values, source_text: str) -> str:
    candidates = [s for s in _split_sentences(source_text) if not _looks_like_reasoning_preface(s)]
    cleaned = [_clean_summary_value(s) for s in candidates]
    cleaned = [c for c in cleaned if _is_usable_summary_value(c)]
    if _is_usable_summary_value(current) and all(_jaccard_similarity(current, other) < 0.72 for other in other_values if other):
        return current
    for cand in cleaned:
        if all(_jaccard_similarity(cand, other) < 0.72 for other in other_values if other):
            return cand
    return ""


def _finalize_summary_fields(pref: str, basis: str, fit: str, source_text: str):
    pref = _clean_summary_value(pref)
    basis = _clean_summary_value(basis)
    fit = _clean_summary_value(fit)

    if not _is_usable_summary_value(pref) or _looks_incomplete(pref):
        pref = ""
    if not _is_usable_summary_value(basis) or _looks_incomplete(basis):
        basis = ""
    if not _is_usable_summary_value(fit) or _looks_incomplete(fit):
        fit = ""

    if basis:
        pref = _select_distinct_candidate(pref, [basis, fit], source_text) or pref
        fit = _select_distinct_candidate(fit, [basis, pref], source_text) or fit
    else:
        basis = _select_distinct_candidate(basis, [pref, fit], source_text)

    if pref and basis and _jaccard_similarity(pref, basis) >= 0.72:
        pref = _select_distinct_candidate("", [basis, fit], source_text)
    if fit and basis and _jaccard_similarity(fit, basis) >= 0.72:
        fit = _select_distinct_candidate("", [basis, pref], source_text)
    if pref and fit and _jaccard_similarity(pref, fit) >= 0.8:
        fit = _select_distinct_candidate("", [basis, pref], source_text)

    valid = [bool(pref), bool(basis), bool(fit)]
    if not basis:
        return "", "", ""
    if sum(valid) < 2:
        return "", "", ""

    if not pref:
        pref = basis
    if not fit:
        fit = basis
    return pref, basis, fit


def _satisfies_role(value: str, role: str) -> bool:
    value = _normalize_text(value)
    low = value.lower()
    if not _is_usable_summary_value(value) or _looks_incomplete(value):
        return False
    preference_markers = [
        "prefer", "value", "like", "need", "seek", "want", "looking for",
        "interested in", "enjoy", "focus on", "prioritize",
    ]
    decision_markers = [
        "because", "due to", "reason", "chosen for", "purchased for", "selected for",
        "bought for", "to create", "to use", "cost-effective", "durable", "reliable",
        "affordable", "works well", "performance",
    ]
    fit_markers = [
        "matches", "aligns", "fits", "suits", "supports", "consistent with",
        "purchase history", "history", "routine", "use case", "workflow",
    ]
    if role == "preference_focus":
        return any(marker in low for marker in preference_markers)
    if role == "decision_basis":
        return any(marker in low for marker in decision_markers)
    if role == "fit_signal":
        return any(marker in low for marker in fit_markers)
    return True


def _is_valid_structured_summary(text: str) -> bool:
    text = _prepare_summary_text(text)
    if not text:
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 3:
        return False
    values = []
    for line, prefix in zip(
        lines,
        ("preference_focus:", "decision_basis:", "fit_signal:"),
    ):
        if not line.lower().startswith(prefix):
            return False
        values.append(line[len(prefix):].strip())
    pref, basis, fit = values
    if not all(_is_usable_summary_value(value) for value in values):
        return False
    if any(_looks_incomplete(value) for value in values):
        return False
    return True


def _looks_like_reasoning_preface(text: str) -> bool:
    lower = _normalize_text(text).lower()
    patterns = [
        r"^okay[, ]",
        r"^okay so",
        r"^so i need to",
        r"^i need to figure out",
        r"^let me",
        r"^first[, ]",
        r"^let's",
        r"^the user is asking me",
        r"^i'll",
        r"^i will",
        r"^looking at",
        r"^based on the review",
        r"^based on the provided review",
        r"^based on the provided reviews",
        r"^based on these reviews",
        r"^based on the review samples",
        r"^based on the provided review samples",
        r"^from the provided review samples",
        r"^from the given review samples",
        r"^from the review samples provided",
        r"^from the provided reviews",
        r"^from the reviews",
        r"^we can infer",
        r"^the user'?s .* can be summarized as follows",
        r"^the user'?s .* can be inferred as follows",
        r"^the stable interest signals .* as follows",
        r"^the following user preferences",
        r"^the following interests",
        r"^here are the inferred user preferences",
        r"^to figure out why",
    ]
    return any(re.search(p, lower) for p in patterns)


def _strip_reasoning_preface(text: str) -> str:
    sentences = _split_sentences(text)
    if not sentences:
        return text
    kept = [s for s in sentences if not _looks_like_reasoning_preface(s)]
    if kept:
        return " ".join(kept)
    lower = _normalize_text(text).lower()
    for marker in [
        "the user ",
        "they ",
        "this item ",
        "it ",
    ]:
        pos = lower.find(marker)
        if pos > 0:
            return text[pos:].strip()
    return text


def _trim_incomplete_tail(text: str) -> str:
    text = _normalize_text(text)
    if not text:
        return ""
    if text.endswith((".", "!", "?")):
        return text
    low = text.lower()
    bad_suffixes = (
        " the", " a", " an", " and", " or", " but", " because", " for", " with",
        " to", " of", " in", " on", " at", " by", " from", " that", " which",
        " they", " it", " their", " this", " these", " those", " however",
        " appreciated the", " mentioned", " noted", " found", " bought", " chose",
    )
    for suffix in bad_suffixes:
        if low.endswith(suffix):
            cut = len(text) - len(suffix)
            return text[:cut].rstrip(" ,;:-")
    last_punc = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
    if last_punc >= int(len(text) * 0.45):
        return text[: last_punc + 1].strip()
    last_sep = max(text.rfind(","), text.rfind(";"), text.rfind(" - "))
    if last_sep >= int(len(text) * 0.6):
        return text[:last_sep].rstrip(" ,;:-")
    return text


def _extract_structured_summary(text: str):
    text = _prepare_summary_text(text)
    if not text:
        return {}
    alias = r"(?:preference\s*[_ -]*focus|preference|decision\s*[_ -]*basis|decision|basis|fit\s*[_ -]*signal|fit|signal)"
    pattern = re.compile(
        rf"(?is)(?:^|[\n;])\s*(?:[-*]\s*)?(?:\*+)?(?P<key>{alias})(?:\*+)?\s*:\s*(?P<value>.*?)(?=(?:^|[\n;])\s*(?:[-*]\s*)?(?:\*+)?{alias}(?:\*+)?\s*:|\Z)"
    )
    found = {}
    for match in pattern.finditer(text):
        key = _canonical_summary_key(match.group("key"))
        value = _clean_summary_value(match.group("value"))
        if key and value:
            # keep the first coherent value to avoid repeated self-echoed keys overriding a cleaner one
            found.setdefault(key, value)
    return found


def format_user_preference_summary(text: str) -> str:
    text = _prepare_summary_text(text)
    if not text:
        return ""

    structured = _extract_structured_summary(text)
    if structured:
        pref = _fallback_summary_value(
            [structured.get("preference_focus", "")],
            default=structured.get("decision_basis", "") or structured.get("fit_signal", "") or text,
        )
        basis = _fallback_summary_value(
            [structured.get("decision_basis", ""), structured.get("preference_focus", "")],
            default=text,
        )
        fit = _fallback_summary_value(
            [structured.get("fit_signal", ""), structured.get("decision_basis", ""), structured.get("preference_focus", "")],
            default=text,
        )
        if _fields_too_similar(pref, basis, fit):
            pref, basis, fit = _repair_summary_fields(pref, basis, fit, text)
        pref, basis, fit = _finalize_summary_fields(pref, basis, fit, text)
        if pref or basis or fit:
            summary = (
                f"preference_focus: {pref}\n"
                f"decision_basis: {basis}\n"
                f"fit_signal: {fit}"
            ).strip()
            return summary if _is_valid_structured_summary(summary) else ""

    sentences = _split_sentences(text)
    sentences = [s for s in sentences if not _looks_like_reasoning_preface(s)]
    if not sentences:
        sentence = _clean_summary_value(text)
        summary = (
            f"preference_focus: {sentence}\n"
            f"decision_basis: {sentence}\n"
            f"fit_signal: {sentence}"
        )
        return summary if _is_valid_structured_summary(summary) else ""

    pref = _fallback_summary_value(sentences[:1], default=text)
    basis = _fallback_summary_value(sentences[1:2] + sentences[:1], default=text)
    fit_sources = [" ".join(sentences[2:])] if len(sentences) > 2 else []
    fit_sources += sentences[-1:]
    fit_sources += sentences[1:2]
    fit_sources += sentences[:1]
    fit = _fallback_summary_value(fit_sources, default=text)
    if _fields_too_similar(pref, basis, fit):
        pref, basis, fit = _repair_summary_fields(pref, basis, fit, text)
    pref, basis, fit = _finalize_summary_fields(pref, basis, fit, text)
    summary = (
        f"preference_focus: {pref}\n"
        f"decision_basis: {basis}\n"
        f"fit_signal: {fit}"
    )
    return summary if _is_valid_structured_summary(summary) else ""


def build_good_review_prompt(review_text, keep_ratio=1.0):
    review_for_prompt = _truncate_text(review_text, keep_ratio)
    template = random.choice(en_prompt_template['good_review_judge'])
    return template.format(review=review_for_prompt)


def build_review_interest_prompt(review_examples, keep_ratio=1.0):
    reviews_for_prompt = review_examples
    if isinstance(review_examples, list):
        keep_n = max(1, int(len(review_examples) * keep_ratio))
        reviews_for_prompt = review_examples[:keep_n]
        reviews_for_prompt = "\n".join(
            f"{idx + 1}. item: {item_title}; review: {review_text}"
            for idx, (item_title, review_text) in enumerate(reviews_for_prompt)
        )
    template = random.choice(en_prompt_template['review_interest'])
    return template.format(reviews=reviews_for_prompt)


def build_review_interest_from_signals_prompt(review_signals_text: str):
    template = random.choice(en_prompt_template['review_interest_from_signals'])
    return template.format(reviews=_normalize_text(review_signals_text))


def build_single_review_interest_prompt(item_title, review_text):
    template = random.choice(en_prompt_template['single_review_interest_no_image'])
    return template.format(item_title=item_title, review=_normalize_text(review_text))


def build_single_review_interest_with_image_prompt(item_title, review_text):
    template = random.choice(en_prompt_template['single_review_interest_with_image'])
    return template.format(item_title=item_title, review=_normalize_text(review_text))


def build_image_relevance_prompt(item_title, review_text):
    template = random.choice(en_prompt_template['image_relevance'])
    return template.format(item_title=item_title, review=_normalize_text(review_text))


def _clean_interest_line(text: str) -> str:
    candidate = _strip_reasoning_preface(text)
    candidate = _trim_incomplete_tail(candidate)
    candidate = _clip_sentence(candidate, max_chars=0)
    if not _is_usable_summary_value(candidate, min_chars=8, min_words=2):
        return ""
    if candidate[-1] not in ".!?":
        candidate = candidate.rstrip(" ,;:-") + "."
    return candidate


def _clean_interest_summary(text: str, prefix: str) -> str:
    text = _prepare_summary_text(text)
    if not text:
        return ""
    raw_candidates = [line.strip() for line in text.splitlines() if line.strip()]
    if not raw_candidates:
        raw_candidates = [text]

    candidates = []
    for raw in raw_candidates:
        cleaned = re.sub(rf"(?i)^{prefix}\s*:\s*", "", raw).strip()
        cleaned = re.sub(r"(?i)^(review_interest|user_interest|preference_focus|decision_basis|fit_signal|interest[_ -]*\d+)\s*:\s*", "", cleaned).strip()
        if cleaned:
            candidates.append(cleaned)
        for sentence in _split_sentences(cleaned):
            if sentence and sentence != cleaned:
                candidates.append(sentence)

    fallback = ""
    for candidate in candidates:
        cleaned = _clean_interest_line(candidate)
        if cleaned and not fallback:
            fallback = cleaned
        if cleaned:
            return cleaned

    return fallback


def _clean_multi_interest_summary(text: str, prefix: str) -> str:
    text = _prepare_summary_text(text)
    if not text:
        return ""

    raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not raw_lines:
        raw_lines = [text]

    values = []
    explicit_pattern = re.compile(r"(?i)^\s*(?:[-*]\s*)?(?:interest[_ -]*(\d+)|" + re.escape(prefix) + r")\s*:\s*(.+?)\s*$")
    for raw in raw_lines:
        m = explicit_pattern.match(raw)
        if m:
            cleaned = _clean_interest_line(m.group(2))
            if cleaned:
                values.append(cleaned)

    if not values:
        single = _clean_interest_summary(text, prefix)
        if not single:
            return ""
        sentence_parts = [single]
        for sentence in _split_sentences(single):
            cleaned = _clean_interest_line(sentence)
            if cleaned and cleaned not in sentence_parts:
                sentence_parts.append(cleaned)
        values = sentence_parts

    deduped = []
    seen = set()
    for value in values:
        key = _normalize_text(value).lower()
        if (not key) or (key in seen):
            continue
        seen.add(key)
        deduped.append(value)

    if not deduped:
        return ""

    return "\n".join(f"interest_{idx}: {value}" for idx, value in enumerate(deduped, start=1))


def postprocess_interest_pair(cot: str, answer: str, interest_type: str):
    assert interest_type in {"review_interest", "user_interest"}
    source = answer if _normalize_text(answer) else cot
    if interest_type == "review_interest":
        cleaned = _clean_multi_interest_summary(source, interest_type)
    else:
        cleaned = _clean_interest_summary(source, interest_type)
    if not cleaned:
        return "", ""
    return _normalize_text(cot), cleaned


def clean_interest_snippet(text: str) -> str:
    cleaned = _clean_summary_value(text, max_chars=0)
    cleaned = _strip_reasoning_preface(cleaned)
    cleaned = _trim_incomplete_tail(cleaned)
    cleaned = _clip_sentence(cleaned, max_chars=0)
    if not _is_usable_summary_value(cleaned, min_chars=8, min_words=2):
        return ""
    if cleaned[-1] not in ".!?":
        cleaned = cleaned.rstrip(" ,;:-") + "."
    return cleaned

def judge_review_with_base_llm(review_text, api_type):
    """
    阶段1：仅做评论质量判断。
    返回 (is_eligible, is_good_review)。
    """
    if not good_review_judge(review_text):
        return False, False

    try:
        good_review_prompt = build_good_review_prompt(review_text, 1.0)
        is_good_review_str = call_base_llm(api_type, good_review_prompt)
        is_good_review = str2bool_good_review(is_good_review_str)
        return True, (is_good_review is True)
    except BadRequestError as exc:
        if _is_context_too_long_error(exc):
            return True, False
        raise
