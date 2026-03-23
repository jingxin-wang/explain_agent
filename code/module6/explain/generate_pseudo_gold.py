import argparse
import hashlib
import json
import math
import os
import re
from collections import Counter
from typing import Dict, List

import pandas as pd
from tqdm import tqdm

from explain_prompt_template import en_prompt_template
from artifact_locator import (
    module2_review_interest_candidates,
    module3_item_feature_candidates,
)
from call_llm_local import (
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from explain_prompt_renderer import render_interest_selector_prompt
from interest_selector import (
    build_interest_idf,
    extract_interest_entries,
    format_interest_entries,
    select_interest_entries,
    select_interest_entries_embedding,
)
from summary_utils import format_item_feature_summary

DEFAULT_DATASET = "amazon_industrial_and_scientific"
_PROMPT_MODE_LABELS = {
    "history-only": "history_only",
    "user-interest": "user_interest",
    "item-feature": "item_feature",
    "user-interest-and-item-feature": "joint",
}
_PSEUDO_GOLD_TEMPLATE_KEYS = {
    "history-only": "pseudo_gold_history_only",
    "user-interest": "pseudo_gold_user_interest",
    "item-feature": "pseudo_gold_item_feature",
    "user-interest-and-item-feature": "pseudo_gold_joint",
}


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
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return p
            return candidate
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


def _auto_fill_user_interest_files(args) -> None:
    if args.user_interest_file or args.user_interest_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module2", "output", args.dataset)
    )
    candidates = module2_review_interest_candidates(base_dir, args.user_top_pct)
    args.user_interest_files = [path for path in candidates if path]


def _auto_fill_item_feature_files(args) -> None:
    if args.item_feature_file or args.item_feature_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module3", "output", args.dataset)
    )
    candidates = module3_item_feature_candidates(base_dir, args.user_top_pct, args.recommended_item_topk)
    args.item_feature_files = [path for path in candidates if path]


def _apply_dataset_paths(args):
    keys = ["meta_item_file", "history_file", "output_dir"]
    for key in keys:
        if hasattr(args, key):
            setattr(args, key, _with_dataset_subdir(getattr(args, key), args.dataset))
    if hasattr(args, "recommendation_file"):
        args.recommendation_file = _resolve_recommendation_file(args.recommendation_file, args.dataset)
    if hasattr(args, "user_interest_file"):
        args.user_interest_file = _resolve_external_output_path(args.user_interest_file, args.dataset)
    if hasattr(args, "user_interest_files") and args.user_interest_files:
        args.user_interest_files = [
            _resolve_external_output_path(path, args.dataset) for path in args.user_interest_files
        ]
    if hasattr(args, "item_feature_file"):
        args.item_feature_file = _resolve_external_output_path(args.item_feature_file, args.dataset)
    if hasattr(args, "item_feature_files") and args.item_feature_files:
        args.item_feature_files = [
            _resolve_external_output_path(path, args.dataset) for path in args.item_feature_files
        ]


def extract_answer(text: str) -> str:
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
            ans = m.group(1).strip()
            if len(ans) >= 2 and ((ans[0] == ans[-1] == '"') or (ans[0] == ans[-1] == "'")):
                ans = ans[1:-1].strip()
            return ans
    s = re.sub(r"(?is)\b(chain\s*of\s*thought|analysis|reasoning)\s*:\s*.*?(?=\n|$)", "", s).strip()
    if "\n" in s:
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        s = lines[-1] if lines else s
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()
    return s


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


def top_ids_by_pct(all_ids, pct, activity_map=None, strategy="hybrid"):
    all_sorted = sorted(all_ids)
    n = len(all_sorted)
    keep_n = n if pct >= 100 else math.ceil(n * max(0.0, pct) / 100.0)
    activity_map = activity_map or {}
    if keep_n >= n:
        kept = set(all_sorted)
    elif strategy == "range":
        kept = set(all_sorted[:keep_n])
    elif strategy == "spread":
        kept = set(_spread_select(all_sorted, keep_n))
    else:
        coverage_n = min(keep_n, max(1, int(round(keep_n * 0.7))))
        kept = set(_spread_select(all_sorted, coverage_n))
        ranked_remaining = sorted(
            (cur_id for cur_id in all_sorted if cur_id not in kept),
            key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id),
        )
        for cur_id in ranked_remaining[: keep_n - len(kept)]:
            kept.add(cur_id)
    return kept


