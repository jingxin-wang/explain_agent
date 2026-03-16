import argparse
import glob
import hashlib
import json
import math
import os
import re
from collections import Counter
from typing import Dict, List

import pandas as pd
from tqdm import tqdm

from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from artifact_locator import resolve_module2_output_prefix, resolve_module3_output_prefix
from explain_prompt_template import en_prompt_template
from explain_prompt_renderer import _controlled_sections, render_interest_selector_prompt
from interest_selector import (
    build_interest_idf,
    close_hf_embedding_runtime,
    extract_interest_entries as extract_interest_entries_shared,
    format_interest_entries as format_interest_entries_shared,
    select_interest_entries,
    select_interest_entries_embedding,
)
from summary_utils import format_item_feature_summary, format_user_preference_summary


DEFAULT_DATASET = "Video_Games"
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_RANGE_RE = re.compile(r".*_(\d+)_(\d+)\.[^.]+$")
_POINTS_RANGE_RE = re.compile(r".*_(\d+)_(\d+)_points\.[^.]+$")
_TARGET_KIND_ALIASES = {
    "history": "history_only",
    "history_only": "history_only",
    "history-only": "history_only",
    "user": "user_interest",
    "user_interest": "user_interest",
    "item": "item_feature",
    "item_feature": "item_feature",
    "joint": "joint",
    "user_interest_and_item_feature": "joint",
}
_STOPWORDS = {
    "the", "a", "an", "and", "or", "for", "to", "of", "in", "on", "with", "by",
    "from", "at", "into", "per", "pack", "set", "black", "blue", "red", "white",
    "medium", "small", "large", "standard", "products", "item",
}
_DOMAIN_KEYWORDS = {
    "writing": {"pen", "pens", "pencil", "pencils", "marker", "markers", "ink", "nib", "fountain", "writing", "fineliner"},
    "phone": {"phone", "telephone", "corded", "caller", "speakerphone", "line"},
    "office": {"stapler", "tape", "dispenser", "binder", "folder", "label", "file", "organizer", "shredder", "desk", "paper", "printer", "office", "supply", "supplies", "storage"},
    "book": {"book", "books", "story", "board", "chart", "reading", "children", "scholastic"},
    "art": {"sketch", "paint", "chalk", "color", "colored", "art", "drawing", "canvas"},
    "education": {"student", "classroom", "math", "school", "educational", "teaching"},
}
_HISTORY_TEMPLATES = [
    "This recommendation is supported mainly by the user's history of engaging with {primary}, and it also aligns with related history cues around {secondary}.",
    "The user's past interactions suggest interest in {primary}, and that broader history pattern around {secondary} makes this item a reasonable fit.",
    "Because the user's history repeatedly points to {primary}, with additional support from {secondary}, this recommendation has a grounded basis.",
]
_USER_TEMPLATES = [
    "This recommendation fits the user's interest in {primary} and is also consistent with their history of choosing {secondary}.",
    "The item matches the user's preference for {primary} and aligns with their broader interaction pattern around {secondary}.",
    "Because the user values {primary} and has repeatedly engaged with {secondary}, this recommendation is a reasonable fit.",
]
_ITEM_TEMPLATES = [
    "This item is a strong match because it offers {primary} and is further characterized by {secondary}.",
    "The recommendation is supported by the item's {primary}, with additional evidence from its {secondary}.",
    "This product stands out for {primary}, and its {secondary} reinforces that appeal.",
]
_JOINT_TEMPLATES = [
    "This item matches the user's interest in {user_primary}, and its {item_primary} makes that fit especially clear given the user's history with {user_secondary}.",
    "Because the user tends to value {user_primary}, the item's {item_primary} and {item_secondary} make the recommendation a natural match.",
    "The recommendation is convincing because the user has shown interest in {user_primary}, while the item itself offers {item_primary} and reflects {user_secondary}.",
]


def _dataset_slug(dataset: str) -> str:
    return str(dataset or "").strip().lower()


