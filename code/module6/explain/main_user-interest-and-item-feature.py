import argparse
import csv
import glob
import json
import math
import os
import re
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from typing import Dict, Iterable, List

import pandas as pd
from tqdm import tqdm

from call_llm_local import (
    call_llm_no_image,
    call_llm_no_image_batch,
    close_local_vllm,
    configure_local_vllm,
    get_local_vllm_last_stats,
    is_local_vllm_enabled,
    warmup_local_vllm,
)
from explain_prompt_renderer import render_explain_prompt, render_interest_selector_prompt
from artifact_locator import (
    format_experiment_tag,
    module2_review_interest_candidates,
    module3_item_feature_candidates,
)
from interest_selector import (
    build_interest_idf,
    close_hf_embedding_runtime,
    extract_interest_entries,
    format_interest_entries,
    select_interest_entries,
    select_interest_entries_embedding,
)


def _load_allowed_pairs(path: str) -> set[tuple[int, int]] | None:
    if not path:
        return None
    allowed: set[tuple[int, int]] = set()
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                allowed.add((int(row["user_id"]), int(row["item_id"])))
            except Exception:
                continue
    return allowed
from summary_utils import (
    format_item_feature_summary,
    format_user_preference_summary,
    polish_explanation_for_lexical,
)

DEFAULT_DATASET = "amazon_industrial_and_scientific"
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))


def _to_abs_path(path: str) -> str:
    p = str(path or "").strip()
    if not p:
        return p
    if os.path.isabs(p):
        return os.path.normpath(p)
    return os.path.normpath(os.path.join(MODULE_DIR, p))


def _with_dataset_subdir(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.isabs(p):
        return _to_abs_path(p)
    norm = p.replace("\\", "/")
    for root in ("data/", "outputs/", "output/"):
        if norm.startswith(root):
            tail = norm[len(root):]
            if tail == dataset or tail.startswith(dataset + "/"):
                return p
            candidate = f"{root}{dataset}/{tail}"
            if (root == "data/") and os.path.exists(p) and (not os.path.exists(candidate)):
                return _to_abs_path(p)
            return _to_abs_path(candidate)
    return _to_abs_path(p)


def _resolve_external_output_path(path: str, dataset: str) -> str:
    p = str(path or "").strip()
    if (not p) or os.path.exists(p):
        return _to_abs_path(p)
    norm = p.replace("\\", "/")
    if f"/output/{dataset}/" in norm or norm.startswith(f"output/{dataset}/"):
        return _to_abs_path(p)
    if "/output/" in norm:
        return _to_abs_path(p.replace("/output/", f"/output/{dataset}/", 1))
    if norm.startswith("output/"):
        return _to_abs_path(f"output/{dataset}/" + norm[len("output/"):])
    return _to_abs_path(p)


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
            return _to_abs_path(candidate)
    return _to_abs_path(p)


def _auto_fill_user_interest_files(args) -> None:
    if args.user_interest_file or args.user_interest_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module2", "output", args.dataset)
    )
    # Default to the more reliable review-side profile; history-side summaries can
    # still be added explicitly through --user_interest_files when needed.
    candidates = module2_review_interest_candidates(base_dir, args.user_top_pct)
    args.user_interest_files = [path for path in candidates if path]


def _auto_fill_item_feature_files(args) -> None:
    if args.item_feature_file or args.item_feature_files:
        return

    base_dir = os.path.normpath(
        os.path.join(os.path.dirname(__file__), "..", "..", "module3", "output", args.dataset)
    )
    exp_tag = format_experiment_tag(args.user_top_pct, args.recommended_item_topk)
    preferred_dir = os.path.join(base_dir, exp_tag)
    if os.path.isdir(preferred_dir):
        patterns = [
            "review_feature_*.csv",
            "image_feature_*.csv",
            "text_attribute_feature*.csv",
        ]
        all_paths = []
        for pattern in patterns:
            all_paths.extend(
                path for path in glob.glob(os.path.join(preferred_dir, pattern))
                if os.path.isfile(path)
            )
        if all_paths:
            args.item_feature_files = sorted(all_paths)
            return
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
            _resolve_external_output_path(path, args.dataset)
            for path in args.user_interest_files
        ]
    if hasattr(args, "item_feature_file"):
        args.item_feature_file = _resolve_external_output_path(args.item_feature_file, args.dataset)
    if hasattr(args, "item_feature_files") and args.item_feature_files:
        args.item_feature_files = [
            _resolve_external_output_path(path, args.dataset)
            for path in args.item_feature_files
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
        s = "\n\n".join(lines) if lines else s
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
            key=lambda cur_id: (-activity_map.get(cur_id, 0), cur_id)
        )
        for cur_id in ranked_remaining[:keep_n - len(kept)]:
            kept.add(cur_id)
    avg_activity = (sum(activity_map.get(cur_id, 0) for cur_id in kept) / len(kept)) if kept else 0.0
    print(f"[Top Filter] total={n}, keep_pct={pct}%, keep_count={keep_n}, strategy={strategy}, avg_activity={avg_activity:.2f}")
    return kept


