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

from call_llm_local import call_llm_no_image_batch
from summary_utils import format_item_feature_summary, format_user_preference_summary


DEFAULT_DATASET = "Video_Games"
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
_RANGE_RE = re.compile(r".*_(\d+)_(\d+)\.[^.]+$")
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


def _apply_dataset_paths(args):
    for key in ["review_file", "meta_item_file", "history_file", "output_dir"]:
        setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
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
        setattr(args, key, _resolve_external_output_path(getattr(args, key), args.dataset))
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


def _clip_text(text: str, max_chars: int) -> str:
    text = str(text or "").strip()
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + " ..."


def _clean_user_profile_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").strip()
    if (not text) or (text.lower() == "nan"):
        return ""
    text = re.sub(
        r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*",
        "",
        text,
    ).strip()
    text = re.sub(r"\s+", " ", text).strip()
    return "" if text.lower() == "nan" else text


def _normalize_csv_text(value) -> str:
    text = str(value or "").strip()
    return "" if text.lower() == "nan" else text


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


def _clean_item_feature_text(text: str, max_chars: int) -> str:
    text = format_item_feature_summary(text)
    if not text:
        return ""
    cleaned_lines = []
    banned_fragments = [
        "based on the provided review data",
        "to process the item features",
        "here is the summarized list",
        "the image provided does not contain any direct visual information",
        "the image provided does not contain",
        "i will summarize the key points",
        "i will summarize",
    ]
    for raw_line in text.splitlines():
        line = _normalize_csv_text(raw_line)
        if not line:
            continue
        lower = line.lower()
        if any(fragment in lower for fragment in banned_fragments):
            continue
        if lower.startswith("image:") and (
            "does not contain" in lower or
            "not directly related" in lower
        ):
            continue
        cleaned_lines.append(line)
    cleaned = "\n".join(cleaned_lines).strip()
    return _clip_text(cleaned, max_chars) if cleaned else ""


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


def _build_user_interest_prompt(item_title: str, history_str: str, user_interest: str) -> str:
    return (
        "You are writing a recommendation explanation.\n"
        "Use only the evidence below. Do not invent details.\n"
        "Ignore empty, missing, or uninformative fields.\n\n"
        f"Recommended item: \"{item_title}\"\n"
        "User history:\n"
        f"{history_str}\n"
        "User preference evidence:\n"
        f"{user_interest}\n\n"
        "Write a detailed English explanation of why this item fits the user.\n"
        "Use the user-side evidence when it is clearly informative.\n"
        "If the user-side evidence is weak or mismatched, keep the explanation conservative instead of forcing a connection.\n"
        "Integrate the matching analysis naturally into the explanation.\n"
        "Do not compress the explanation into a single short sentence when more grounded detail is available.\n"
        "When possible, explain both what in the user's preferences matches and why the item could still be useful or appealing in practice.\n"
        "You may use more than one paragraph when it makes the explanation clearer.\n"
        "Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.\n\n"
        "Return only:\n"
        "answer: <explanation>"
    )


def _build_item_feature_prompt(item_title: str, history_str: str, item_feature: str) -> str:
    return (
        "You are writing a recommendation explanation.\n"
        "Use only the evidence below. Do not invent details.\n"
        "Ignore empty, missing, or uninformative fields.\n\n"
        f"Recommended item: \"{item_title}\"\n"
        "User history:\n"
        f"{history_str}\n"
        "Item feature evidence:\n"
        f"{item_feature}\n\n"
        "Write a detailed English explanation of why this item fits the user.\n"
        "Use the item-side evidence as the main support.\n"
        "Integrate the matching analysis naturally into the explanation.\n"
        "Do not compress the explanation into a single short sentence when more grounded detail is available.\n"
        "When possible, explain both the most relevant item traits and why those traits could be useful or appealing in practice.\n"
        "You may use more than one paragraph when it makes the explanation clearer.\n"
        "Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.\n\n"
        "Return only:\n"
        "answer: <explanation>"
    )