def log_user_range(all_user_ids, kept_user_ids, user_top_pct, activity_map, strategy):
    total = len(all_user_ids)
    keep_count = len(kept_user_ids)
    values = [int(activity_map.get(cur_id, 0)) for cur_id in kept_user_ids]
    avg_activity = (sum(values) / len(values)) if values else 0.0
    min_activity = min(values) if values else 0
    max_activity = max(values) if values else 0
    print(
        "[Range Check] Users: total={}, keep_pct={}%, keep_count={}, strategy={}, activity(avg/min/max)={:.2f}/{}/{}".format(
            total,
            user_top_pct,
            keep_count,
            strategy,
            avg_activity,
            min_activity,
            max_activity,
        )
    )


def build_recommended_item_ids(user_recommend_items: Dict[int, List[int]], kept_user_ids: set, meta_items: Dict[int, Dict], recommended_item_topk: int) -> List[int]:
    topk = min(10, max(1, int(recommended_item_topk)))
    counter = Counter()
    first_seen = {}
    order = 0
    for user_id in sorted(int(x) for x in kept_user_ids):
        for item_id in user_recommend_items.get(user_id, [])[:topk]:
            if item_id not in meta_items:
                continue
            counter[item_id] += 1
            if item_id not in first_seen:
                first_seen[item_id] = order
                order += 1
    return sorted(counter.keys(), key=lambda item_id: (-counter[item_id], first_seen[item_id], item_id))


def log_recommended_item_range(user_recommend_items: Dict[int, List[int]], kept_user_ids: set, recommended_item_topk: int, recommended_item_ids: List[int]) -> None:
    topk = min(10, max(1, int(recommended_item_topk)))
    user_count = len(kept_user_ids)
    max_candidate_mentions = user_count * topk
    print(
        "[Range Check] Recommended Items: users={}, topk_per_user={}, max_candidate_mentions={}, unique_items_after_merge={}".format(
            user_count,
            topk,
            max_candidate_mentions,
            len(recommended_item_ids),
        )
    )


def _clip_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if max_chars > 0 and len(s) > max_chars:
        return s[:max_chars].rstrip() + " ..."
    return s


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