def _clip_text(text: str, max_chars: int) -> str:
    s = str(text or "").strip()
    if max_chars > 0 and len(s) > max_chars:
        if max_chars <= 4:
            return s[:max_chars].rstrip()
        return s[:max_chars - 4].rstrip() + " ..."
    return s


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
    if not text:
        return ""
    text = re.sub(
        r"(?im)^\s*(user_interest|review_interest|history_interest|answer|user_cot|cot|explain)\s*:\s*",
        "",
        text,
    ).strip()
    text = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", text).strip()
    return re.sub(r"\s+", " ", text).strip()


def _format_user_profile_text(text: str, max_chars: int) -> str:
    cleaned = _clean_user_profile_text(text)
    if not cleaned:
        return ""
    structured = format_user_preference_summary(cleaned)
    if structured:
        return _clip_text(structured, max_chars)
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
    if not value_cols:
        print(f"[WARN] user_interest_file has no usable text column, skip: {path}")
        return {}

    grouped_entries: Dict[int, List[str]] = {}
    fallback_texts: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            uid = int(row["user_id"])
        except Exception:
            continue
        if "interest" in df.columns:
            entries = _extract_interest_entries(row.get("interest", ""))
            if entries:
                grouped_entries.setdefault(uid, []).extend(entries)
                continue
        if "user_interest" in df.columns:
            entries = _extract_interest_entries(row.get("user_interest", ""))
            if entries:
                grouped_entries.setdefault(uid, []).extend(entries)
                continue

        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        if review_interest:
            entries = _extract_interest_entries(review_interest)
            if entries:
                grouped_entries.setdefault(uid, []).extend(entries)
                continue

        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                formatted = _format_user_profile_text(val, max_chars)
                if formatted:
                    fallback_texts[uid] = formatted
                    break
    out: Dict[int, str] = {}
    for uid, entries in grouped_entries.items():
        formatted = _format_interest_entries(entries, max_chars)
        if formatted:
            out[uid] = formatted
    for uid, text in fallback_texts.items():
        if uid not in out and text:
            out[uid] = text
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
            prev_entries = _extract_interest_entries(prev)
            cur_entries = _extract_interest_entries(text)
            if prev_entries or cur_entries:
                merged[uid] = text or prev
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

    out: Dict[int, str] = {}
    for _, row in df.iterrows():
        try:
            iid = int(row["item_id"])
        except Exception:
            continue
        text = ""
        for col in value_cols:
            val = str(row.get(col, "")).strip()
            if val and val.lower() != "nan":
                text = val
                break
        if text:
            out[iid] = format_item_feature_summary(text)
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
    merged: Dict[int, List[str]] = {}
    for path in paths:
        source = _feature_source_name(path)
        single_map = _load_item_feature_map(path, 0)
        for item_id, text in single_map.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(
                f"{_feature_source_label(source)} feature: {format_item_feature_summary(text)}"
            )
    out: Dict[int, str] = {}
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