def _build_joint_prompt(item_title: str, history_str: str, user_interest: str, item_feature: str) -> str:
    return (
        "You are writing a recommendation explanation.\n"
        "Use only the evidence below. Do not invent details.\n"
        "Ignore empty, missing, or uninformative fields.\n\n"
        f"Recommended item: \"{item_title}\"\n"
        "User history:\n"
        f"{history_str}\n"
        "User preference evidence:\n"
        f"{user_interest}\n"
        "Item feature evidence:\n"
        f"{item_feature}\n\n"
        "Write a detailed English explanation of why this item fits the user.\n"
        "When possible, use both user-side and item-side evidence in a balanced way.\n"
        "If the user-side evidence is weak or mismatched, do not force a connection; rely on the supported item-side evidence instead.\n"
        "Integrate the matching analysis naturally into the explanation.\n"
        "Do not compress the explanation into a single short sentence when more grounded detail is available.\n"
        "When possible, explain both the user-side match and the item-side evidence, and clarify why the recommendation could be useful or appealing in practice.\n"
        "You may use more than one paragraph when it makes the explanation clearer.\n"
        "Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.\n\n"
        "Return only:\n"
        "answer: <explanation>"
    )


def _generate_outputs_with_llm(examples: List[Dict], api_port: int, api_model_name: str, infer_backend: str, batch_size: int, desc: str):
    if not examples:
        return []
    prompts = [example["prompt"] for example in examples]
    outputs = []
    for start in range(0, len(prompts), max(1, batch_size)):
        batch = prompts[start:start + max(1, batch_size)]
        batch_outputs = call_llm_no_image_batch(
            batch,
            api_port,
            api_model_name,
            infer_backend=infer_backend,
        )
        outputs.extend(batch_outputs)
    filtered = []
    for example, output in zip(examples, outputs):
        answer = _clean_explain_text(_extract_answer(output))
        if not _is_usable_explain_text(answer):
            continue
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
        if not _is_usable_explain_text(answer):
            continue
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
    structured = format_user_preference_summary(cleaned)
    if structured:
        return _clip_text(structured, max_chars)
    return _clip_text(cleaned, max_chars)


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


def _compute_top_ids(user_hist, item_ids, user_top_pct: float, item_top_pct: float, strategy: str):
    user_ids = sorted(user_hist.keys())
    item_ids = sorted(item_ids)
    keep_users = len(user_ids) if user_top_pct >= 100 else math.ceil(len(user_ids) * max(0.0, user_top_pct) / 100.0)
    keep_items = len(item_ids) if item_top_pct >= 100 else math.ceil(len(item_ids) * max(0.0, item_top_pct) / 100.0)
    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    item_activity = Counter()
    for items in user_hist.values():
        item_activity.update(items)
    return (
        _select_ids(user_ids, keep_users, user_activity, strategy),
        _select_ids(item_ids, keep_items, item_activity, strategy),
    )


def _load_user_interest_map(path: str, max_chars: int) -> Dict[int, str]:
    if (not path) or (not os.path.exists(path)):
        return {}
    if str(path).lower().endswith(".json"):
        return {}
    df = pd.read_csv(path)
    if "user_id" not in df.columns:
        return {}
    value_cols = [c for c in [
        "interest",
        "user_interest",
        "answer",
        "cot",
        "user_cot",
        "review_interest",
        "history_interest",
        "review",
        "explain",
    ] if c in df.columns]
    out: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            user_id = int(row["user_id"])
        except Exception:
            continue
        if "interest" in df.columns:
            interest = _format_user_profile_text(row.get("interest", ""), max_chars)
            if interest:
                out[user_id] = interest
                continue
        if "user_interest" in df.columns:
            user_interest = _format_user_profile_text(row.get("user_interest", ""), max_chars)
            if user_interest:
                out[user_id] = user_interest
                continue

        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        history_interest = _clean_user_profile_text(row.get("history_interest", ""))
        if review_interest or history_interest:
            merged = "\n".join(
                part for part in [
                    f"review_interest: {review_interest}" if review_interest else "",
                    f"history_interest: {history_interest}" if history_interest else "",
                ]
                if part
            )
            formatted = _format_user_profile_text(merged, max_chars)
            if formatted:
                out[user_id] = formatted
                continue

        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                formatted = _format_user_profile_text(val, max_chars)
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
        single = _load_user_interest_map(path, max_chars)
        for user_id, text in single.items():
            if not text:
                continue
            merged.setdefault(user_id, {})
            merged[user_id][source] = text
    return merged