def _resolve_target_kinds(values: List[str]) -> List[str]:
    raw_values = values or ["history_only", "user_interest", "item_feature", "joint"]
    resolved = []
    seen = set()
    for value in raw_values:
        key = _TARGET_KIND_ALIASES.get(str(value or "").strip().lower())
        if not key or key in seen:
            continue
        seen.add(key)
        resolved.append(key)
    return resolved or ["history_only", "user_interest", "item_feature", "joint"]


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    for root in ("data/", "outputs/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            return f"{root}{dataset}/{tail}"
    return p


def _resolve_external_output_path(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.exists(p):
        return p
    norm = p.replace("\\", "/")
    if f"/output/{dataset}/" in norm or norm.startswith(f"output/{dataset}/"):
        return p
    if "/output/" in norm:
        return p.replace("/output/", f"/output/{dataset}/", 1)
    if norm.startswith("output/"):
        return f"output/{dataset}/" + norm[len("output/"):]
    return p


def _resolve_recommendation_file(path: str, dataset: str) -> str:
    p = _with_dataset_subdir(path, dataset)
    if p and os.path.exists(p):
        return p

    candidates = [
        os.path.join("data", dataset, f"{dataset}_top10.txt"),
        os.path.join("data", dataset, f"{dataset.lower()}_top10.txt"),
        os.path.join("data", dataset, "top10.txt"),
        p,
    ]
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        norm = candidate.replace("\\", "/")
        if norm in seen:
            continue
        seen.add(norm)
        if os.path.exists(candidate):
            return candidate
    return p


def _apply_dataset_paths(args):
    for key in ["review_file", "meta_item_file", "history_file", "output_dir"]:
        setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
    if hasattr(args, "recommendation_file"):
        args.recommendation_file = _resolve_recommendation_file(args.recommendation_file, args.dataset)
    args.user_interest_file = _resolve_external_output_path(args.user_interest_file, args.dataset)
    args.user_interest_files = [
        _resolve_external_output_path(path, args.dataset)
        for path in (args.user_interest_files or [])
    ]
    for key in [
        "user_interest_prefix",
        "review_interest_prefix",
        "history_interest_prefix",
        "review_feature_prefix",
        "image_feature_prefix",
        "text_attribute_feature_prefix",
        "num_attribute_feature_prefix",
    ]:
        value = _resolve_external_output_path(getattr(args, key), args.dataset)
        if key in ["user_interest_prefix", "review_interest_prefix", "history_interest_prefix"]:
            value = resolve_module2_output_prefix(value, args.dataset, args.user_top_pct)
        else:
            value = resolve_module3_output_prefix(
                value, args.dataset, args.user_top_pct, args.recommended_item_topk
            )
        setattr(args, key, value)
    args.item_feature_files = [
        _resolve_external_output_path(path, args.dataset)
        for path in (args.item_feature_files or [])
    ]
    args.user_interest_explain_patterns = [
        _with_dataset_subdir(pattern, args.dataset)
        for pattern in (args.user_interest_explain_patterns or [])
    ]
    args.item_feature_explain_patterns = [
        _with_dataset_subdir(pattern, args.dataset)
        for pattern in (args.item_feature_explain_patterns or [])
    ]
    args.joint_explain_patterns = [
        _with_dataset_subdir(pattern, args.dataset)
        for pattern in (args.joint_explain_patterns or [])
    ]
    base_output_dir = str(getattr(args, "output_dir", "") or "").strip()
    exp_tag = f"{args.user_top_pct}+top{args.recommended_item_topk}"
    if base_output_dir:
        normalized = os.path.normpath(base_output_dir)
        path_parts = normalized.replace("\\", "/").split("/")
        if exp_tag not in path_parts:
            args.output_dir = os.path.join(base_output_dir, exp_tag)


def _clip_text(text: str, max_chars: int) -> str:
    text = str(text or "").strip()
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    if max_chars <= 4:
        return text[:max_chars].rstrip()
    return text[:max_chars - 4].rstrip() + " ..."


def _merge_balanced_feature_parts(parts: List[str], max_chars: int) -> str:
    valid_parts = [str(part or "").strip() for part in parts if str(part or "").strip()]
    if not valid_parts:
        return ""
    merged = "\n".join(valid_parts)
    if max_chars <= 0 or len(merged) <= max_chars:
        return merged
    sep_total = max(0, len(valid_parts) - 1)
    available = max(1, max_chars - sep_total)
    base = max(1, available // len(valid_parts))
    rem = available % len(valid_parts)
    clipped_parts = []
    for idx, part in enumerate(valid_parts):
        budget = base + (1 if idx < rem else 0)
        clipped_parts.append(_clip_text(part, budget))
    return "\n".join(clipped_parts)


def _clean_user_profile_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").strip()
    if (not text) or (text.lower() == "nan"):
        return ""
    text = re.sub(
        r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*",
        "",
        text,
    ).strip()
    text = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", text).strip()
    text = re.sub(r"(?i)\binterest[_ -]*(\d+)\s*:\s*", r"\1. ", text)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_csv_text(value) -> str:
    text = str(value or "").strip()
    return "" if text.lower() == "nan" else text


def _has_usable_text(value) -> bool:
    text = _normalize_csv_text(value)
    if not text:
        return False
    compact = re.sub(r"\s+", " ", text).strip().lower()
    return compact not in {"n/a", "na", "none", "null"}


def _clean_explain_text(text: str) -> str:
    text = _normalize_csv_text(text)
    if not text:
        return ""
    text = re.sub(r"(?im)^\s*(answer|final\s*answer|explain)\s*:\s*", "", text).strip()
    return re.sub(r"\s+", " ", text).strip()


def _is_usable_explain_text(text: str) -> bool:
    text = _clean_explain_text(text)
    if not text:
        return False
    words = text.split()
    if len(words) < 6:
        return False
    lower = text.lower()
    if lower in {"good", "great", "nice", "works well"}:
        return False
    vague_phrases = [
        "liked by receiver",
        "a present",
        "good price",
        "good quality",
        "four stars",
        "five stars",
        "its good",
        "it's good",
        "always good",
        "works well",
    ]
    if any(phrase in lower for phrase in vague_phrases) and len(words) < 8:
        return False
    grounding_markers = [
        "because", "with", "offers", "features", "includes", "supports",
        "matches", "aligns", "ideal", "useful", "suitable", "provides",
        "fit", "fits", "quality", "price", "design", "experience",
    ]
    if len(words) < 10 and not any(marker in lower for marker in grounding_markers):
        return False
    return True


def _clean_item_feature_text(text: str, max_chars: int = 0) -> str:
    text = format_item_feature_summary(text, max_chars_per_source=0)
    if not text:
        return ""
    return _clip_text(text, max_chars) if max_chars and max_chars > 0 else text


def _tokenize_for_match(text: str):
    raw = re.findall(r"[a-z0-9]+", str(text or "").lower())
    tokens = []
    for tok in raw:
        if len(tok) <= 2 or tok in _STOPWORDS:
            continue
        if tok.endswith("ies") and len(tok) > 4:
            tok = tok[:-3] + "y"
        elif tok.endswith("s") and len(tok) > 4:
            tok = tok[:-1]
        tokens.append(tok)
    return tokens


def _domains_from_text(text: str):
    tokens = set(_tokenize_for_match(text))
    return {
        name for name, keywords in _DOMAIN_KEYWORDS.items()
        if tokens & keywords
    }


def _split_interest_phrases(user_interest: str):
    phrases = []
    for raw_line in str(user_interest or "").splitlines():
        line = _clean_user_profile_text(raw_line)
        if not line:
            continue
        parts = re.split(r"[;,]|\band\b", line)
        for part in parts:
            phrase = re.sub(r"^(prefers|preference for|interest in|interested in|values)\s+", "", part.strip(), flags=re.I)
            phrase = phrase.strip(" .")
            if len(phrase.split()) >= 2 and phrase.lower() != "nan":
                phrases.append(phrase)
    deduped = []
    seen = set()
    for phrase in phrases:
        key = phrase.lower()
        if key not in seen:
            deduped.append(phrase)
            seen.add(key)
    return deduped


def _split_feature_phrases(item_feature: str):
    phrases = []
    for raw_line in str(item_feature or "").splitlines():
        line = _normalize_csv_text(raw_line)
        if not line:
            continue
        if ":" in line:
            _, value = line.split(":", 1)
        else:
            value = line
        for part in re.split(r"[;,.]|\band\b", value):
            phrase = part.strip(" .-")
            if len(phrase.split()) >= 2 and len(phrase) >= 8:
                phrases.append(phrase)
    deduped = []
    seen = set()
    for phrase in phrases:
        key = phrase.lower()
        if key not in seen:
            deduped.append(phrase)
            seen.add(key)
    return deduped


def _score_phrase(title: str, history_text: str, phrase: str):
    title_tokens = set(_tokenize_for_match(title))
    history_tokens = set(_tokenize_for_match(history_text))
    phrase_tokens = set(_tokenize_for_match(phrase))
    title_overlap = len(title_tokens & phrase_tokens)
    history_overlap = len(history_tokens & phrase_tokens)
    domain_bonus = 0
    if _domains_from_text(title) & _domains_from_text(phrase):
        domain_bonus += 3
    if _domains_from_text(history_text) & _domains_from_text(phrase):
        domain_bonus += 1
    return (title_overlap + domain_bonus, history_overlap, len(phrase_tokens))


def _pick_best_phrases(title: str, history_text: str, phrases: List[str], need: int = 2):
    if not phrases:
        return []
    ranked = sorted(phrases, key=lambda phrase: _score_phrase(title, history_text, phrase), reverse=True)
    out = []
    seen = set()
    for phrase in ranked:
        key = phrase.lower()
        if key in seen:
            continue
        out.append(phrase)
        seen.add(key)
        if len(out) == need:
            break
    return out


def _fallback_phrase(title: str, kind: str):
    domains = _domains_from_text(title)
    if "writing" in domains:
        return "writing tools and supplies"
    if "phone" in domains:
        return "corded phone features"
    if "book" in domains:
        return "books and reading materials"
    if "office" in domains:
        return "office organization supplies"
    return "practical everyday products" if kind == "user" else "useful everyday features"


def _template_index(*parts: str, size: int) -> int:
    digest = hashlib.md5("||".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % max(1, size)


def _build_template_output(kind: str, item_title: str, history_str: str, user_interest: str = "", item_feature: str = "") -> str:
    if kind == "history":
        history_entries = [re.sub(r"^\s*\d+\.\s*", "", line).strip() for line in str(history_str or "").splitlines()]
        history_entries = [line for line in history_entries if line]
        phrases = _pick_best_phrases(item_title, history_str, history_entries, need=2)
        primary = phrases[0] if phrases else _fallback_phrase(item_title, "user")
        secondary = phrases[1] if len(phrases) > 1 else primary
        template = _HISTORY_TEMPLATES[_template_index(item_title, primary, secondary, size=len(_HISTORY_TEMPLATES))]
        return template.format(primary=primary, secondary=secondary)

    if kind == "user":
        phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(user_interest), need=2)
        primary = phrases[0] if phrases else _fallback_phrase(item_title, "user")
        secondary = phrases[1] if len(phrases) > 1 else primary
        template = _USER_TEMPLATES[_template_index(item_title, primary, secondary, size=len(_USER_TEMPLATES))]
        return template.format(primary=primary, secondary=secondary)

    if kind == "item":
        phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(item_feature), need=2)
        primary = phrases[0] if phrases else _fallback_phrase(item_title, "item")
        secondary = phrases[1] if len(phrases) > 1 else primary
        template = _ITEM_TEMPLATES[_template_index(item_title, primary, secondary, size=len(_ITEM_TEMPLATES))]
        return template.format(primary=primary, secondary=secondary)

    user_phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(user_interest), need=2)
    item_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(item_feature), need=2)
    user_primary = user_phrases[0] if user_phrases else _fallback_phrase(item_title, "user")
    user_secondary = user_phrases[1] if len(user_phrases) > 1 else user_primary
    item_primary = item_phrases[0] if item_phrases else _fallback_phrase(item_title, "item")
    item_secondary = item_phrases[1] if len(item_phrases) > 1 else item_primary
    template = _JOINT_TEMPLATES[_template_index(item_title, user_primary, item_primary, size=len(_JOINT_TEMPLATES))]
    return template.format(
        user_primary=user_primary,
        user_secondary=user_secondary,
        item_primary=item_primary,
        item_secondary=item_secondary,
    )


def _build_source_aware_output(
    kind: str,
    item_title: str,
    history_str: str,
    user_interest_sources: Dict[str, str] | None = None,
    item_feature_sources: Dict[str, str] | None = None,
) -> str:
    user_interest_sources = user_interest_sources or {}
    item_feature_sources = item_feature_sources or {}

    review_interest = user_interest_sources.get("review_interest", "")
    history_interest = user_interest_sources.get("history_interest", "")
    merged_user_interest = "\n".join(part for part in [review_interest, history_interest] if part)

    review_feature = item_feature_sources.get("review", "")
    image_feature = item_feature_sources.get("image", "")
    text_attribute_feature = item_feature_sources.get("text_attribute", "")
    merged_item_feature = "\n".join(
        part for part in [review_feature, image_feature, text_attribute_feature] if part
    )

    if kind == "history":
        return _build_template_output("history", item_title, history_str)

    if kind == "user":
        review_phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(review_interest), need=1)
        history_phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(history_interest), need=1)
        primary = review_phrases[0] if review_phrases else _fallback_phrase(item_title, "user")
        secondary = history_phrases[0] if history_phrases else (
            review_phrases[0] if review_phrases else _fallback_phrase(item_title, "user")
        )
        template = _USER_TEMPLATES[_template_index(item_title, primary, secondary, size=len(_USER_TEMPLATES))]
        return template.format(primary=primary, secondary=secondary)

    if kind == "item":
        review_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(review_feature), need=1)
        attr_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(text_attribute_feature), need=1)
        image_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(image_feature), need=1)
        primary = review_phrases[0] if review_phrases else _fallback_phrase(item_title, "item")
        secondary = attr_phrases[0] if attr_phrases else (image_phrases[0] if image_phrases else primary)
        template = _ITEM_TEMPLATES[_template_index(item_title, primary, secondary, size=len(_ITEM_TEMPLATES))]
        return template.format(primary=primary, secondary=secondary)

    user_review_phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(review_interest), need=1)
    user_history_phrases = _pick_best_phrases(item_title, history_str, _split_interest_phrases(history_interest), need=1)
    item_review_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(review_feature), need=1)
    item_attr_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(text_attribute_feature), need=1)
    item_image_phrases = _pick_best_phrases(item_title, history_str, _split_feature_phrases(image_feature), need=1)

    user_primary = user_review_phrases[0] if user_review_phrases else _fallback_phrase(item_title, "user")
    user_secondary = user_history_phrases[0] if user_history_phrases else user_primary
    item_primary = item_review_phrases[0] if item_review_phrases else _fallback_phrase(item_title, "item")
    item_secondary = (
        item_attr_phrases[0] if item_attr_phrases
        else (item_image_phrases[0] if item_image_phrases else item_primary)
    )
    template = _JOINT_TEMPLATES[_template_index(item_title, user_primary, item_primary, size=len(_JOINT_TEMPLATES))]
    return template.format(
        user_primary=user_primary,
        user_secondary=user_secondary,
        item_primary=item_primary,
        item_secondary=item_secondary,
    )