def _build_llm_interest_selector_prompt(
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
    llm_infer_backend: str,
    api_port: int,
    api_model_name: str,
) -> str:
    if selector_name == "none":
        return user_interest_text

    if selector_name == "llm":
        entries = extract_interest_entries(user_interest_text)
        if not entries:
            return user_interest_text
        prompt = _build_llm_interest_selector_prompt(
            entries,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            topk=selector_topk,
        )
        try:
            raw = call_llm_no_image(
                prompt,
                api_port,
                api_model_name,
                infer_backend=llm_infer_backend,
            )
            selected_entries = _parse_llm_selected_numbers(raw, entries, selector_topk)
            if not selected_entries:
                selected_entries = select_interest_entries(
                    user_interest_text,
                    item_title=item_title,
                    item_feature=item_feature,
                    history=history,
                    idf_map=selector_idf,
                    topk=selector_topk,
                    min_score=selector_min_score,
                )
            selected_text = format_interest_entries(selected_entries, max_chars=max_chars)
            return selected_text or user_interest_text
        except Exception:
            pass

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
            return user_interest_text
        prompt = _build_llm_interest_selector_prompt(
            entries,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            topk=selector_topk,
        )
        try:
            raw = call_llm_no_image(
                prompt,
                api_port,
                api_model_name,
                infer_backend=llm_infer_backend,
            )
            selected_entries = _parse_llm_selected_numbers(raw, entries, selector_topk)
            if selected_entries:
                selected_text = format_interest_entries(selected_entries, max_chars=max_chars)
                return selected_text or user_interest_text
        except Exception:
            pass
        fallback_text = format_interest_entries(entries[: max(1, int(selector_topk))], max_chars=max_chars)
        return fallback_text or user_interest_text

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
        selected_text = format_interest_entries(selected_entries, max_chars=max_chars)
        return selected_text or user_interest_text

    selected_entries = select_interest_entries(
        user_interest_text,
        item_title=item_title,
        item_feature=item_feature,
        history=history,
        idf_map=selector_idf,
        topk=selector_topk,
        min_score=selector_min_score,
    )
    selected_text = format_interest_entries(selected_entries, max_chars=max_chars)
    return selected_text or user_interest_text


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
        return {
            "entries": entries,
            "prompt": prompt,
            "fallback_entries": fallback_entries,
        }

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


def _load_recommendation_map(path: str) -> Dict[int, List[int]]:
    out: Dict[int, List[int]] = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            parts = str(line).strip().split()
            if len(parts) <= 1:
                continue
            try:
                user_id = int(parts[0])
            except Exception:
                continue
            items: List[int] = []
            for token in parts[1:]:
                try:
                    items.append(int(token))
                except Exception:
                    continue
            if items:
                out[user_id] = items
    return out


def _append_rows_to_csv(csv_path: str, rows: List[Dict], header_cols: List[str]):
    if not rows:
        return
    df = pd.DataFrame(rows, columns=header_cols)
    need_header = (not os.path.exists(csv_path)) or (os.path.getsize(csv_path) == 0)
    df.to_csv(csv_path, index=False, mode="a", header=need_header, encoding="utf-8")


def _write_prompt_dump(csv_path: str, jobs: List[Dict], header_cols: List[str]):
    rows = []
    for job in jobs:
        rows.append({
            "user_id": job["user_id"],
            "item_id": job["item_id"],
            "item_title": job["item_title"],
            "history": job["history"],
            "user_interest": job["user_interest"],
            "user_interest_full": job.get("user_interest_full", ""),
            "item_feature": job["item_feature"],
            "selector_prompt": job.get("selector_prompt", ""),
            "prompt": job["prompt"],
        })
    df = pd.DataFrame(rows, columns=header_cols)
    df.to_csv(csv_path, index=False, encoding="utf-8")


def _format_history_titles(titles: List[str]) -> str:
    cleaned = [str(title or "").strip() for title in titles if str(title or "").strip()]
    if not cleaned:
        return "N/A"
    return "\n".join(f"{idx}. {title}" for idx, title in enumerate(cleaned, start=1))