def _merge_user_interest_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, List[str]] = {}
    for path in paths:
        source = _interest_source_name(path)
        single = _load_user_interest_map(path, max_chars)
        for user_id, text in single.items():
            merged.setdefault(user_id, [])
            if source == "user_interest":
                merged[user_id].append(text)
            else:
                merged[user_id].append(f"{source}: {text}")
    out = {}
    for user_id, parts in merged.items():
        cleaned_parts = [
            part for part in parts
            if part and ("nan" not in part.lower())
        ]
        if cleaned_parts:
            out[user_id] = "\n".join(cleaned_parts)
    return out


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
                cleaned = _clean_item_feature_text(val, max_chars)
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


def _load_item_feature_source_maps(paths: List[str], max_chars: int) -> Dict[int, Dict[str, str]]:
    merged: Dict[int, Dict[str, str]] = {}
    for path in paths:
        source = _feature_source_name(path)
        if source == "num_attribute":
            continue
        single = _load_single_item_feature_map(path, max_chars)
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
        single = _load_single_item_feature_map(path, max_chars)
        for item_id, text in single.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(f"{source}: {text}")
    return {item_id: "\n".join(parts) for item_id, parts in merged.items() if parts}


def _build_history_titles(user_hist: Dict[int, List[int]], user_id: int, item_id: int, meta_items: Dict[int, Dict], kept_items: set, max_history_items: int) -> str:
    inters = user_hist.get(user_id, [])
    try:
        cut_pos = inters.index(item_id)
    except ValueError:
        cut_pos = len(inters)
    hist_items = [
        meta_items[cur_item_id]["title"]
        for cur_item_id in inters[:cut_pos]
        if (cur_item_id in meta_items) and (cur_item_id in kept_items)
    ]
    if max_history_items > 0:
        hist_items = hist_items[-max_history_items:]
    return str(hist_items)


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