def _extract_answer(text: str) -> str:
    if text is None:
        return ""
    s = str(text).strip()
    patterns = [
        r'(?is)\banswer\s*:\s*"(.*?)"\s*\Z',
        r'(?is)\banswer\s*:\s*(.+)\Z',
        r'(?is)\bfinal\s*answer\s*:\s*"(.*?)"\s*\Z',
        r'(?is)\bfinal\s*answer\s*:\s*(.+)\Z',
    ]
    for pat in patterns:
        m = re.search(pat, s)
        if m:
            return m.group(1).strip().strip("\"'")
    return s.strip().strip("\"'")


def _render_sft_prompt(template_key: str, prompt_style: str = "specialized", **kwargs) -> str:
    mode_map = {
        "sft_history_only": "history-only",
        "sft_user_interest": "user-interest",
        "sft_item_feature": "item-feature",
        "sft_joint": "user-interest-and-item-feature",
    }
    mode = mode_map.get(template_key)
    if prompt_style == "controlled":
        templates = en_prompt_template.get("sft_controlled_shared_prefix") or []
    else:
        templates = en_prompt_template.get(template_key) or []
    if not templates:
        raise KeyError(f"Missing prompt templates for {template_key}")
    parts = [
        str(kwargs.get("item_title", "")),
        str(kwargs.get("history", "")),
        str(kwargs.get("user_interest", "")),
        str(kwargs.get("item_feature", "")),
        str(prompt_style or ""),
        str(template_key or ""),
    ]
    index = _template_index(*parts, size=len(templates))
    prefix = _strip_existing_sft_blocks(templates[index].format(**kwargs))
    if not mode:
        return prefix
    return _render_sft_block_prompt(prefix, mode, kwargs)


def _strip_existing_sft_blocks(text: str) -> str:
    cleaned = re.sub(
        r"(?is)\n*(?:\[Output\]\s*)?Return only:\s*answer:\s*<explanation>\s*$",
        "",
        str(text or "").strip(),
    ).rstrip()
    marker = re.search(r"(?im)^\s*(?:\[Recommended Item\]|\[Recommended item\]|Recommended item\s*:)\s*", cleaned)
    if marker:
        cleaned = cleaned[:marker.start()].rstrip()
    return cleaned


def _render_sft_block_prompt(prefix: str, mode: str, values: Dict[str, str]) -> str:
    label_map = {
        "history": "User history",
        "user_interest": "User preference evidence",
        "item_feature": "Item feature evidence",
    }
    parts = [
        prefix,
        "",
        "[Recommended item]",
        str(values.get("item_title", "")).strip(),
    ]
    for key, _ in _controlled_sections(mode):
        parts.extend(["", f"[{label_map[key]}]", str(values.get(key, "")).strip()])
    parts.extend(["", "[Output]", "Return only:", "answer: <explanation>"])
    return "\n".join(parts)


def _build_user_interest_prompt(
    item_title: str,
    history_str: str,
    user_interest: str,
    prompt_style: str = "specialized",
) -> str:
    return _render_sft_prompt(
        "sft_user_interest",
        prompt_style=prompt_style,
        item_title=item_title,
        history=history_str,
        user_interest=user_interest,
    )


def _build_history_only_prompt(
    item_title: str,
    history_str: str,
    prompt_style: str = "specialized",
) -> str:
    return _render_sft_prompt(
        "sft_history_only",
        prompt_style=prompt_style,
        item_title=item_title,
        history=history_str,
    )


def _build_item_feature_prompt(
    item_title: str,
    history_str: str,
    item_feature: str,
    prompt_style: str = "specialized",
) -> str:
    return _render_sft_prompt(
        "sft_item_feature",
        prompt_style=prompt_style,
        item_title=item_title,
        history=history_str,
        item_feature=item_feature,
    )


def _build_joint_prompt(
    item_title: str,
    history_str: str,
    user_interest: str,
    item_feature: str,
    prompt_style: str = "specialized",
) -> str:
    return _render_sft_prompt(
        "sft_joint",
        prompt_style=prompt_style,
        item_title=item_title,
        history=history_str,
        user_interest=user_interest,
        item_feature=item_feature,
    )


def _prompt_to_sft_fields(prompt: str) -> Dict[str, str]:
    text = str(prompt or "").strip()
    if not text:
        return {"system": "", "instruction": "", "input": ""}
    lines = text.splitlines()
    if len(lines) >= 2 and lines[0].strip() == "[Task]":
        system = "\n".join([lines[0].strip(), lines[1].strip()]).strip()
        body = "\n".join(lines[2:]).strip()
    else:
        system = lines[0].strip() if lines else ""
        body = "\n".join(lines[1:]).strip()
    system = re.sub(r"(?i)\bhigh-quality\s+", "", system).strip()
    body = re.sub(
        r"\n\s*(?:\[Output\]\s*)?Return only:\s*\n\s*answer:\s*<explanation>\s*$",
        "",
        body,
        flags=re.I,
    ).strip()
    markers = [
        "[Recommended item]",
        "[Recommended Item]",
        'Recommended item: "',
        "Recommended item:",
    ]
    split_idx = -1
    for marker in markers:
        idx = body.find(marker)
        if idx >= 0:
            split_idx = idx
            break
    if split_idx >= 0:
        instruction = body[:split_idx].strip()
        input_text = body[split_idx:].strip()
    else:
        instruction = body.strip()
        input_text = ""
    return {
        "system": system,
        "instruction": instruction,
        "input": input_text,
    }


def _convert_jobs_to_prompt_dump(jobs: List[Dict]) -> List[Dict]:
    out = []
    for job in jobs:
        row = {
            "item_title": job.get("item_title", ""),
            "history_str": job.get("history_str", ""),
            "prompt": job.get("prompt", ""),
        }
        if "user_interest" in job:
            row["user_interest"] = job.get("user_interest", "")
        if "user_interest_full" in job:
            row["user_interest_full"] = job.get("user_interest_full", "")
        if "item_feature" in job:
            row["item_feature"] = job.get("item_feature", "")
        if "selector_prompt" in job:
            row["selector_prompt"] = job.get("selector_prompt", "")
        if "user_interest_sources" in job:
            row["user_interest_sources"] = job.get("user_interest_sources", {})
        if "item_feature_sources" in job:
            row["item_feature_sources"] = job.get("item_feature_sources", {})
        out.append(row)
    return out


def _generate_outputs_with_llm(examples: List[Dict], api_port: int, api_model_name: str, infer_backend: str, batch_size: int, desc: str):
    if not examples:
        return []
    prompts = [example["prompt"] for example in examples]
    outputs = []
    total_batches = (len(prompts) + max(1, batch_size) - 1) // max(1, batch_size)
    progress = tqdm(range(0, len(prompts), max(1, batch_size)), total=total_batches, desc=f"[LLM] {desc}", unit="batch")
    for start in progress:
        batch = prompts[start:start + max(1, batch_size)]
        batch_outputs = call_llm_no_image_batch(
            batch,
            api_port,
            api_model_name,
            infer_backend=infer_backend,
        )
        outputs.extend(batch_outputs)
        if is_local_vllm_enabled(infer_backend):
            stats = get_local_vllm_last_stats()
            if stats:
                progress.set_postfix_str(
                    f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                    f"out={stats.get('output_tok_s', 0.0):.0f} "
                    f"total={stats.get('total_tok_s', 0.0):.0f} "
                    f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                )
    filtered = []
    for example, output in zip(examples, outputs):
        answer = _extract_answer(output).strip()
        filtered.append(
            {
                "instruction": example["instruction"],
                "input": example["input"],
                "output": answer,
                "system": example["system"],
            }
        )
    print(f"[Generated] {desc}={len(filtered)}")
    return filtered


def _convert_jobs_to_input_only(examples: List[Dict], desc: str):
    out = []
    for example in examples:
        out.append(
            {
                "instruction": example["instruction"],
                "input": example["input"],
                "output": "",
                "system": example["system"],
            }
        )
    print(f"[Generated][input_only] {desc}={len(out)}")
    return out


def _generate_outputs_with_templates(examples: List[Dict], desc: str):
    out = []
    for example in examples:
        answer = _build_source_aware_output(
            example["kind"],
            example.get("item_title", ""),
            example.get("history_str", ""),
            example.get("user_interest_sources", {}),
            example.get("item_feature_sources", {}),
        )
        out.append(
            {
                "instruction": example["instruction"],
                "input": example["input"],
                "output": answer,
                "system": example["system"],
            }
        )
    print(f"[Generated][template] {desc}={len(out)}")
    return out


def _format_user_profile_text(text: str, max_chars: int) -> str:
    cleaned = _clean_user_profile_text(text)
    if not cleaned:
        return ""
    return _clip_text(cleaned, max_chars)