def _build_job_specs(
    kept_users_sorted: List[int],
    user_hist: Dict[int, List[int]],
    user_recommend_items: Dict[int, List[int]],
    meta_items: Dict[int, Dict],
    user_interest_map: Dict[int, str],
    item_feature_map: Dict[int, str],
    allowed_pairs: set[tuple[int, int]] | None,
    selector_name: str,
    selector_topk: int,
    embedding_candidate_pool: int,
    embedding_model_path: str,
    selector_min_score: float,
    selector_idf: Dict[str, float],
    max_user_interest_chars: int,
    max_history_items: int,
    recommended_item_topk: int,
    keep_full_history: bool,
) -> Iterable[Dict]:
    topk = max(1, min(10, int(recommended_item_topk)))
    for user_id in kept_users_sorted:
        items = user_hist.get(user_id, [])
        if not items:
            continue

        user_hist_no_last = items if keep_full_history else items[:-1]
        last_item_id = items[-1] if items else None

        user_hist_no_last_titles = [
            meta_items[x]["title"]
            for x in user_hist_no_last
            if x in meta_items
        ]

        rec_list = user_recommend_items.get(user_id, [])
        candidates = [it for it in rec_list if it in meta_items]
        if not candidates:
            continue

        if max_history_items > 0:
            history_titles = user_hist_no_last_titles[-max_history_items:]
        else:
            history_titles = user_hist_no_last_titles
        history_str = _format_history_titles(history_titles)
        for item_id in candidates:
            if allowed_pairs is not None and (user_id, item_id) not in allowed_pairs:
                continue
            item_title = meta_items[item_id]["title"]
            if not str(item_title or "").strip():
                continue
            user_interest_full = user_interest_map.get(user_id, "N/A")
            item_feature = item_feature_map.get(item_id, "N/A")
            yield {
                "user_id": user_id,
                "item_id": item_id,
                "have_review": (last_item_id is not None) and (item_id == last_item_id),
                "history": history_str,
                "item_title": item_title,
                "user_interest_full": user_interest_full,
                "item_feature": item_feature,
            }


def _apply_selector_and_build_jobs(
    job_specs: List[Dict],
    args,
    selector_idf: Dict[str, float],
    gen_idx: int,
    selector_requests_override: List[Dict | None] | None = None,
) -> List[Dict]:
    selector_name = str(args.interest_selector or "none")
    jobs: List[Dict] = []

    if selector_name not in {"llm", "embedding_llm"}:
        for spec in job_specs:
            user_interest = _select_user_interest_text(
                spec["user_interest_full"],
                item_title=spec["item_title"],
                item_feature=spec["item_feature"],
                history=spec["history"],
                selector_name=selector_name,
                selector_topk=args.selected_interest_topk,
                embedding_candidate_pool=args.embedding_candidate_pool,
                embedding_model_path=args.embedding_model_path,
                embedding_device=args.embedding_device,
                selector_min_score=args.selected_interest_min_score,
                selector_idf=selector_idf,
                max_chars=args.max_user_interest_chars,
                llm_infer_backend=args.text_infer_backend,
                api_port=args.api_port,
                api_model_name=args.api_model_name,
            )
            prompt = render_explain_prompt(
                "user-interest-and-item-feature",
                args.prompt_type,
                item_title=spec["item_title"],
                history=spec["history"],
                user_interest=user_interest,
                item_feature=spec["item_feature"],
            )
            jobs.append({**spec, "user_interest": user_interest, "selector_prompt": "", "prompt": prompt})
        return jobs

    selector_requests = []
    selector_specs = []
    selector_pbar = None
    try:
        if selector_requests_override is None:
            for spec in job_specs:
                request = _build_selector_request(
                    spec["user_interest_full"],
                    item_title=spec["item_title"],
                    item_feature=spec["item_feature"],
                    history=spec["history"],
                    selector_name=selector_name,
                    selector_topk=args.selected_interest_topk,
                    embedding_candidate_pool=args.embedding_candidate_pool,
                    embedding_model_path=args.embedding_model_path,
                    embedding_device=args.embedding_device,
                    selector_min_score=args.selected_interest_min_score,
                    selector_idf=selector_idf,
                )
                selector_requests.append(request)
                selector_specs.append(spec)
        else:
            selector_requests = list(selector_requests_override)
            selector_specs = list(job_specs)

        prompts = [req["prompt"] for req in selector_requests if req is not None]
        selector_total = len(prompts)
        selector_pbar = tqdm(
            total=selector_total,
            desc=f"[Selector] {selector_name} {gen_idx}/{args.num_generations}",
        )
        raw_outputs: List[str] = []
        if prompts:
            selector_batch_size = max(1, int(args.selector_vllm_batch_size or args.vllm_batch_size))
            for start in range(0, len(prompts), selector_batch_size):
                batch_prompts = prompts[start:start + selector_batch_size]
                batch_outputs = call_llm_no_image_batch(
                    batch_prompts,
                    args.api_port,
                    args.api_model_name,
                    infer_backend=args.text_infer_backend,
                )
                raw_outputs.extend(batch_outputs)
                selector_pbar.update(len(batch_prompts))
                stats = get_local_vllm_last_stats()
                if stats:
                    selector_pbar.set_postfix_str(
                        f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                        f"out={stats.get('output_tok_s', 0.0):.0f} "
                        f"total={stats.get('total_tok_s', 0.0):.0f} "
                        f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                    )

        output_idx = 0
        for spec, request in zip(selector_specs, selector_requests):
            if request is None:
                user_interest = spec["user_interest_full"]
            else:
                raw = raw_outputs[output_idx] if output_idx < len(raw_outputs) else ""
                output_idx += 1
                selected_entries = _parse_llm_selected_numbers(raw, request["entries"], args.selected_interest_topk)
                if not selected_entries:
                    selected_entries = request["fallback_entries"]
                user_interest = format_interest_entries(selected_entries, max_chars=args.max_user_interest_chars) or spec["user_interest_full"]
            prompt = render_explain_prompt(
                "user-interest-and-item-feature",
                args.prompt_type,
                item_title=spec["item_title"],
                history=spec["history"],
                user_interest=user_interest,
                item_feature=spec["item_feature"],
            )
            jobs.append({
                **spec,
                "user_interest": user_interest,
                "selector_prompt": request["prompt"] if request is not None else "",
                "prompt": prompt,
            })
    finally:
        if selector_pbar is not None:
            selector_pbar.close()
    return jobs