def build_datasets(args):
    review_df = pd.read_csv(args.review_file)
    meta_item_df = pd.read_csv(args.meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].fillna("").to_dict("index")
    title_to_item_id = {}
    for item_id, meta in meta_items.items():
        title = str(meta.get("title", "")).strip()
        if title and title not in title_to_item_id:
            title_to_item_id[title] = item_id
    user_hist = _read_user_history(args.history_file)

    kept_users, kept_items = _compute_top_ids(
        user_hist,
        meta_items.keys(),
        args.user_top_pct,
        args.item_top_pct,
        args.subset_strategy,
    )

    user_interest_paths = list(args.user_interest_files or [])
    if args.user_interest_file:
        user_interest_paths.append(args.user_interest_file)
    if not user_interest_paths:
        auto_path = _locate_combined_output(args.user_interest_prefix, args.user_interest_suffix, start_idx_plus_1=1)
        if auto_path:
            user_interest_paths.append(auto_path)
    if not user_interest_paths:
        for prefix in [args.review_interest_prefix, args.history_interest_prefix]:
            auto_path = _locate_combined_output(prefix, args.user_interest_suffix, start_idx_plus_1=1)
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

    user_interest_map = _merge_user_interest_maps(user_interest_paths, args.max_user_interest_chars)
    user_interest_source_map = _load_user_interest_source_maps(user_interest_paths, args.max_user_interest_chars)
    item_feature_map = _merge_item_feature_maps(item_feature_paths, args.max_item_feature_chars)
    item_feature_source_map = _load_item_feature_source_maps(item_feature_paths, args.max_item_feature_chars)
    print(f"[Loaded] user_interest_map={len(user_interest_map)} from {len(user_interest_paths)} file(s)")
    print(f"[Loaded] item_feature_map={len(item_feature_map)} from {len(item_feature_paths)} file(s)")

    user_interest_supervision_paths = _resolve_globbed_paths(args.user_interest_explain_patterns)
    item_feature_supervision_paths = _resolve_globbed_paths(args.item_feature_explain_patterns)
    joint_supervision_paths = _resolve_globbed_paths(args.joint_explain_patterns)
    user_interest_supervision_rows = _load_explain_rows(user_interest_supervision_paths)
    item_feature_supervision_rows = _load_explain_rows(item_feature_supervision_paths)
    joint_supervision_rows = _load_explain_rows(joint_supervision_paths)

    user_interest_examples = []
    item_feature_examples = []
    joint_examples = []

    if user_interest_supervision_rows or item_feature_supervision_rows or joint_supervision_rows:
        for row in user_interest_supervision_rows:
            user_id = row["user_id"]
            item_id = row["item_id"]
            if user_id not in kept_users or item_id not in kept_items:
                continue
            item_title = row["item_title"] or meta_items.get(item_id, {}).get("title", "")
            if not item_title:
                continue
            history_str = row["history_str"] or _build_history_titles(
                user_hist, user_id, item_id, meta_items, kept_items, args.max_history_items
            )
            target = row["target"]
            user_interest = user_interest_map.get(user_id, "")
            if user_interest:
                input_text = _build_basic_input(item_title, history_str)
                _append_example(
                    user_interest_examples,
                    "Write a detailed English explanation of why this item fits the user.",
                    "Use the user preference evidence when it is clearly informative. If it is weak or mismatched, keep the explanation conservative instead of forcing a connection. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                    input_text,
                    target,
                )

        for row in item_feature_supervision_rows:
            user_id = row["user_id"]
            item_id = row["item_id"]
            if user_id not in kept_users or item_id not in kept_items:
                continue
            item_title = row["item_title"] or meta_items.get(item_id, {}).get("title", "")
            item_feature = item_feature_map.get(item_id, "")
            if (not item_title) or (not item_feature):
                continue
            history_str = row["history_str"] or _build_history_titles(
                user_hist, user_id, item_id, meta_items, kept_items, args.max_history_items
            )
            input_text = _build_basic_input(item_title, history_str)
            _append_example(
                item_feature_examples,
                "Write a detailed English explanation of why this item fits the user.",
                "Use the item feature summary as the main support. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                input_text,
                row["target"],
            )

        for row in joint_supervision_rows:
            user_id = row["user_id"]
            item_id = row["item_id"]
            if user_id not in kept_users or item_id not in kept_items:
                continue
            item_title = row["item_title"] or meta_items.get(item_id, {}).get("title", "")
            user_interest = user_interest_map.get(user_id, "")
            item_feature = item_feature_map.get(item_id, "")
            if (not item_title) or (not user_interest) or (not item_feature):
                continue
            history_str = row["history_str"] or _build_history_titles(
                user_hist, user_id, item_id, meta_items, kept_items, args.max_history_items
            )
            input_text = _build_joint_input(item_title, history_str, user_interest, item_feature)
            _append_example(
                joint_examples,
                "Write a detailed English explanation of why this item fits the user.",
                "When possible, use both user preference evidence and item feature evidence in a balanced way. If the user-side evidence is weak or mismatched, do not force a connection; rely on the supported item-side evidence instead. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                input_text,
                row["target"],
            )
    else:
        user_interest_jobs = []
        item_feature_jobs = []
        joint_jobs = []
        for _, row in review_df.iterrows():
            try:
                user_id = int(row["user_id"])
                item_id = int(row["item_id"])
            except Exception:
                continue
            if user_id not in kept_users or item_id not in kept_items:
                continue
            item_title = meta_items.get(item_id, {}).get("title", "")
            if not item_title:
                continue
            history_str = _build_history_titles(
                user_hist, user_id, item_id, meta_items, kept_items, args.max_history_items
            )
            user_interest = user_interest_map.get(user_id, "")
            item_feature = item_feature_map.get(item_id, "")
            if user_interest:
                input_text = _build_basic_input(item_title, history_str)
                user_interest_jobs.append(
                    {
                        "kind": "user",
                        "instruction": "Write a detailed English explanation of why this item fits the user.",
                        "system": "Use the user preference evidence when it is clearly informative. If it is weak or mismatched, keep the explanation conservative instead of forcing a connection. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                        "input": input_text,
                        "item_title": item_title,
                        "history_str": history_str,
                        "user_interest": user_interest,
                        "user_interest_sources": user_interest_source_map.get(user_id, {}),
                        "prompt": _build_user_interest_prompt(item_title, history_str, user_interest),
                    }
                )
            if item_feature:
                input_text = _build_basic_input(item_title, history_str)
                item_feature_jobs.append(
                    {
                        "kind": "item",
                        "instruction": "Write a detailed English explanation of why this item fits the user.",
                        "system": "Use the item feature summary as the main support. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                        "input": input_text,
                        "item_title": item_title,
                        "history_str": history_str,
                        "item_feature": item_feature,
                        "item_feature_sources": item_feature_source_map.get(item_id, {}),
                        "prompt": _build_item_feature_prompt(item_title, history_str, item_feature),
                    }
                )
            if user_interest and item_feature:
                input_text = _build_joint_input(item_title, history_str, user_interest, item_feature)
                joint_jobs.append(
                    {
                        "kind": "joint",
                        "instruction": "Write a detailed English explanation of why this item fits the user.",
                        "system": "When possible, use both user preference evidence and item feature evidence in a balanced way. If the user-side evidence is weak or mismatched, do not force a connection; rely on the supported item-side evidence instead. Integrate the matching analysis naturally into the explanation. You may use more than one paragraph when it makes the explanation clearer.",
                        "input": input_text,
                        "item_title": item_title,
                        "history_str": history_str,
                        "user_interest": user_interest,
                        "item_feature": item_feature,
                        "user_interest_sources": user_interest_source_map.get(user_id, {}),
                        "item_feature_sources": item_feature_source_map.get(item_id, {}),
                        "prompt": _build_joint_prompt(item_title, history_str, user_interest, item_feature),
                    }
                )

        if args.input_only:
            user_interest_examples = _convert_jobs_to_input_only(user_interest_jobs, "user_interest")
            item_feature_examples = _convert_jobs_to_input_only(item_feature_jobs, "item_feature")
            joint_examples = _convert_jobs_to_input_only(joint_jobs, "joint")
        elif args.text_infer_backend == "template":
            user_interest_examples = _generate_outputs_with_templates(user_interest_jobs, "user_interest")
            item_feature_examples = _generate_outputs_with_templates(item_feature_jobs, "item_feature")
            joint_examples = _generate_outputs_with_templates(joint_jobs, "joint")
        else:
            user_interest_examples = _generate_outputs_with_llm(
                user_interest_jobs,
                args.user_interest_api_port,
                args.user_interest_api_model_name,
                args.text_infer_backend,
                args.llm_batch_size,
                "user_interest",
            )
            item_feature_examples = _generate_outputs_with_llm(
                item_feature_jobs,
                args.item_feature_api_port,
                args.item_feature_api_model_name,
                args.text_infer_backend,
                args.llm_batch_size,
                "item_feature",
            )
            joint_examples = _generate_outputs_with_llm(
                joint_jobs,
                args.joint_api_port,
                args.joint_api_model_name,
                args.text_infer_backend,
                args.llm_batch_size,
                "joint",
            )

    os.makedirs(args.output_dir, exist_ok=True)
    slug = _dataset_slug(args.dataset)
    paths = {
        "user_interest": os.path.join(args.output_dir, f"explain_user_interest_{slug}.json"),
        "item_feature": os.path.join(args.output_dir, f"explain_item_feature_{slug}.json"),
        "joint": os.path.join(args.output_dir, f"explain_user_interest_and_item_feature_{slug}.json"),
    }
    with open(paths["user_interest"], "w", encoding="utf-8") as f:
        json.dump(user_interest_examples, f, ensure_ascii=False, indent=2)
    with open(paths["item_feature"], "w", encoding="utf-8") as f:
        json.dump(item_feature_examples, f, ensure_ascii=False, indent=2)
    with open(paths["joint"], "w", encoding="utf-8") as f:
        json.dump(joint_examples, f, ensure_ascii=False, indent=2)

    print(f"[Saved] user_interest={len(user_interest_examples)} -> {paths['user_interest']}")
    print(f"[Saved] item_feature={len(item_feature_examples)} -> {paths['item_feature']}")
    print(f"[Saved] joint={len(joint_examples)} -> {paths['joint']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--item_top_pct", type=float, default=100.0)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--review_file", type=str, default="data/review.csv")
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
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
    parser.add_argument("--llm_batch_size", type=int, default=64)
    parser.add_argument("--input_only", action="store_true", default=False)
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
    parser.add_argument("--max_history_items", type=int, default=30)
    parser.add_argument("--max_user_interest_chars", type=int, default=600)
    parser.add_argument("--max_item_feature_chars", type=int, default=600)
    args = parser.parse_args()
    _apply_dataset_paths(args)
    build_datasets(args)