def _clean_user_profile_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").strip()
    if not text:
        return ""
    text = re.sub(r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*", "", text).strip()
    text = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", text).strip()
    return re.sub(r"\s+", " ", text).strip()


def _format_user_profile_text(text: str, max_chars: int) -> str:
    cleaned = _clean_user_profile_text(text)
    if not cleaned:
        return ""
    return cleaned


def _template_index(*parts: str, size: int) -> int:
    normalized = [str(part) for part in parts]
    digest = hashlib.md5(json.dumps(normalized, ensure_ascii=True).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % max(1, size)


def _normalize_csv_text(value) -> str:
    text = str(value or "").strip()
    return "" if text.lower() == "nan" else text


def _has_usable_text(value) -> bool:
    text = _normalize_csv_text(value)
    if not text:
        return False
    compact = re.sub(r"\s+", " ", text).strip().lower()
    return compact not in {"n/a", "na", "none", "null"}


def _load_user_interest_map(path: str, max_chars: int) -> Dict[int, str]:
    if not path:
        return {}
    if not os.path.exists(path):
        print(f"[WARN] user_interest_file not found, skip: {path}")
        return {}
    df = pd.read_csv(path)
    if "user_id" not in df.columns:
        print(f"[WARN] user_interest_file missing user_id, skip: {path}")
        return {}
    value_cols = [
        c for c in ["interest", "user_interest", "review_interest", "history_interest", "explain", "summary"]
        if c in df.columns
    ]
    if not value_cols and ("review_interest" not in df.columns and "history_interest" not in df.columns):
        print(f"[WARN] user_interest_file has no usable text column, skip: {path}")
        return {}
    is_points_file = any(col in df.columns for col in ["interest"]) and ("user_interest" not in df.columns) and ("review_interest" not in df.columns) and ("history_interest" not in df.columns)
    if is_points_file:
        grouped: Dict[int, List[str]] = {}
        for _, row in df.iterrows():
            try:
                uid = int(row["user_id"])
            except Exception:
                continue
            point = _format_user_profile_text(row.get("interest", ""), max_chars=0)
            if not point:
                continue
            grouped.setdefault(uid, [])
            if point not in grouped[uid]:
                grouped[uid].append(point)
        out = {}
        for uid, points in grouped.items():
            merged_points = "\n".join(f"{idx}. {point}" for idx, point in enumerate(points, start=1))
            out[uid] = merged_points
        return out
    out = {}
    for _, row in df.iterrows():
        try:
            uid = int(row["user_id"])
        except Exception:
            continue
        if "user_interest" in df.columns:
            formatted = _format_user_profile_text(row.get("user_interest", ""), max_chars)
            if formatted:
                out[uid] = formatted
                continue
        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        history_interest = _clean_user_profile_text(row.get("history_interest", ""))
        if review_interest or history_interest:
            merged = "\n".join(
                [
                    f"review_interest: {review_interest}" if review_interest else "",
                    f"history_interest: {history_interest}" if history_interest else "",
                ]
            ).strip()
            out[uid] = merged
            continue
        for col in value_cols:
            formatted = _format_user_profile_text(row.get(col, ""), max_chars)
            if formatted:
                out[uid] = formatted
                break
    return out


def _load_user_interest_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, str] = {}
    for path in paths:
        cur_map = _load_user_interest_map(path, max_chars)
        for uid, text in cur_map.items():
            prev = merged.get(uid, "")
            if not prev:
                merged[uid] = text
                continue
            if ("review_interest:" in prev and "history_interest:" in prev) and (
                "review_interest:" not in text and "history_interest:" not in text
            ):
                continue
            if ("review_interest:" in text or "history_interest:" in text) and (
                "review_interest:" not in prev and "history_interest:" not in prev
            ):
                merged[uid] = text
                continue
            merged[uid] = text
    return merged


def _load_item_feature_map(path: str, max_chars: int) -> Dict[int, str]:
    if not path:
        return {}
    if not os.path.exists(path):
        print(f"[WARN] item_feature_file not found, skip: {path}")
        return {}
    df = pd.read_csv(path)
    if "item_id" not in df.columns:
        print(f"[WARN] item_feature_file missing item_id, skip: {path}")
        return {}
    value_cols = [c for c in ["feature", "text_feature", "item_feature", "summary", "explain"] if c in df.columns]
    if not value_cols:
        print(f"[WARN] item_feature_file has no usable text column, skip: {path}")
        return {}
    value_col = value_cols[0]
    out = {}
    for _, row in df.iterrows():
        try:
            iid = int(row["item_id"])
        except Exception:
            continue
        text = str(row.get(value_col, "")).strip()
        if text and text.lower() != "nan":
            formatted = format_item_feature_summary(text, max_chars_per_source=0)
            out[iid] = formatted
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


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged = {}
    for path in paths:
        source = _feature_source_name(path)
        single_map = _load_item_feature_map(path, 0)
        for item_id, text in single_map.items():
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
            key = re.sub(r"\s+", " ", str(part or "")).strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            cleaned_parts.append(part)
        if cleaned_parts:
            out[item_id] = "\n".join(cleaned_parts)
    return out


def _append_rows_to_csv(csv_path: str, rows: List[Dict], header_cols: List[str]):
    if not rows:
        return
    df = pd.DataFrame(rows, columns=header_cols)
    need_header = (not os.path.exists(csv_path)) or (os.path.getsize(csv_path) == 0)
    df.to_csv(csv_path, index=False, mode="a", header=need_header, encoding="utf-8")


def _default_prompt_output_file(output_file: str) -> str:
    root, ext = os.path.splitext(output_file)
    ext = ext or ".csv"
    return f"{root}_prompts{ext}"


def _format_history_block(history_titles: List[str]) -> str:
    cleaned = [str(title or "").strip() for title in history_titles if str(title or "").strip()]
    if not cleaned:
        return "N/A"
    return "\n".join(f"{idx}. {title}" for idx, title in enumerate(cleaned, start=1))


def _strip_existing_pseudo_gold_blocks(text: str) -> str:
    cleaned = re.sub(
        r"(?is)\n*(?:\[Output\]\s*)?Return only:\s*answer:\s*<explanation>\s*$",
        "",
        str(text or "").strip(),
    ).rstrip()
    marker = re.search(r"(?im)^\s*(?:\[Recommended Item\]|\[Recommended item\]|Recommended item\s*:)\s*", cleaned)
    if marker:
        cleaned = cleaned[:marker.start()].rstrip()
    return cleaned


def _render_pseudo_gold_prompt(
    prompt_mode: str,
    prompt_style: str,
    *,
    item_title: str,
    history: str,
    user_interest: str,
    item_feature: str,
) -> str:
    if prompt_style != "specialized":
        raise ValueError(f"Unsupported gold prompt_style: {prompt_style}")
    template_key = _PSEUDO_GOLD_TEMPLATE_KEYS[prompt_mode]
    templates = en_prompt_template[template_key]
    index = _template_index(
        item_title,
        history,
        user_interest,
        item_feature,
        prompt_mode,
        template_key,
        size=len(templates),
    )
    rendered = templates[index].format(
        item_title=item_title,
        history=history,
        user_interest=user_interest or "N/A",
        item_feature=item_feature or "N/A",
    )
    return rendered.strip() + "\n"


def _resolve_prompt_mode(user_interest: str, item_feature: str) -> str:
    has_user_interest = _has_usable_text(user_interest)
    has_item_feature = _has_usable_text(item_feature)
    if has_user_interest and has_item_feature:
        return "user-interest-and-item-feature"
    if has_item_feature:
        return "item-feature"
    if has_user_interest:
        return "user-interest"
    return "history-only"


def _context_availability_flags(user_interest: str, item_feature: str) -> Dict[str, int]:
    has_user_interest = int(_has_usable_text(user_interest))
    has_item_feature = int(_has_usable_text(item_feature))
    return {
        "has_user_interest": has_user_interest,
        "has_item_feature": has_item_feature,
        "has_full_context": int(has_user_interest and has_item_feature),
    }


def _build_interest_selector_prompt(
    entries: List[str],
    *,
    item_title: str,
    item_feature: str,
    history: str,
    topk: int,
) -> str:
    entry_text = format_interest_entries(entries) or "N/A"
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
        entries = extract_interest_entries(user_interest_text)
        if not entries:
            return None
        prompt = _build_interest_selector_prompt(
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
        prompt = _build_interest_selector_prompt(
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
        selected_text = format_interest_entries(selected_entries)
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
    selected_text = format_interest_entries(selected_entries)
    return selected_text or user_interest_text, ""


def _build_jobs(
    kept_users_sorted: List[int],
    user_hist: Dict[int, List[int]],
    user_recommend_items: Dict[int, List[int]],
    meta_items: Dict[int, Dict],
    user_interest_map: Dict[int, str],
    item_feature_map: Dict[int, str],
    max_history_items: int,
    recommended_item_topk: int,
    keep_full_history: bool,
) -> tuple[List[Dict], Counter]:
    topk = min(10, max(1, int(recommended_item_topk)))
    specs: List[Dict] = []
    drop_counter: Counter = Counter()
    for user_id in kept_users_sorted:
        items = user_hist.get(user_id, [])
        if not items:
            drop_counter["missing_history_items"] += 1
            continue
        user_hist_no_last = items if keep_full_history else items[:-1]
        last_item_id = items[-1] if items else None
        user_hist_no_last_titles = [
            meta_items[x]["title"] for x in user_hist_no_last if x in meta_items
        ]
        rec_list = user_recommend_items.get(user_id, [])[:topk]
        candidates = [it for it in rec_list if it in meta_items]
        if not candidates:
            drop_counter["missing_recommendation_candidates"] += 1
            continue
        history_titles = user_hist_no_last_titles[-max_history_items:] if max_history_items > 0 else user_hist_no_last_titles
        history_str = _format_history_block(history_titles)
        for item_id in candidates:
            item_title = meta_items[item_id]["title"]
            if not str(item_title or "").strip():
                drop_counter["missing_item_title"] += 1
                continue
            user_interest = user_interest_map.get(user_id, "")
            item_feature = item_feature_map.get(item_id, "")
            specs.append({
                "user_id": user_id,
                "item_id": item_id,
                "have_review": (last_item_id is not None) and (item_id == last_item_id),
                "history": history_str,
                "item_title": item_title,
                "user_interest": user_interest,
                "item_feature": item_feature,
            })
    return specs, drop_counter


def _finalize_jobs(specs: List[Dict], args) -> List[Dict]:
    needs_selector = args.interest_selector != "none"
    selector_idf = (
        build_interest_idf(
            spec["user_interest"]
            for spec in specs
            if _has_usable_text(spec.get("user_interest", ""))
        )
        if needs_selector
        else {}
    )
    pending_specs: List[Dict] = []
    pending_requests: List[Dict | None] = []
    jobs: List[Dict] = []

    for spec in specs:
        user_interest_full = spec.get("user_interest", "")
        item_feature = spec.get("item_feature", "")
        prompt_mode = _resolve_prompt_mode(user_interest_full, item_feature)
        use_selector = (
            needs_selector
            and prompt_mode in {"user-interest", "user-interest-and-item-feature"}
            and _has_usable_text(user_interest_full)
        )

        if use_selector and args.interest_selector in {"llm", "embedding_llm"}:
            request = _build_selector_request(
                user_interest_full,
                item_title=spec["item_title"],
                item_feature=item_feature,
                history=spec["history"],
                selector_name=args.interest_selector,
                selector_topk=args.selected_interest_topk,
                embedding_candidate_pool=args.embedding_candidate_pool,
                embedding_model_path=args.embedding_model_path,
                embedding_device=args.embedding_device,
                selector_min_score=args.selected_interest_min_score,
                selector_idf=selector_idf,
            )
            pending_specs.append(spec)
            pending_requests.append(request)
            continue

        selected_user_interest = user_interest_full
        selector_prompt = ""
        if use_selector:
            selected_user_interest, selector_prompt = _select_user_interest_text(
                user_interest_full,
                item_title=spec["item_title"],
                item_feature=item_feature,
                history=spec["history"],
                selector_name=args.interest_selector,
                selector_topk=args.selected_interest_topk,
                embedding_candidate_pool=args.embedding_candidate_pool,
                embedding_model_path=args.embedding_model_path,
                embedding_device=args.embedding_device,
                selector_min_score=args.selected_interest_min_score,
                selector_idf=selector_idf,
            )

        final_mode = _resolve_prompt_mode(selected_user_interest, item_feature)
        context_flags = _context_availability_flags(selected_user_interest, item_feature)
        jobs.append(
            {
                **spec,
                "user_interest_full": user_interest_full,
                "user_interest": selected_user_interest or "N/A",
                "item_feature": item_feature or "N/A",
                **context_flags,
                "prompt_mode": final_mode,
                "prompt_mode_label": _PROMPT_MODE_LABELS[final_mode],
                "selector_prompt": selector_prompt,
                "prompt": _render_pseudo_gold_prompt(
                    final_mode,
                    args.prompt_style,
                    item_title=spec["item_title"],
                    history=spec["history"],
                    user_interest=selected_user_interest or "N/A",
                    item_feature=item_feature or "N/A",
                ),
            }
        )

    if pending_requests:
        prompts = [req["prompt"] for req in pending_requests if req is not None]
        raw_outputs = []
        if prompts:
            selector_batch_size = max(1, int(args.selector_vllm_batch_size or args.vllm_batch_size))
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
                    args.api_port,
                    args.api_model_name,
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
        for spec, request in zip(pending_specs, pending_requests):
            user_interest_full = spec.get("user_interest", "")
            item_feature = spec.get("item_feature", "")
            selected_user_interest = user_interest_full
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
                selected_user_interest = format_interest_entries(selected_entries) or user_interest_full

            final_mode = _resolve_prompt_mode(selected_user_interest, item_feature)
            context_flags = _context_availability_flags(selected_user_interest, item_feature)
            jobs.append(
                {
                    **spec,
                    "user_interest_full": user_interest_full,
                    "user_interest": selected_user_interest or "N/A",
                    "item_feature": item_feature or "N/A",
                    **context_flags,
                    "prompt_mode": final_mode,
                    "prompt_mode_label": _PROMPT_MODE_LABELS[final_mode],
                    "selector_prompt": selector_prompt,
                    "prompt": _render_pseudo_gold_prompt(
                        final_mode,
                        args.prompt_style,
                        item_title=spec["item_title"],
                        history=spec["history"],
                        user_interest=selected_user_interest or "N/A",
                        item_feature=item_feature or "N/A",
                    ),
                }
            )

    return jobs


def _run_jobs_vllm(jobs: List[Dict], args, out_file: str, cols: List[str], prompt_out_file: str, prompt_cols: List[str]):
    rows_buffer: List[Dict] = []
    prompt_rows_buffer: List[Dict] = []
    pbar = tqdm(total=len(jobs), desc="Pseudo-Gold")
    try:
        for start in range(0, len(jobs), max(1, args.vllm_batch_size)):
            batch_jobs = jobs[start:start + max(1, args.vllm_batch_size)]
            prompts = [job["prompt"] for job in batch_jobs]
            outputs = call_llm_no_image_batch(
                prompts,
                args.api_port,
                args.api_model_name,
                infer_backend=args.text_infer_backend,
            )
            for job, output in zip(batch_jobs, outputs):
                rows_buffer.append(
                    {
                        "user_id": job["user_id"],
                        "item_id": job["item_id"],
                        "pseudo_gold": extract_answer(output).strip(),
                        "history": job["history"],
                        "item_title": job["item_title"],
                    }
                )
                prompt_rows_buffer.append(
                    {
                        "user_id": job["user_id"],
                        "item_id": job["item_id"],
                        "item_title": job["item_title"],
                        "history": job["history"],
                        "prompt_mode": job.get("prompt_mode_label", ""),
                        "selected_user_interest": job.get("user_interest", ""),
                        "item_feature": job.get("item_feature", ""),
                        "has_user_interest": job.get("has_user_interest", 0),
                        "has_item_feature": job.get("has_item_feature", 0),
                        "has_full_context": job.get("has_full_context", 0),
                        "selector_prompt": job.get("selector_prompt", ""),
                        "prompt": job["prompt"],
                    }
                )
            if len(rows_buffer) >= args.batch_size:
                _append_rows_to_csv(out_file, rows_buffer, cols)
                _append_rows_to_csv(prompt_out_file, prompt_rows_buffer, prompt_cols)
                rows_buffer = []
                prompt_rows_buffer = []
            pbar.update(len(batch_jobs))
            stats = get_local_vllm_last_stats()
            if stats:
                pbar.set_postfix_str(
                    f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                    f"out={stats.get('output_tok_s', 0.0):.0f} "
                    f"total={stats.get('total_tok_s', 0.0):.0f} "
                    f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                )
    finally:
        pbar.close()
    if rows_buffer:
        _append_rows_to_csv(out_file, rows_buffer, cols)
    if prompt_rows_buffer:
        _append_rows_to_csv(prompt_out_file, prompt_rows_buffer, prompt_cols)


def generate_pseudo_gold(args):
    os.makedirs(args.output_dir, exist_ok=True)
    meta_item_df = pd.read_csv(args.meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].fillna("").to_dict("index")
    all_item_ids = set(meta_items.keys())

    user_hist: Dict[int, List[int]] = {}
    with open(args.history_file, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            user_id_str, items_str = line.split()
            user_hist[int(user_id_str)] = [int(x) for x in items_str.split(",") if x]
    all_user_ids = set(user_hist.keys())

    user_recommend_items: Dict[int, List[int]] = {}
    with open(args.recommendation_file, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) <= 1:
                continue
            user_id_str = parts[0]
            user_recommend_items[int(user_id_str)] = [int(x) for x in parts[1:] if x]
    print(f"[Recommendation] file={args.recommendation_file}")

    interest_paths = [_prefer_points_interest_path(path) for path in list(args.user_interest_files or [])]
    if args.user_interest_file:
        interest_paths.append(_prefer_points_interest_path(args.user_interest_file))
    interest_paths = [path for path in interest_paths if path]
    feature_paths = list(args.item_feature_files or [])
    if args.item_feature_file:
        feature_paths.append(args.item_feature_file)
    feature_paths = [path for path in feature_paths if path]

    user_interest_map = _load_user_interest_maps(interest_paths, 0) if interest_paths else {}
    item_feature_map = _merge_item_feature_maps(feature_paths, 0) if feature_paths else {}
    print(
        f"[Extra Input] user_interest_files={len(interest_paths)}, user_interest_users={len(user_interest_map)}, "
        f"item_feature_files={len(feature_paths)}, item_feature_items={len(item_feature_map)}"
    )

    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    kept_user_ids = top_ids_by_pct(all_user_ids, args.user_top_pct, activity_map=user_activity, strategy=args.subset_strategy)
    log_user_range(all_user_ids, kept_user_ids, args.user_top_pct, user_activity, args.subset_strategy)
    kept_users_sorted = sorted(kept_user_ids)
    recommended_item_ids = build_recommended_item_ids(
        user_recommend_items,
        kept_user_ids,
        meta_items,
        args.recommended_item_topk,
    )
    log_recommended_item_range(
        user_recommend_items,
        kept_user_ids,
        args.recommended_item_topk,
        recommended_item_ids,
    )

    job_specs, drop_counter = _build_jobs(
        kept_users_sorted,
        user_hist,
        user_recommend_items,
        meta_items,
        user_interest_map,
        item_feature_map,
        args.max_history_items,
        args.recommended_item_topk,
        args.keep_full_history,
    )
    print(f"[Jobs] kept={len(job_specs)}")
    for reason, count in sorted(drop_counter.items()):
        print(f"[Drop Reason] {reason}={count}")
    selector_uses_llm = args.interest_selector in {"llm", "embedding_llm"}
    if is_local_vllm_enabled(args.text_infer_backend) and selector_uses_llm:
        selector_model_path = str(args.selector_vllm_model_path or args.vllm_model_path).strip()
        print(
            f"[Stage] selector runtime: model_path={selector_model_path}, "
            f"batch_size={max(1, int(args.selector_vllm_batch_size or args.vllm_batch_size))}, "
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

    jobs = _finalize_jobs(job_specs, args)
    mode_counter = Counter(job["prompt_mode_label"] for job in jobs)
    print(
        "[Prompt Routing] "
        + ", ".join(
            f"{name}={mode_counter.get(name, 0)}"
            for name in ["history_only", "user_interest", "item_feature", "joint"]
        )
    )
    print(f"[vLLM] model_path={args.vllm_model_path}, batch_size={args.vllm_batch_size}, requests={len(jobs)}")

    out_file = os.path.join(args.output_dir, args.output_file)
    prompt_out_file = os.path.join(args.output_dir, args.prompt_output_file or _default_prompt_output_file(args.output_file))
    if os.path.exists(out_file):
        os.remove(out_file)
    if os.path.exists(prompt_out_file):
        os.remove(prompt_out_file)
    cols = ["user_id", "item_id", "item_title", "history", "pseudo_gold"]
    prompt_cols = [
        "user_id",
        "item_id",
        "item_title",
        "history",
        "prompt_mode",
        "selected_user_interest",
        "item_feature",
        "has_user_interest",
        "has_item_feature",
        "has_full_context",
        "selector_prompt",
        "prompt",
    ]
    if is_local_vllm_enabled(args.text_infer_backend):
        if selector_uses_llm:
            close_local_vllm()
        print(
            f"[Stage] generation runtime: model_path={args.vllm_model_path}, "
            f"batch_size={args.vllm_batch_size}, max_new_tokens={args.vllm_max_new_tokens}"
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
    _run_jobs_vllm(jobs, args, out_file, cols, prompt_out_file, prompt_cols)
    print(f"[Output File] {out_file}")
    print(f"[Prompt File] {prompt_out_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--recommended_item_topk", type=int, default=5)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--output_dir", type=str, default="outputs")
    parser.add_argument("--output_file", type=str, default="pseudo_gold_joint_gen1.csv")
    parser.add_argument("--prompt_output_file", type=str, default="")
    parser.add_argument("--api_port", type=int, default=6013)
    parser.add_argument("--api_model_name", type=str, default="pseudo_gold_teacher")
    parser.add_argument("--text_infer_backend", type=str, default="vllm", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=256)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=160)
    parser.add_argument("--vllm_batch_size", type=int, default=64)
    parser.add_argument("--selector_vllm_model_path", type=str, default="")
    parser.add_argument("--selector_vllm_max_new_tokens", type=int, default=64)
    parser.add_argument("--selector_vllm_batch_size", type=int, default=64)
    parser.add_argument("--prompt_style", type=str, default="specialized", choices=["specialized"])
    parser.add_argument("--user_interest_file", type=str, default="")
    parser.add_argument("--user_interest_files", type=str, nargs="*", default=[])
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", type=str, nargs="*", default=[])
    parser.add_argument(
        "--interest_selector",
        type=str,
        default="embedding_llm",
        choices=["none", "llm", "embedding", "embedding_llm"],
    )
    parser.add_argument("--selected_interest_topk", type=int, default=2)
    parser.add_argument("--embedding_candidate_pool", type=int, default=5)
    parser.add_argument("--selected_interest_min_score", type=float, default=0.0)
    parser.add_argument("--embedding_model_path", type=str, default="BAAI/bge-small-en-v1.5")
    parser.add_argument("--embedding_device", type=str, default="cpu")
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--keep_full_history", action="store_true", default=False)
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt")
    args = parser.parse_args()

    _apply_dataset_paths(args)
    _auto_fill_user_interest_files(args)
    _auto_fill_item_feature_files(args)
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
        generate_pseudo_gold(args)
    finally:
        close_local_vllm()