def _extract_interest_entries(text: str) -> List[str]:
    raw_text = str(text or "").replace("\\n", "\n").replace("\r", "\n").strip()
    if not raw_text or raw_text.lower() == "nan":
        return []
    entries: List[str] = []
    for raw_line in raw_text.split("\n"):
        line = str(raw_line).strip()
        if not line:
            continue
        line = re.sub(r"(?im)^\s*(user_interest|review_interest|history_interest)\s*:\s*", "", line).strip()
        line = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", line).strip()
        line = re.sub(r"\s+", " ", line).strip(" \"'")
        if line and line.lower() != "nan":
            entries.append(line)
    return entries


def _format_interest_entries(entries: List[str], max_chars: int) -> str:
    seen = set()
    cleaned = []
    for entry in entries:
        norm = re.sub(r"\s+", " ", str(entry or "")).strip()
        key = norm.lower()
        if not norm or key in seen:
            continue
        seen.add(key)
        cleaned.append(norm)
    if not cleaned:
        return ""
    text = "\n".join(f"{idx}. {entry}" for idx, entry in enumerate(cleaned, start=1))
    return _clip_text(text, max_chars)


def _build_llm_interest_selector_prompt(
    entries: List[str],
    *,
    item_title: str,
    item_feature: str,
    history: str,
    topk: int,
) -> str:
    entry_text = format_interest_entries_shared(entries) or "N/A"
    return render_interest_selector_prompt(
        item_title=str(item_title or "").strip() or "N/A",
        history=str(history or "").strip() or "N/A",
        item_feature=str(item_feature or "").strip() or "N/A",
        candidate_user_interest_points=entry_text,
        topk=topk,
    )


def _parse_llm_selected_numbers(text: str, entries: List[str], topk: int) -> List[str]:
    raw = str(text or "").strip()
    if not raw:
        return []
    numbers: List[int] = []
    match = re.search(r"\{[\s\S]*\}", raw)
    candidates = [match.group(0)] if match else []
    candidates.append(raw)
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            nums = parsed.get("selected_numbers", [])
            if isinstance(nums, list):
                numbers = [int(x) for x in nums if str(x).strip().isdigit()]
                break
        except Exception:
            pass
        m = re.search(r"selected_numbers\s*[:=]\s*\[([^\]]*)\]", candidate, flags=re.I)
        if m:
            numbers = [int(x) for x in re.findall(r"\d+", m.group(1))]
            break
    if not numbers:
        numbers = [int(x) for x in re.findall(r"\d+", raw)]

    selected = []
    seen = set()
    for num in numbers:
        if num < 1 or num > len(entries) or num in seen:
            continue
        seen.add(num)
        selected.append(entries[num - 1])
        if len(selected) >= max(1, int(topk)):
            break
    return selected


def _build_selector_request(
    user_interest_text: str,
    *,
    item_title: str,
    item_feature: str,
    history: str,
    selector_name: str,
    selector_topk: int,
    embedding_candidate_pool: int,
    embedding_model_path: str,
    embedding_device: str,
    selector_min_score: float,
    selector_idf: Dict[str, float],
):
    if selector_name == "llm":
        entries = extract_interest_entries_shared(user_interest_text)
        if not entries:
            return None
        prompt = _build_llm_interest_selector_prompt(
            entries,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            topk=selector_topk,
        )
        fallback_entries = select_interest_entries(
            user_interest_text,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            idf_map=selector_idf,
            topk=selector_topk,
            min_score=selector_min_score,
        )
        return {"entries": entries, "prompt": prompt, "fallback_entries": fallback_entries}

    if selector_name == "embedding_llm":
        candidate_topk = max(int(embedding_candidate_pool), int(selector_topk))
        entries = select_interest_entries_embedding(
            user_interest_text,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            embedding_model_path=embedding_model_path,
            embedding_device=embedding_device,
            topk=candidate_topk,
            min_score=selector_min_score,
        )
        if not entries:
            return None
        prompt = _build_llm_interest_selector_prompt(
            entries,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            topk=selector_topk,
        )
        return {
            "entries": entries,
            "prompt": prompt,
            "fallback_entries": entries[: max(1, int(selector_topk))],
        }
    return None


def _select_user_interest_text(
    user_interest_text: str,
    *,
    item_title: str,
    item_feature: str,
    history: str,
    selector_name: str,
    selector_topk: int,
    embedding_candidate_pool: int,
    embedding_model_path: str,
    embedding_device: str,
    selector_min_score: float,
    selector_idf: Dict[str, float],
    max_chars: int,
) -> tuple[str, str]:
    if selector_name == "none":
        return user_interest_text, ""

    if selector_name == "embedding":
        selected_entries = select_interest_entries_embedding(
            user_interest_text,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            embedding_model_path=embedding_model_path,
            embedding_device=embedding_device,
            topk=selector_topk,
            min_score=selector_min_score,
        )
        selected_text = format_interest_entries_shared(selected_entries, max_chars=max_chars)
        return selected_text or user_interest_text, ""

    selected_entries = select_interest_entries(
        user_interest_text,
        item_title=item_title,
        item_feature=item_feature,
        history=history,
        idf_map=selector_idf,
        topk=selector_topk,
        min_score=selector_min_score,
    )
    selected_text = format_interest_entries_shared(selected_entries, max_chars=max_chars)
    return selected_text or user_interest_text, ""


def _read_user_history(path: str) -> Dict[int, List[int]]:
    user_hist = {}
    with open(path, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            user_id = int(parts[0])
            items_str = parts[1]
            item_ids = [int(item_id) for item_id in items_str.split(",") if item_id]
            user_hist[user_id] = item_ids
    return user_hist


def _discover_chunks(save_path_prefix: str, save_path_suffix: str):
    pattern = f"{save_path_prefix}_*_*." + save_path_suffix
    out = []
    for fp in glob.glob(pattern):
        m = _RANGE_RE.match(fp)
        if not m:
            continue
        out.append((int(m.group(1)), int(m.group(2)), fp))
    out.sort(key=lambda x: (x[0], x[1]))
    return out


def _locate_combined_output(prefix: str, suffix: str, start_idx_plus_1: int = 1) -> str:
    chunks = _discover_chunks(prefix, suffix)
    by_start = {s: (e, fp) for s, e, fp in chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    if chain:
        candidate = f"{prefix}_{start_idx_plus_1}_{chain[-1][1]}.{suffix}"
        if os.path.exists(candidate):
            return candidate
        return chain[-1][2]

    single = f"{prefix}.{suffix}"
    if os.path.exists(single):
        return single
    return ""


def _locate_points_output(prefix: str, suffix: str, start_idx_plus_1: int = 1) -> str:
    pattern = f"{prefix}_*_*_points." + suffix
    chunks = []
    for fp in glob.glob(pattern):
        m = _POINTS_RANGE_RE.match(fp)
        if not m:
            continue
        chunks.append((int(m.group(1)), int(m.group(2)), fp))
    chunks.sort(key=lambda x: (x[0], x[1]))
    by_start = {s: (e, fp) for s, e, fp in chunks}
    chain = []
    cur_start = start_idx_plus_1
    while cur_start in by_start:
        e, fp = by_start[cur_start]
        chain.append((cur_start, e, fp))
        cur_start = e + 1
    if chain:
        candidate = f"{prefix}_{start_idx_plus_1}_{chain[-1][1]}_points.{suffix}"
        if os.path.exists(candidate):
            return candidate
        return chain[-1][2]
    single = f"{prefix}_points.{suffix}"
    if os.path.exists(single):
        return single
    return ""


def _prefer_points_interest_path(path: str) -> str:
    p = str(path or "").strip()
    if not p:
        return p
    if p.endswith("_points.csv"):
        return p
    if p.endswith(".csv"):
        candidate = p[:-4] + "_points.csv"
        if os.path.exists(candidate):
            return candidate
    return p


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
    if strategy == "range":
        return set(sorted_ids[:keep_n])
    if strategy == "spread":
        return set(_spread_select(sorted_ids, keep_n))
    coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
    kept = set(_spread_select(sorted_ids, coverage_n))
    ranked_remaining = sorted(
        (cur_id for cur_id in sorted_ids if cur_id not in kept),
        key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id)
    )
    for cur_id in ranked_remaining[:keep_n - len(kept)]:
        kept.add(cur_id)
    return kept


def _compute_top_user_ids(user_hist, user_top_pct: float, strategy: str):
    user_ids = sorted(user_hist.keys())
    keep_users = len(user_ids) if user_top_pct >= 100 else math.ceil(len(user_ids) * max(0.0, user_top_pct) / 100.0)
    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    return _select_ids(user_ids, keep_users, user_activity, strategy)


def _log_user_range(user_hist, kept_users, user_top_pct: float, strategy: str):
    total = len(user_hist)
    values = [len(user_hist.get(user_id, [])) for user_id in kept_users]
    avg_activity = (sum(values) / len(values)) if values else 0.0
    min_activity = min(values) if values else 0
    max_activity = max(values) if values else 0
    print(
        "[Range Check] Users: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
            total,
            user_top_pct,
            len(kept_users),
            strategy,
            avg_activity,
            min_activity,
            max_activity,
        )
    )


def _build_recommended_item_ids(user_recommend_items: Dict[int, List[int]], kept_users: set, meta_items: Dict[int, Dict], recommended_item_topk: int) -> List[int]:
    topk = min(10, max(1, int(recommended_item_topk)))
    counter = Counter()
    first_seen = {}
    order = 0
    for user_id in sorted(int(x) for x in kept_users):
        for item_id in user_recommend_items.get(user_id, [])[:topk]:
            if item_id not in meta_items:
                continue
            counter[item_id] += 1
            if item_id not in first_seen:
                first_seen[item_id] = order
                order += 1
    return sorted(counter.keys(), key=lambda item_id: (-counter[item_id], first_seen[item_id], item_id))