def _run_one_job(job: Dict, api_port: int, api_model_name: str):
    explain_raw = call_llm_no_image(job["prompt"], api_port, api_model_name)
    answer_text = extract_answer(explain_raw).strip()
    return {
        "user_id": job["user_id"],
        "item_id": job["item_id"],
        "explain": str(answer_text).strip(),
        "history": job["history"],
        "item_title": job["item_title"],
    }


def _run_jobs_vllm(jobs: List[Dict], args, out_file: str, cols: List[str], gen_idx: int):
    rows_buffer: List[Dict] = []
    rows_this_gen = 0
    failed_this_gen = 0
    pbar = tqdm(total=len(jobs), desc=f"Gen {gen_idx}/{args.num_generations}")
    try:
        for start in range(0, len(jobs), max(1, args.vllm_batch_size)):
            batch_jobs = jobs[start:start + max(1, args.vllm_batch_size)]
            prompts = [job["prompt"] for job in batch_jobs]
            try:
                outputs = call_llm_no_image_batch(
                    prompts,
                    args.api_port,
                    args.api_model_name,
                    infer_backend=args.text_infer_backend,
                )
            except Exception as exc:
                failed_this_gen += len(batch_jobs)
                tqdm.write(f"[WARN] Gen {gen_idx} batch failed: {exc}")
                pbar.update(len(batch_jobs))
                continue
            for job, explain_raw in zip(batch_jobs, outputs):
                row = {
                    "user_id": job["user_id"],
                    "item_id": job["item_id"],
                    "explain": extract_answer(explain_raw).strip(),
                    "history": job["history"],
                    "item_title": job["item_title"],
                }
                rows_buffer.append(row)
                rows_this_gen += 1
            if len(rows_buffer) >= args.batch_size:
                _append_rows_to_csv(out_file, rows_buffer, cols)
                rows_buffer = []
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
    return rows_this_gen, rows_this_gen, failed_this_gen