def _log_recommended_item_range(kept_users: set, recommended_item_topk: int, recommended_item_ids: List[int]):
    topk = min(10, max(1, int(recommended_item_topk)))
    print(
        "[Range Check] Recommended Items: users={}, topk_per_user={}, max_candidate_mentions={}, unique_items_after_merge={}".format(
            len(kept_users),
            topk,
            len(kept_users) * topk,
            len(recommended_item_ids),
        )
    )


def _load_user_interest_map(path: str, max_chars: int) -> Dict[int, str]:
    if (not path) or (not os.path.exists(path)):
        return {}
    if str(path).lower().endswith(".json"):
        return {}
    df = pd.read_csv(path)
    if "user_id" not in df.columns:
        return {}
    value_cols = [
        c for c in ["interest", "user_interest", "review_interest", "history_interest", "explain", "summary"]
        if c in df.columns
    ]
    if not value_cols and ("review_interest" not in df.columns and "history_interest" not in df.columns):
        return {}
    is_points_file = ("interest" in df.columns) and ("user_interest" not in df.columns) and ("review_interest" not in df.columns) and ("history_interest" not in df.columns)
    if is_points_file:
        grouped: Dict[int, List[str]] = {}
        for _, row in df.iterrows():
            try:
                user_id = int(row["user_id"])
            except Exception:
                continue
            point = _format_user_profile_text(row.get("interest", ""), max_chars=0)
            if not point:
                continue
            grouped.setdefault(user_id, [])
            if point not in grouped[user_id]:
                grouped[user_id].append(point)
        out: Dict[int, str] = {}
        for user_id, points in grouped.items():
            merged_points = "\n".join(f"{idx}. {point}" for idx, point in enumerate(points, start=1))
            out[user_id] = _clip_text(merged_points, max_chars) if max_chars and max_chars > 0 else merged_points
        return out
    out = {}
    for _, row in df.iterrows():
        try:
            user_id = int(row["user_id"])
        except Exception:
            continue
        if "user_interest" in df.columns:
            formatted = _format_user_profile_text(row.get("user_interest", ""), max_chars)
            if formatted:
                out[user_id] = formatted
                continue

        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        history_interest = _clean_user_profile_text(row.get("history_interest", ""))
        if review_interest:
            merged = "\n".join(
                [
                    f"review_interest: {review_interest}" if review_interest else "",
                    f"history_interest: {history_interest}" if history_interest else "",
                ]
            ).strip()
            out[user_id] = _clip_text(merged, max_chars)
            continue
        for col in value_cols:
            formatted = _format_user_profile_text(row.get(col, ""), max_chars)
            if formatted:
                out[user_id] = formatted
                break
    return out


def _interest_source_name(path: str) -> str:
    name = os.path.splitext(os.path.basename(str(path or "")))[0].lower()
    if "review" in name:
        return "review_interest"
    if ("interact" in name) or ("history" in name):
        return "history_interest"
    if "user_interest" in name or "interest" in name:
        return "user_interest"
    return "user_interest"


def _load_user_interest_source_maps(paths: List[str], max_chars: int) -> Dict[int, Dict[str, str]]:
    merged: Dict[int, Dict[str, str]] = {}
    for path in paths:
        source = _interest_source_name(path)
        single = _load_user_interest_map(path, 0)
        for user_id, text in single.items():
            if not text:
                continue
            merged.setdefault(user_id, {})
            merged[user_id][source] = text
    return merged


def _merge_user_interest_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, str] = {}
    for path in paths:
        single = _load_user_interest_map(path, max_chars)
        for user_id, text in single.items():
            prev = merged.get(user_id, "")
            if not prev:
                merged[user_id] = text
                continue
            if ("review_interest:" in prev and "history_interest:" in prev) and (
                "review_interest:" not in text and "history_interest:" not in text
            ):
                continue
            if ("review_interest:" in text or "history_interest:" in text) and (
                "review_interest:" not in prev and "history_interest:" not in prev
            ):
                merged[user_id] = text
                continue
            if len(text) > len(prev):
                merged[user_id] = text
    return merged


def _load_user_interest_rows(path: str, max_chars: int) -> List[Dict]:
    if (not path) or (not os.path.exists(path)):
        return []
    if str(path).lower().endswith(".json"):
        return _load_user_interest_rows_from_json(path, max_chars)
    df = pd.read_csv(path)
    if not {"user_id", "item_id"}.issubset(df.columns):
        return []

    rows: List[Dict] = []
    for _, row in df.iterrows():
        try:
            user_id = int(row["user_id"])
            item_id = int(row["item_id"])
        except Exception:
            continue

        review_text = _normalize_csv_text(row.get("review", "")) or _normalize_csv_text(row.get("review_text", ""))
        cot = _normalize_csv_text(row.get("cot", ""))
        answer = _normalize_csv_text(row.get("answer", ""))
        user_interest = _normalize_csv_text(row.get("user_interest", ""))
        legacy_user_interest = _normalize_csv_text(row.get("user_cot", ""))

        if user_interest:
            formatted_profile = _format_user_profile_text(user_interest, max_chars)
        elif legacy_user_interest:
            formatted_profile = _format_user_profile_text(legacy_user_interest, max_chars)
        else:
            # Old module2 finetune export: only keep rows with valid answer and richer reasoning.
            if (not cot) or (not answer) or (len(cot) <= len(answer)) or (not review_text):
                continue
            formatted_profile = _clip_text(format_user_preference_summary(answer), max_chars)

        if not formatted_profile:
            continue

        rows.append(
            {
                "user_id": user_id,
                "item_id": item_id,
                "review_text": review_text,
                "user_interest": formatted_profile,
            }
        )
    return rows


def _merge_user_interest_rows(paths: List[str], max_chars: int) -> List[Dict]:
    rows: List[Dict] = []
    for path in paths:
        rows.extend(_load_user_interest_rows(path, max_chars))
    return rows


def _resolve_globbed_paths(patterns: List[str]) -> List[str]:
    out: List[str] = []
    for pattern in patterns:
        if not pattern:
            continue
        out.extend(sorted(glob.glob(pattern)))
    return out


def _load_explain_rows(paths: List[str]) -> List[Dict]:
    rows: List[Dict] = []
    for path in paths:
        if (not path) or (not os.path.exists(path)):
            continue
        df = pd.read_csv(path)
        required_cols = {"user_id", "item_id", "explain"}
        if not required_cols.issubset(df.columns):
            continue
        for _, row in df.iterrows():
            try:
                user_id = int(row["user_id"])
                item_id = int(row["item_id"])
            except Exception:
                continue
            explain = _clean_explain_text(row.get("explain", ""))
            if not _is_usable_explain_text(explain):
                continue
            rows.append(
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "item_title": _normalize_csv_text(row.get("item_title", "")),
                    "history_str": _normalize_csv_text(row.get("history", "")),
                    "target": explain,
                }
            )
    return rows


def _extract_block(text: str, start_tag: str, end_tag: str | None = None) -> str:
    raw = str(text or "")
    start = raw.find(start_tag)
    if start < 0:
        return ""
    start += len(start_tag)
    if end_tag is None:
        return raw[start:].strip()
    end = raw.find(end_tag, start)
    if end < 0:
        end = len(raw)
    return raw[start:end].strip()


def _load_user_interest_rows_from_json(path: str, max_chars: int) -> List[Dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return []

    rows: List[Dict] = []
    for row in data:
        if not isinstance(row, dict):
            continue
        input_text = str(row.get("input", "")).strip()
        output_text = str(row.get("output", "")).strip()
        item_title = _extract_block(input_text, "item title:", "\nreview:")
        review_text = _extract_block(input_text, "\nreview:", "\nhistorical interactions:")
        history_str = _extract_block(input_text, "\nhistorical interactions:")
        raw_user_interest = _extract_block(output_text, "user_interest:")
        if not raw_user_interest:
            raw_user_interest = _extract_block(output_text, "User preference evidence:")
        if not raw_user_interest:
            raw_user_interest = _extract_block(output_text, "user preference summary:")
        if not raw_user_interest:
            raw_user_interest = str(row.get("user_interest", "")).strip()
        if (not item_title) or (not review_text) or (not raw_user_interest):
            continue
        formatted_profile = _format_user_profile_text(raw_user_interest, max_chars)
        if not formatted_profile:
            continue
        rows.append(
            {
                "item_title": item_title,
                "review_text": review_text,
                "history_str": history_str,
                "user_interest": formatted_profile,
            }
        )
    return rows


def _load_single_item_feature_map(path: str, max_chars: int) -> Dict[int, str]:
    if (not path) or (not os.path.exists(path)):
        return {}
    df = pd.read_csv(path)
    if "item_id" not in df.columns:
        return {}
    value_cols = [c for c in ["feature", "text_feature", "item_feature", "summary", "explain"] if c in df.columns]
    out: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            item_id = int(row["item_id"])
        except Exception:
            continue
        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                cleaned = _clean_item_feature_text(val, 0)
                if cleaned:
                    out[item_id] = cleaned
                    break
    return out


def _feature_source_name(path: str) -> str:
    name = os.path.splitext(os.path.basename(str(path or "")))[0].lower()
    if "review" in name:
        return "review"
    if "image" in name:
        return "image"
    if "text_attribute" in name or "text_feature" in name or "attribute" in name:
        return "text_attribute"
    return name or "feature"


def _feature_source_label(source: str) -> str:
    return str(source or "feature").replace("_", " ")


def _load_item_feature_source_maps(paths: List[str], max_chars: int) -> Dict[int, Dict[str, str]]:
    merged: Dict[int, Dict[str, str]] = {}
    for path in paths:
        source = _feature_source_name(path)
        if source == "num_attribute":
            continue
        single = _load_single_item_feature_map(path, 0)
        for item_id, text in single.items():
            if not text:
                continue
            merged.setdefault(item_id, {})
            merged[item_id][source] = text
    return merged


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, List[str]] = {}
    for path in paths:
        source = _feature_source_name(path)
        single = _load_single_item_feature_map(path, 0)
        for item_id, text in single.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(
                f"{_feature_source_label(source)} feature: "
                f"{format_item_feature_summary(text, max_chars_per_source=0)}"
            )
    out = {}
    for item_id, parts in merged.items():
        cleaned_parts = []
        seen = set()
        for part in parts:
            if not part:
                continue
            key = re.sub(r"\s+", " ", part).strip().lower()
            if key in seen:
                continue
            seen.add(key)
            cleaned_parts.append(part)
        if cleaned_parts:
            out[item_id] = "\n".join(cleaned_parts)
    return out


def _build_history_titles(
    user_hist: Dict[int, List[int]],
    user_id: int,
    item_id: int,
    meta_items: Dict[int, Dict],
    kept_items: set,
    max_history_items: int,
    keep_full_history: bool,
) -> str:
    inters = user_hist.get(user_id, [])
    if keep_full_history:
        hist_source = inters
    else:
        hist_source = inters[:-1]
    hist_items = [
        meta_items[cur_item_id]["title"]
        for cur_item_id in hist_source
        if cur_item_id in meta_items
    ]
    if max_history_items > 0:
        hist_items = hist_items[-max_history_items:]
    cleaned = [str(title or "").strip() for title in hist_items if str(title or "").strip()]
    if not cleaned:
        return "N/A"
    return "\n".join(f"{idx}. {title}" for idx, title in enumerate(cleaned, start=1))


def _append_example(container: List[Dict], instruction: str, system: str, input_text: str, output_text: str):
    container.append({
        "instruction": instruction,
        "input": input_text,
        "output": output_text,
        "system": system,
    })


def _build_basic_input(item_title: str, history_str: str) -> str:
    return (
        f"Recommended item: {item_title}\n"
        f"User's historical interaction records: {history_str}"
    )


def _build_joint_input(item_title: str, history_str: str, user_interest: str, item_feature: str) -> str:
    return _build_basic_input(item_title, history_str)


def _append_jobs_for_item(
    *,
    target_kinds: set,
    history_only_jobs: List[Dict],
    user_interest_jobs: List[Dict],
    item_feature_jobs: List[Dict],
    joint_jobs: List[Dict],
    item_title: str,
    history_str: str,
    user_interest: str,
    user_interest_full: str,
    item_feature: str,
    user_interest_sources: Dict[str, str],
    item_feature_sources: Dict[str, str],
    selector_prompt: str,
    prompt_style: str,
):
    has_user_interest = _has_usable_text(user_interest)
    has_item_feature = _has_usable_text(item_feature)

    if "history_only" in target_kinds:
        prompt = _build_history_only_prompt(
            item_title,
            history_str,
            prompt_style=prompt_style,
        )
        sft_fields = _prompt_to_sft_fields(prompt)
        history_only_jobs.append(
            {
                "kind": "history",
                "instruction": sft_fields["instruction"],
                "system": sft_fields["system"],
                "input": sft_fields["input"],
                "item_title": item_title,
                "history_str": history_str,
                "prompt": prompt,
            }
        )

    if ("user_interest" in target_kinds) and has_user_interest:
        prompt = _build_user_interest_prompt(
            item_title,
            history_str,
            user_interest,
            prompt_style=prompt_style,
        )
        sft_fields = _prompt_to_sft_fields(prompt)
        user_interest_jobs.append(
            {
                "kind": "user",
                "instruction": sft_fields["instruction"],
                "system": sft_fields["system"],
                "input": sft_fields["input"],
                "item_title": item_title,
                "history_str": history_str,
                "user_interest": user_interest,
                "user_interest_full": user_interest_full,
                "user_interest_sources": user_interest_sources,
                "selector_prompt": selector_prompt,
                "prompt": prompt,
            }
        )

    if ("item_feature" in target_kinds) and has_item_feature:
        prompt = _build_item_feature_prompt(
            item_title,
            history_str,
            item_feature,
            prompt_style=prompt_style,
        )
        sft_fields = _prompt_to_sft_fields(prompt)
        item_feature_jobs.append(
            {
                "kind": "item",
                "instruction": sft_fields["instruction"],
                "system": sft_fields["system"],
                "input": sft_fields["input"],
                "item_title": item_title,
                "history_str": history_str,
                "item_feature": item_feature,
                "item_feature_sources": item_feature_sources,
                "prompt": prompt,
            }
        )

    if ("joint" in target_kinds) and has_user_interest and has_item_feature:
        prompt = _build_joint_prompt(
            item_title,
            history_str,
            user_interest,
            item_feature,
            prompt_style=prompt_style,
        )
        sft_fields = _prompt_to_sft_fields(prompt)
        joint_jobs.append(
            {
                "kind": "joint",
                "instruction": sft_fields["instruction"],
                "system": sft_fields["system"],
                "input": sft_fields["input"],
                "item_title": item_title,
                "history_str": history_str,
                "user_interest": user_interest,
                "user_interest_full": user_interest_full,
                "item_feature": item_feature,
                "user_interest_sources": user_interest_sources,
                "item_feature_sources": item_feature_sources,
                "selector_prompt": selector_prompt,
                "prompt": prompt,
            }
        )


def _save_generated_artifacts(kind: str, examples: List[Dict], jobs: List[Dict], paths: Dict[str, str], prompt_paths: Dict[str, str]):
    with open(paths[kind], "w", encoding="utf-8") as f:
        json.dump(examples, f, ensure_ascii=False, indent=2)
    with open(prompt_paths[kind], "w", encoding="utf-8") as f:
        json.dump(_convert_jobs_to_prompt_dump(jobs), f, ensure_ascii=False, indent=2)
    print(f"[Saved] {kind}={len(examples)} -> {paths[kind]}")