def get_explain(args):
    output_dir = args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    batch_size = args.batch_size
    num_generations = max(1, int(args.num_generations))
    num_workers = max(1, int(args.num_workers))
    max_inflight = max(num_workers * 4, num_workers)

    meta_item_file = args.meta_item_file
    history_file = args.history_file
    recommendation_file = args.recommendation_file

    meta_item_df = pd.read_csv(meta_item_file)
    meta_items = meta_item_df.set_index("item_id")[["title"]].fillna("").to_dict("index")
    user_hist: Dict[int, List[int]] = {}
    with open(history_file, "r", encoding="utf-8") as f:
        next(f)
        for line in f:
            user_id_str, items_str = line.split()
            items = [int(x) for x in items_str.split(",") if x]
            user_hist[int(user_id_str)] = items
    all_user_ids = set(user_hist.keys())

    user_recommend_items = _load_recommendation_map(recommendation_file)

    interest_paths = list(args.user_interest_files or [])
    if args.user_interest_file:
        interest_paths.append(args.user_interest_file)
    interest_paths = [path for path in interest_paths if path]
    if interest_paths:
        user_interest_map = _load_user_interest_maps(interest_paths, args.max_user_interest_chars)
    else:
        user_interest_map = {}
    feature_paths = list(args.item_feature_files or [])
    if args.item_feature_file:
        feature_paths.append(args.item_feature_file)
    feature_paths = [path for path in feature_paths if path]
    if feature_paths:
        item_feature_map = _merge_item_feature_maps(feature_paths, args.max_item_feature_chars)
    else:
        item_feature_map = {}
    if args.interest_selector != "none":
        print(
            f"[Selector] mode={args.interest_selector}, topk={args.selected_interest_topk}, "
            f"user_interest_users={len(user_interest_map)}, item_feature_items={len(item_feature_map)}"
        )
    selector_idf = build_interest_idf(user_interest_map.values()) if args.interest_selector != "none" else {}
    allowed_pairs = _load_allowed_pairs(args.allowed_pairs_file)
    print(
        f"[Extra Input] user_interest_users={len(user_interest_map)}, user_interest_files={len(interest_paths)}, "
        f"item_feature_items={len(item_feature_map)}, item_feature_files={len(feature_paths)}"
    )

    user_activity = {user_id: len(items) for user_id, items in user_hist.items()}
    print("[Top Filter] users:", end=" ")
    kept_user_ids = top_ids_by_pct(all_user_ids, args.user_top_pct, activity_map=user_activity, strategy=args.subset_strategy)
    print(f"[Top Filter] items: explanation pipeline keeps all recommended items; usable_item_count={len(meta_items)}")
    kept_users_sorted = sorted(kept_user_ids)

    request_count = 0
    topk = max(1, min(10, int(args.recommended_item_topk)))
    for user_id in kept_users_sorted:
        rec_list = user_recommend_items.get(user_id, [])
        request_count += sum(1 for it in rec_list if it in meta_items)

    cols = ["user_id", "item_id", "item_title", "history", "explain"]
    prompt_cols = [
        "user_id",
        "item_id",
        "item_title",
        "history",
        "user_interest",
        "user_interest_full",
        "item_feature",
        "selector_prompt",
        "prompt",
    ]
    if is_local_vllm_enabled(args.text_infer_backend):
        print(
            f"[vLLM] model_path={args.vllm_model_path}, batch_size={args.vllm_batch_size}, "
            f"requests_per_gen={request_count}"
        )
    else:
        print(
            f"[API] base_url=http://127.0.0.1:{args.api_port}/v1, "
            f"model={args.api_model_name}, num_workers={num_workers}, requests_per_gen={request_count}"
        )

    total_rows_all = 0
    total_llm_calls_all = 0

    for gen_idx in range(1, num_generations + 1):
        out_file = os.path.join(output_dir, f"recommend_explain_gen{gen_idx}.csv")
        prompt_file = os.path.join(output_dir, f"recommend_explain_gen{gen_idx}_prompts.csv")
        if os.path.exists(out_file):
            os.remove(out_file)
        if os.path.exists(prompt_file):
            os.remove(prompt_file)

        rows_buffer: List[Dict] = []
        rows_this_gen = 0
        llm_calls_this_gen = 0
        failed_this_gen = 0

        job_specs = list(
            _build_job_specs(
            kept_users_sorted,
            user_hist,
            user_recommend_items,
            meta_items,
            user_interest_map,
            item_feature_map,
            allowed_pairs,
            args.interest_selector,
            args.selected_interest_topk,
            args.embedding_candidate_pool,
            args.embedding_model_path,
            args.selected_interest_min_score,
            selector_idf,
            args.max_user_interest_chars,
            args.max_history_items,
            args.recommended_item_topk,
            args.keep_full_history,
        ))
        selector_uses_llm = args.interest_selector in {"llm", "embedding_llm"}
        selector_requests_override = None

        if args.interest_selector == "embedding_llm":
            print(
                f"[Stage] embedding runtime: model_path={args.embedding_model_path or 'sparse-fallback'}, "
                f"device={args.embedding_device}, candidate_pool={args.embedding_candidate_pool}"
            )
            selector_requests_override = []
            try:
                for spec in job_specs:
                    request = _build_selector_request(
                        spec["user_interest_full"],
                        item_title=spec["item_title"],
                        item_feature=spec["item_feature"],
                        history=spec["history"],
                        selector_name=args.interest_selector,
                        selector_topk=args.selected_interest_topk,
                        embedding_candidate_pool=args.embedding_candidate_pool,
                        embedding_model_path=args.embedding_model_path,
                        embedding_device=args.embedding_device,
                        selector_min_score=args.selected_interest_min_score,
                        selector_idf=selector_idf,
                    )
                    selector_requests_override.append(request)
            finally:
                close_hf_embedding_runtime(args.embedding_model_path, args.embedding_device)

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

        jobs = _apply_selector_and_build_jobs(
            job_specs,
            args,
            selector_idf,
            gen_idx,
            selector_requests_override=selector_requests_override,
        )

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
        _write_prompt_dump(prompt_file, jobs, prompt_cols)

        if is_local_vllm_enabled(args.text_infer_backend):
            rows_this_gen, llm_calls_this_gen, failed_this_gen = _run_jobs_vllm(
                jobs, args, out_file, cols, gen_idx
            )
        else:
            jobs_iter = iter(jobs)
            with ThreadPoolExecutor(max_workers=num_workers) as executor:
                pending = set()
                for _ in range(max_inflight):
                    try:
                        job = next(jobs_iter)
                    except StopIteration:
                        break
                    pending.add(executor.submit(_run_one_job, job, args.api_port, args.api_model_name))

                pbar = tqdm(total=request_count, desc=f"Gen {gen_idx}/{num_generations}")
                while pending:
                    done, pending = wait(pending, return_when=FIRST_COMPLETED)
                    for fut in done:
                        try:
                            row = fut.result()
                            rows_buffer.append(row)
                            rows_this_gen += 1
                            llm_calls_this_gen += 1
                            if len(rows_buffer) >= batch_size:
                                _append_rows_to_csv(out_file, rows_buffer, cols)
                                rows_buffer = []
                        except Exception as e:
                            failed_this_gen += 1
                            print(f"[WARN] Gen {gen_idx} request failed: {e}")
                        finally:
                            pbar.update(1)

                        try:
                            job = next(jobs_iter)
                            pending.add(executor.submit(_run_one_job, job, args.api_port, args.api_model_name))
                        except StopIteration:
                            pass
                pbar.close()

            if rows_buffer:
                _append_rows_to_csv(out_file, rows_buffer, cols)

        total_rows_all += rows_this_gen
        total_llm_calls_all += llm_calls_this_gen

        print("\n========== Generation Done ==========")
        print(f"[Gen] {gen_idx}/{num_generations}")
        print(f"[Output File] {out_file}")
        print(f"[Prompt File] {prompt_file}")
        print(f"[Stats] rows={rows_this_gen}, llm_calls={llm_calls_this_gen}, failed={failed_this_gen}")

        if is_local_vllm_enabled(args.text_infer_backend):
            close_local_vllm()

    print("\n========== All Done ==========")
    print(f"[Output Dir] {os.path.abspath(output_dir)}")
    print(f"[Total Stats] rows_all={total_rows_all}, llm_calls_all={total_llm_calls_all}")
    print(f"[Note] Each generation has its own files: recommend_explain_gen1..gen{num_generations}.csv and recommend_explain_gen1..gen{num_generations}_prompts.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)

    parser.add_argument(
        "--user_top_pct",
        type=float,
        default=100.0,
        help="仅保留用户 ID 升序前 X%% 的用户（默认 100 表示不过滤）",
    )
    parser.add_argument("--recommended_item_topk", type=int, default=5)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument(
        "--batch_size",
        type=int,
        default=200,
        help="多少行追加写入一次 CSV（避免内存过大）",
    )
    parser.add_argument(
        "--num_generations",
        type=int,
        default=1,
        help="生成独立解释文件的次数（稳定性评估用）",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="outputs",
        help="输出目录（默认 outputs）",
    )
    parser.add_argument(
        "--api_port",
        type=int,
        default=6013,
        help="vLLM OpenAI API 端口",
    )
    parser.add_argument(
        "--api_model_name",
        type=str,
        default="review_summary_agent",
        help="请求时使用的 model 名称（需与 served-model-name 一致）",
    )
    parser.add_argument("--text_infer_backend", type=str, default="api", choices=["api", "vllm"])
    parser.add_argument("--vllm_model_path", type=str, default="")
    parser.add_argument("--vllm_tensor_parallel_size", type=int, default=1)
    parser.add_argument("--vllm_gpu_memory_utilization", type=float, default=0.85)
    parser.add_argument("--vllm_max_model_len", type=int, default=4096)
    parser.add_argument("--vllm_max_num_seqs", type=int, default=256)
    parser.add_argument("--vllm_dtype", type=str, default="auto")
    parser.add_argument("--vllm_max_new_tokens", type=int, default=128)
    parser.add_argument("--vllm_batch_size", type=int, default=64)
    parser.add_argument("--selector_vllm_model_path", type=str, default="")
    parser.add_argument("--selector_vllm_max_new_tokens", type=int, default=64)
    parser.add_argument("--selector_vllm_batch_size", type=int, default=64)
    parser.add_argument(
        "--num_workers",
        type=int,
        default=32,
        help="并发请求线程数",
    )
    parser.add_argument(
        "--user_interest_file",
        type=str,
        default="",
        help="可选：module2 产出的用户兴趣文件路径（包含 user_id 和 interest / user_interest / review_interest / history_interest 列）",
    )
    parser.add_argument(
        "--user_interest_files",
        type=str,
        nargs="*",
        default=[],
        help="可选：多个用户兴趣文件路径，会按顺序合并；适合同时传 review_interest 和 interact/history_interest 文件。",
    )
    parser.add_argument("--prompt_type", type=str, default="specialized", choices=["specialized", "controlled"])
    parser.add_argument("--user_cot_file", type=str, default="", help=argparse.SUPPRESS)
    parser.add_argument(
        "--item_feature_file",
        type=str,
        default="",
        help="可选：module3 产出的 item feature 文件路径（包含 item_id 和 feature 列）",
    )
    parser.add_argument(
        "--item_feature_files",
        type=str,
        nargs="*",
        default=[],
        help="可选：多个 module3 item feature 文件路径，会按来源拼接后共同注入",
    )
    parser.add_argument(
        "--max_history_items",
        type=int,
        default=16,
        help="历史交互标题最多保留多少条（默认 16，避免 prompt 过长）",
    )
    parser.add_argument("--keep_full_history", action="store_true", default=True)
    parser.add_argument(
        "--max_user_interest_chars",
        type=int,
        default=1024,
        help="每个 user interest 截断长度（字符数）",
    )
    parser.add_argument("--interest_selector", type=str, default="embedding_llm", choices=["none", "llm", "embedding", "embedding_llm"])
    parser.add_argument("--selected_interest_topk", type=int, default=5)
    parser.add_argument("--embedding_candidate_pool", type=int, default=3)
    parser.add_argument("--embedding_model_path", type=str, default="")
    parser.add_argument("--embedding_device", type=str, default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--selected_interest_min_score", type=float, default=0.0)
    parser.add_argument("--max_user_cot_chars", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--max_item_feature_chars",
        type=int,
        default=1024,
        help="每个 item feature 截断长度（字符数）",
    )
    parser.add_argument("--meta_item_file", type=str, default="data/meta_item.csv")
    parser.add_argument("--history_file", type=str, default="data/history.csv")
    parser.add_argument("--recommendation_file", type=str, default="data/amazon_industrial_and_scientific_top10.txt",
                        help="每行一个用户及其推荐物品列表，兼容 tab 或空格分隔")
    parser.add_argument("--allowed_pairs_file", type=str, default="")

    args = parser.parse_args()
    if (not args.user_interest_file) and args.user_cot_file:
        args.user_interest_file = args.user_cot_file
    if args.max_user_cot_chars is not None:
        args.max_user_interest_chars = args.max_user_cot_chars
    _apply_dataset_paths(args)
    _auto_fill_user_interest_files(args)
    _auto_fill_item_feature_files(args)
    try:
        get_explain(args)
    finally:
        close_local_vllm()