def build_datasets(args):
    target_kinds = set(_resolve_target_kinds(args.target_kinds))
    meta_item_df = pd.read_csv(args.meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].fillna("").to_dict("index")
    user_hist = _read_user_history(args.history_file)
    user_recommend_items: Dict[int, List[int]] = {}
    with open(args.recommendation_file, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) <= 1:
                continue
            user_id_str = parts[0]
            user_recommend_items[int(user_id_str)] = [int(x) for x in parts[1:] if x]
    print(f"[Recommendation] file={args.recommendation_file}")

    kept_users = _compute_top_user_ids(
        user_hist,
        args.user_top_pct,
        args.subset_strategy,
    )
    _log_user_range(user_hist, kept_users, args.user_top_pct, args.subset_strategy)
    recommended_item_ids = _build_recommended_item_ids(
        user_recommend_items,
        kept_users,
        meta_items,
        args.recommended_item_topk,
    )
    _log_recommended_item_range(kept_users, args.recommended_item_topk, recommended_item_ids)
    allowed_history_items = set(meta_items.keys())
    recommended_item_id_set = set(recommended_item_ids)

    user_interest_paths = [_prefer_points_interest_path(path) for path in list(args.user_interest_files or [])]
    if args.user_interest_file:
        user_interest_paths.append(_prefer_points_interest_path(args.user_interest_file))
    if not user_interest_paths:
        auto_path = _locate_points_output(args.review_interest_prefix, args.user_interest_suffix, start_idx_plus_1=1)
        if not auto_path:
            auto_path = _locate_combined_output(args.review_interest_prefix, args.user_interest_suffix, start_idx_plus_1=1)
        if auto_path:
            user_interest_paths.append(auto_path)
    user_interest_paths = [path for path in user_interest_paths if path]
    if not user_interest_paths:
        raise FileNotFoundError(
            "未找到用户兴趣文件。请先运行 module2 的 combine，"
            "或显式传 --user_interest_file / --user_interest_files。"
        )

    item_feature_paths = list(args.item_feature_files or [])
    if not item_feature_paths:
        for prefix in [
            args.review_feature_prefix,
            args.image_feature_prefix,
            args.text_attribute_feature_prefix,
        ]:
            auto_path = _locate_combined_output(prefix, args.item_feature_suffix, start_idx_plus_1=1)
            if auto_path:
                item_feature_paths.append(auto_path)

    user_interest_map = _merge_user_interest_maps(user_interest_paths, 0)
    user_interest_source_map = _load_user_interest_source_maps(user_interest_paths, 0)
    item_feature_map = _merge_item_feature_maps(item_feature_paths, 0)
    item_feature_source_map = _load_item_feature_source_maps(item_feature_paths, 0)
    print(f"[Loaded] user_interest_map={len(user_interest_map)} from {len(user_interest_paths)} file(s)")
    print(f"[Loaded] item_feature_map={len(item_feature_map)} from {len(item_feature_paths)} file(s)")
    need_selector = ("user_interest" in target_kinds) or ("joint" in target_kinds)
    if need_selector and args.interest_selector != "none":
        print(
            f"[Selector] mode={args.interest_selector}, topk={args.selected_interest_topk}, "
            f"candidate_pool={args.embedding_candidate_pool}, min_score={args.selected_interest_min_score}"
        )
    selector_idf = build_interest_idf(user_interest_map.values()) if (need_selector and args.interest_selector != "none") else {}

    user_interest_supervision_paths = _resolve_globbed_paths(args.user_interest_explain_patterns)
    item_feature_supervision_paths = _resolve_globbed_paths(args.item_feature_explain_patterns)
    joint_supervision_paths = _resolve_globbed_paths(args.joint_explain_patterns)
    user_interest_supervision_rows = _load_explain_rows(user_interest_supervision_paths)
    item_feature_supervision_rows = _load_explain_rows(item_feature_supervision_paths)
    joint_supervision_rows = _load_explain_rows(joint_supervision_paths)

    history_only_examples = []
    user_interest_examples = []
    item_feature_examples = []
    joint_examples = []

    history_only_jobs = []
    user_interest_jobs = []
    item_feature_jobs = []
    joint_jobs = []
    selector_pending_specs = []
    selector_pending_requests = []
    for user_id in tqdm(sorted(kept_users), total=len(kept_users), desc="[Build Jobs]", unit="user"):
        items = user_hist.get(user_id, [])
        if not items:
            continue
        rec_list = user_recommend_items.get(user_id, [])[: max(1, min(10, int(args.recommended_item_topk)))]
        candidates = [item_id for item_id in rec_list if item_id in recommended_item_id_set and item_id in meta_items]
        if not candidates:
            continue
        for item_id in candidates:
            item_title = meta_items.get(item_id, {}).get("title", "")
            if not item_title:
                continue
            history_str = _build_history_titles(
                user_hist,
                user_id,
                item_id,
                meta_items,
                allowed_history_items,
                args.max_history_items,
                args.keep_full_history,
            )
            user_interest_full = user_interest_map.get(user_id, "")
            item_feature = item_feature_map.get(item_id, "")
            has_user_interest_full = _has_usable_text(user_interest_full)
            if need_selector and has_user_interest_full and args.interest_selector in {"llm", "embedding_llm"}:
                request = _build_selector_request(
                    user_interest_full,
                    item_title=item_title,
                    item_feature=item_feature,
                    history=history_str,
                    selector_name=args.interest_selector,
                    selector_topk=args.selected_interest_topk,
                    embedding_candidate_pool=args.embedding_candidate_pool,
                    embedding_model_path=args.embedding_model_path,
                    embedding_device=args.embedding_device,
                    selector_min_score=args.selected_interest_min_score,
                    selector_idf=selector_idf,
                )
                selector_pending_specs.append(
                    {
                        "item_title": item_title,
                        "history_str": history_str,
                        "user_interest_full": user_interest_full,
                        "item_feature": item_feature,
                        "user_interest_sources": user_interest_source_map.get(user_id, {}),
                        "item_feature_sources": item_feature_source_map.get(item_id, {}),
                    }
                )
                selector_pending_requests.append(request)
                continue

            user_interest = user_interest_full
            selector_prompt = ""
            if need_selector and has_user_interest_full and args.interest_selector != "none":
                user_interest, selector_prompt = _select_user_interest_text(
                    user_interest_full,
                    item_title=item_title,
                    item_feature=item_feature,
                    history=history_str,
                    selector_name=args.interest_selector,
                    selector_topk=args.selected_interest_topk,
                    embedding_candidate_pool=args.embedding_candidate_pool,
                    embedding_model_path=args.embedding_model_path,
                    embedding_device=args.embedding_device,
                    selector_min_score=args.selected_interest_min_score,
                    selector_idf=selector_idf,
                    max_chars=args.max_user_interest_chars,
                )
            _append_jobs_for_item(
                target_kinds=target_kinds,
                history_only_jobs=history_only_jobs,
                user_interest_jobs=user_interest_jobs,
                item_feature_jobs=item_feature_jobs,
                joint_jobs=joint_jobs,
                item_title=item_title,
                history_str=history_str,
                user_interest=user_interest,
                user_interest_full=user_interest_full,
                item_feature=item_feature,
                user_interest_sources=user_interest_source_map.get(user_id, {}),
                item_feature_sources=item_feature_source_map.get(item_id, {}),
                selector_prompt=selector_prompt,
                prompt_style=args.sft_prompt_style,
            )

    selector_uses_llm = need_selector and args.interest_selector in {"llm", "embedding_llm"}
    if is_local_vllm_enabled(args.text_infer_backend) and selector_uses_llm:
        selector_model_path = str(args.selector_vllm_model_path or args.vllm_model_path).strip()
        print(
            f"[Stage] selector runtime: model_path={selector_model_path}, "
            f"batch_size={max(1, int(args.selector_vllm_batch_size or args.llm_batch_size))}, "
            f"max_new_tokens={int(args.selector_vllm_max_new_tokens or args.vllm_max_new_tokens)}"
        )
        configure_local_vllm(
            enabled=True,
            model_path=selector_model_path,
            tensor_parallel_size=args.vllm_tensor_parallel_size,
            gpu_memory_utilization=args.vllm_gpu_memory_utilization,
            max_model_len=args.vllm_max_model_len,
            max_num_seqs=args.vllm_max_num_seqs,
            dtype=args.vllm_dtype,
            max_new_tokens=int(args.selector_vllm_max_new_tokens or args.vllm_max_new_tokens),
        )
        warmup_local_vllm()

    if selector_pending_requests:
        prompts = [req["prompt"] for req in selector_pending_requests if req is not None]
        raw_outputs = []
        if prompts:
            selector_batch_size = max(1, int(args.selector_vllm_batch_size or args.llm_batch_size))
            total_batches = (len(prompts) + selector_batch_size - 1) // selector_batch_size
            progress = tqdm(
                range(0, len(prompts), selector_batch_size),
                total=total_batches,
                desc="[Selector] batched",
                unit="batch",
            )
            for start in progress:
                batch_prompts = prompts[start:start + selector_batch_size]
                batch_outputs = call_llm_no_image_batch(
                    batch_prompts,
                    args.joint_api_port,
                    args.joint_api_model_name,
                    infer_backend=args.text_infer_backend,
                )
                raw_outputs.extend(batch_outputs)
                if is_local_vllm_enabled(args.text_infer_backend):
                    stats = get_local_vllm_last_stats()
                    if stats:
                        progress.set_postfix_str(
                            f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                            f"out={stats.get('output_tok_s', 0.0):.0f} "
                            f"total={stats.get('total_tok_s', 0.0):.0f} "
                            f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                        )

        output_idx = 0
        for spec, request in zip(selector_pending_specs, selector_pending_requests):
            user_interest = spec["user_interest_full"]
            selector_prompt = ""
            if request is not None:
                selector_prompt = request["prompt"]
                raw = raw_outputs[output_idx] if output_idx < len(raw_outputs) else ""
                output_idx += 1
                selected_entries = _parse_llm_selected_numbers(
                    raw, request["entries"], args.selected_interest_topk
                )
                if not selected_entries:
                    selected_entries = request["fallback_entries"]
                user_interest = (
                    format_interest_entries_shared(
                        selected_entries, max_chars=args.max_user_interest_chars
                    )
                    or spec["user_interest_full"]
                )
            _append_jobs_for_item(
                target_kinds=target_kinds,
                history_only_jobs=history_only_jobs,
                user_interest_jobs=user_interest_jobs,
                item_feature_jobs=item_feature_jobs,
                joint_jobs=joint_jobs,
                item_title=spec["item_title"],
                history_str=spec["history_str"],
                user_interest=user_interest,
                user_interest_full=spec["user_interest_full"],
                item_feature=spec["item_feature"],
                user_interest_sources=spec["user_interest_sources"],
                item_feature_sources=spec["item_feature_sources"],
                selector_prompt=selector_prompt,
                prompt_style=args.sft_prompt_style,
            )

    print(
        f"[Jobs] history_only={len(history_only_jobs)} "
        f"user_interest={len(user_interest_jobs)} "
        f"item_feature={len(item_feature_jobs)} joint={len(joint_jobs)}"
    )

    if is_local_vllm_enabled(args.text_infer_backend):
        if selector_uses_llm:
            close_local_vllm()
        print(
            f"[Stage] generation runtime: model_path={args.vllm_model_path}, "
            f"batch_size={args.llm_batch_size}, max_new_tokens={args.vllm_max_new_tokens}"
        )
        configure_local_vllm(
            enabled=True,
            model_path=args.vllm_model_path,
            tensor_parallel_size=args.vllm_tensor_parallel_size,
            gpu_memory_utilization=args.vllm_gpu_memory_utilization,
            max_model_len=args.vllm_max_model_len,
            max_num_seqs=args.vllm_max_num_seqs,
            dtype=args.vllm_dtype,
            max_new_tokens=args.vllm_max_new_tokens,
        )
        warmup_local_vllm()

    os.makedirs(args.output_dir, exist_ok=True)
    slug = _dataset_slug(args.dataset)
    paths = {
        "history_only": os.path.join(args.output_dir, f"explain_history_only_{slug}.json"),
        "user_interest": os.path.join(args.output_dir, f"explain_user_interest_{slug}.json"),
        "item_feature": os.path.join(args.output_dir, f"explain_item_feature_{slug}.json"),
        "joint": os.path.join(args.output_dir, f"explain_user_interest_and_item_feature_{slug}.json"),
    }
    prompt_paths = {
        "history_only": os.path.join(args.output_dir, f"explain_history_only_{slug}_prompts.json"),
        "user_interest": os.path.join(args.output_dir, f"explain_user_interest_{slug}_prompts.json"),
        "item_feature": os.path.join(args.output_dir, f"explain_item_feature_{slug}_prompts.json"),
        "joint": os.path.join(args.output_dir, f"explain_user_interest_and_item_feature_{slug}_prompts.json"),
    }

    if args.input_only:
        history_only_examples = _convert_jobs_to_input_only(history_only_jobs, "history_only")
        if "history_only" in target_kinds:
            _save_generated_artifacts("history_only", history_only_examples, history_only_jobs, paths, prompt_paths)
        user_interest_examples = _convert_jobs_to_input_only(user_interest_jobs, "user_interest")
        if "user_interest" in target_kinds:
            _save_generated_artifacts("user_interest", user_interest_examples, user_interest_jobs, paths, prompt_paths)
        item_feature_examples = _convert_jobs_to_input_only(item_feature_jobs, "item_feature")
        if "item_feature" in target_kinds:
            _save_generated_artifacts("item_feature", item_feature_examples, item_feature_jobs, paths, prompt_paths)
        joint_examples = _convert_jobs_to_input_only(joint_jobs, "joint")
        if "joint" in target_kinds:
            _save_generated_artifacts("joint", joint_examples, joint_jobs, paths, prompt_paths)
    elif args.text_infer_backend == "template":
        history_only_examples = _generate_outputs_with_templates(history_only_jobs, "history_only")
        if "history_only" in target_kinds:
            _save_generated_artifacts("history_only", history_only_examples, history_only_jobs, paths, prompt_paths)
        user_interest_examples = _generate_outputs_with_templates(user_interest_jobs, "user_interest")
        if "user_interest" in target_kinds:
            _save_generated_artifacts("user_interest", user_interest_examples, user_interest_jobs, paths, prompt_paths)
        item_feature_examples = _generate_outputs_with_templates(item_feature_jobs, "item_feature")
        if "item_feature" in target_kinds:
            _save_generated_artifacts("item_feature", item_feature_examples, item_feature_jobs, paths, prompt_paths)
        joint_examples = _generate_outputs_with_templates(joint_jobs, "joint")
        if "joint" in target_kinds:
            _save_generated_artifacts("joint", joint_examples, joint_jobs, paths, prompt_paths)
    else:
        history_only_examples = _generate_outputs_with_llm(
            history_only_jobs,
            args.joint_api_port,
            args.joint_api_model_name,
            args.text_infer_backend,
            args.llm_batch_size,
            "history_only",
        )
        if "history_only" in target_kinds:
            _save_generated_artifacts("history_only", history_only_examples, history_only_jobs, paths, prompt_paths)
        user_interest_examples = _generate_outputs_with_llm(
            user_interest_jobs,
            args.user_interest_api_port,
            args.user_interest_api_model_name,
            args.text_infer_backend,
            args.llm_batch_size,
            "user_interest",
        )
        if "user_interest" in target_kinds:
            _save_generated_artifacts("user_interest", user_interest_examples, user_interest_jobs, paths, prompt_paths)
        item_feature_examples = _generate_outputs_with_llm(
            item_feature_jobs,
            args.item_feature_api_port,
            args.item_feature_api_model_name,
            args.text_infer_backend,
            args.llm_batch_size,
            "item_feature",
        )
        if "item_feature" in target_kinds:
            _save_generated_artifacts("item_feature", item_feature_examples, item_feature_jobs, paths, prompt_paths)
        joint_examples = _generate_outputs_with_llm(
            joint_jobs,
            args.joint_api_port,
            args.joint_api_model_name,
            args.text_infer_backend,
            args.llm_batch_size,
            "joint",
        )
        if "joint" in target_kinds:
            _save_generated_artifacts("joint", joint_examples, joint_jobs, paths, prompt_paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument(
        "--target_kinds",
        nargs="+",
        default=["history_only", "user_interest", "item_feature", "joint"],
        help="Choose which SFT data to generate: history_only, user_interest, item_feature, joint",
    )
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--recommended_item_topk", type=int, default=10)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--review_file", type=str, default="data/review.csv")
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt")
    parser.add_argument(
        "--user_interest_file",
        type=str,
        default="",
        help="用户兴趣文件路径；可传最终 user_interest 文件，或显式指定合并后的用户兴趣文件。",
    )
    parser.add_argument(
        "--user_interest_files",
        nargs="*",
        default=[],
        help="多个用户兴趣文件路径；会按 user_id 合并。",
    )
    parser.add_argument(
        "--user_interest_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module2", "output", "user_interest"),
    )
    parser.add_argument(
        "--review_interest_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module2", "output", "review_interest"),
    )
    parser.add_argument(
        "--history_interest_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module2", "output", "interact_interest"),
    )
    parser.add_argument("--user_interest_suffix", type=str, default="csv")
    parser.add_argument("--item_feature_files", nargs="*", default=[])
    parser.add_argument(
        "--review_feature_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module3", "output", "review_feature"),
    )
    parser.add_argument(
        "--image_feature_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module3", "output", "image_feature"),
    )
    parser.add_argument(
        "--text_attribute_feature_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module3", "output", "text_attribute_feature"),
    )
    parser.add_argument(
        "--num_attribute_feature_prefix",
        type=str,
        default=os.path.join(_PROJECT_ROOT, "code", "module3", "output", "num_attribute_feature"),
    )
    parser.add_argument("--item_feature_suffix", type=str, default="csv")
    parser.add_argument(
        "--user_interest_explain_patterns",
        nargs="*",
        default=[
            "outputs/user-interest/10+10/recommend_explain_gen*.csv",
            "outputs/user-cot/10+10/recommend_explain_gen*.csv",
        ],
    )
    parser.add_argument(
        "--item_feature_explain_patterns",
        nargs="*",
        default=[
            "outputs/item-feature/10+10/recommend_explain_gen*.csv",
        ],
    )
    parser.add_argument(
        "--joint_explain_patterns",
        nargs="*",
        default=[
            "outputs/user-interest-and-item-feature/10+10/recommend_explain_gen*.csv",
            "outputs/user-cot-and-item-feature/10+10/recommend_explain_gen*.csv",
        ],
    )
    parser.add_argument("--text_infer_backend", type=str, default="api", choices=["api", "vllm", "template"])
    parser.add_argument(
        "--sft_prompt_style",
        type=str,
        default="specialized",
        choices=["specialized", "controlled"],
        help="Prompt family used to build SFT inputs.",
    )
    parser.add_argument("--llm_batch_size", type=int, default=64)
    parser.add_argument("--input_only", action="store_true", default=False)
    parser.add_argument(
        "--interest_selector",
        type=str,
        default="embedding_llm",
        choices=["none", "llm", "embedding", "embedding_llm"],
    )
    parser.add_argument("--selected_interest_topk", type=int, default=5)
    parser.add_argument("--embedding_candidate_pool", type=int, default=3)
    parser.add_argument("--embedding_model_path", type=str, default="")
    parser.add_argument("--embedding_device", type=str, default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--selected_interest_min_score", type=float, default=0.0)
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=128)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=512)
    parser.add_argument("--selector_vllm_model_path", type=str, default="")
    parser.add_argument("--selector_vllm_max_new_tokens", type=int, default=64)
    parser.add_argument("--selector_vllm_batch_size", type=int, default=64)
    parser.add_argument("--user_interest_api_port", type=int, default=6012)
    parser.add_argument("--user_interest_api_model_name", type=str, default="explain_user_interest")
    parser.add_argument("--item_feature_api_port", type=int, default=6011)
    parser.add_argument("--item_feature_api_model_name", type=str, default="explain_item_feature")
    parser.add_argument("--joint_api_port", type=int, default=6013)
    parser.add_argument("--joint_api_model_name", type=str, default="explain_agent")
    parser.add_argument(
        "--output_dir",
        type=str,
        default="/home/jingxin-wang/paper/explain_agent/code/module6/LLaMA-Factory/data",
    )
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--keep_full_history", action="store_true", default=False)
    args = parser.parse_args()
    _apply_dataset_paths(args)
    if args.text_infer_backend == "template" and args.interest_selector in {"llm", "embedding_llm"}:
        fallback_selector = "embedding" if args.interest_selector == "embedding_llm" else "none"
        print(
            f"[WARN] text_infer_backend=template does not support LLM-based selector. "
            f"Fallback: {args.interest_selector} -> {fallback_selector}"
        )
        args.interest_selector = fallback_selector
    configure_local_vllm(
        enabled=is_local_vllm_enabled(args.text_infer_backend),
        model_path=args.vllm_model_path,
        tensor_parallel_size=args.vllm_tensor_parallel_size,
        gpu_memory_utilization=args.vllm_gpu_memory_utilization,
        max_model_len=args.vllm_max_model_len,
        max_num_seqs=args.vllm_max_num_seqs,
        dtype=args.vllm_dtype,
        max_new_tokens=args.vllm_max_new_tokens,
    )
    try:
        if is_local_vllm_enabled(args.text_infer_backend):
            warmup_local_vllm()
        build_datasets(args)
    finally:
        close_hf_embedding_runtime(args.embedding_model_path, args.embedding_device)
        close_local_vllm()
