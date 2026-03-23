import argparse
import csv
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
from artifact_locator import module2_review_interest_candidates, module3_item_feature_candidates
from summary_utils import format_item_feature_summary, format_user_preference_summary, polish_explanation_for_lexical
from interest_selector import (
    build_interest_idf,
    extract_interest_entries,
    format_interest_entries,
    select_interest_entries,
    select_interest_entries_embedding,
)

DEFAULT_DATASET = "amazon_industrial_and_scientific"
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))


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
    if args.interest_selector == "none":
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
        return s[:max_chars].rstrip() + " ..."
    return s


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
            entries = extract_interest_entries(row.get("interest", ""))
            if entries:
                grouped_entries.setdefault(uid, []).extend(entries)
                continue
        if "user_interest" in df.columns:
            entries = extract_interest_entries(row.get("user_interest", ""))
            if entries:
                grouped_entries.setdefault(uid, []).extend(entries)
                continue

        review_interest = _clean_user_profile_text(row.get("review_interest", ""))
        if review_interest:
            entries = extract_interest_entries(review_interest)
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
        formatted = format_interest_entries(entries, max_chars)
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
            prev_entries = extract_interest_entries(prev)
            cur_entries = extract_interest_entries(text)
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

    value_col = value_cols[0]
    out = {}
    for _, row in df.iterrows():
        try:
            item_id = int(row["item_id"])
        except Exception:
            continue
        text = str(row.get(value_col, "")).strip()
        if text and text.lower() != "nan":
            out[item_id] = format_item_feature_summary(text, max_chars_per_source=0)
    return out


def _merge_item_feature_maps(paths: List[str], max_chars: int) -> Dict[int, str]:
    merged: Dict[int, List[str]] = {}
    for path in paths:
        single_map = _load_item_feature_map(path, 0)
        for item_id, text in single_map.items():
            merged.setdefault(item_id, [])
            merged[item_id].append(format_item_feature_summary(text, max_chars_per_source=0))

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
            merged_text = "\n".join(cleaned_parts)
            out[item_id] = _clip_text(merged_text, max_chars)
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

    seen = set()
    selected: List[str] = []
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
            "item_feature_for_selection": job.get("item_feature_for_selection", ""),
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
        return {"entries": entries, "prompt": prompt, "fallback_entries": fallback_entries}

    if selector_name == "embedding_llm":
        candidate_topk = max(int(embedding_candidate_pool), int(selector_topk))
        entries = select_interest_entries_embedding(
            user_interest_text,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            embedding_model_path=embedding_model_path,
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


def _build_jobs(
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
    llm_infer_backend: str,
    api_port: int,
    api_model_name: str,
) -> List[Dict]:
    topk = max(1, min(10, int(recommended_item_topk)))
    jobs: List[Dict] = []
    pending_specs: List[Dict] = []
    pending_requests: List[Dict] = []
    user_iter = tqdm(kept_users_sorted, total=len(kept_users_sorted), desc="[Build Jobs]", unit="user")
    for user_id in user_iter:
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

        history_titles = user_hist_no_last_titles[-max_history_items:] if max_history_items > 0 else user_hist_no_last_titles
        history_str = _format_history_titles(history_titles)
        user_interest_full = user_interest_map.get(user_id, "N/A")
        for item_id in candidates:
            if allowed_pairs is not None and (user_id, item_id) not in allowed_pairs:
                continue
            item_title = meta_items[item_id]["title"]
            if not str(item_title or "").strip():
                continue
            item_feature_for_selection = item_feature_map.get(item_id, "")
            if selector_name in {"llm", "embedding_llm"}:
                request = _build_selector_request(
                    user_interest_full,
                    item_title=item_title,
                    item_feature=item_feature_for_selection,
                    history=history_str,
                    selector_name=selector_name,
                    selector_topk=selector_topk,
                    embedding_candidate_pool=embedding_candidate_pool,
                    embedding_model_path=embedding_model_path,
                    selector_min_score=selector_min_score,
                    selector_idf=selector_idf,
                )
                pending_specs.append(
                    {
                        "user_id": user_id,
                        "item_id": item_id,
                        "have_review": (last_item_id is not None) and (item_id == last_item_id),
                        "history": history_str,
                        "item_title": item_title,
                        "user_interest_full": user_interest_full,
                        "item_feature_for_selection": item_feature_for_selection,
                    }
                )
                pending_requests.append(request)
                continue

            user_interest = _select_user_interest_text(
                user_interest_full,
                item_title=item_title,
                item_feature=item_feature_for_selection,
                history=history_str,
                selector_name=selector_name,
                selector_topk=selector_topk,
                embedding_candidate_pool=embedding_candidate_pool,
                embedding_model_path=embedding_model_path,
                selector_min_score=selector_min_score,
                selector_idf=selector_idf,
                max_chars=max_user_interest_chars,
                llm_infer_backend=llm_infer_backend,
                api_port=api_port,
                api_model_name=api_model_name,
            )
            jobs.append({
                "user_id": user_id,
                "item_id": item_id,
                "have_review": (last_item_id is not None) and (item_id == last_item_id),
                "history": history_str,
                "item_title": item_title,
                "user_interest": user_interest,
                "user_interest_full": user_interest_full,
                "item_feature_for_selection": item_feature_for_selection,
                "selector_prompt": "",
                "prompt": render_explain_prompt(
                    "user-interest",
                    args.prompt_type,
                    item_title=item_title,
                    history=history_str,
                    user_interest=user_interest,
                ),
            })

    if pending_requests:
        prompts = [req["prompt"] for req in pending_requests if req is not None]
        raw_outputs: List[str] = []
        if prompts:
            batch_size = max(1, getattr(args, "vllm_batch_size", 64))
            total_batches = (len(prompts) + batch_size - 1) // batch_size
            progress = tqdm(
                range(0, len(prompts), batch_size),
                total=total_batches,
                desc="[Selector] batched",
                unit="batch",
            )
            for start in progress:
                batch_prompts = prompts[start:start + batch_size]
                batch_outputs = call_llm_no_image_batch(
                    batch_prompts,
                    api_port,
                    api_model_name,
                    infer_backend=llm_infer_backend,
                )
                raw_outputs.extend(batch_outputs)
                if is_local_vllm_enabled(llm_infer_backend):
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
            user_interest = spec["user_interest_full"]
            selector_prompt = ""
            if request is not None:
                selector_prompt = request["prompt"]
                raw = raw_outputs[output_idx] if output_idx < len(raw_outputs) else ""
                output_idx += 1
                selected_entries = _parse_llm_selected_numbers(
                    raw, request["entries"], selector_topk
                )
                if not selected_entries:
                    selected_entries = request["fallback_entries"]
                user_interest = format_interest_entries(
                    selected_entries, max_chars=max_user_interest_chars
                ) or spec["user_interest_full"]
            jobs.append({
                "user_id": spec["user_id"],
                "item_id": spec["item_id"],
                "have_review": spec["have_review"],
                "history": spec["history"],
                "item_title": spec["item_title"],
                "user_interest": user_interest,
                "user_interest_full": spec["user_interest_full"],
                "item_feature_for_selection": spec["item_feature_for_selection"],
                "selector_prompt": selector_prompt,
                "prompt": render_explain_prompt(
                    "user-interest",
                    args.prompt_type,
                    item_title=spec["item_title"],
                    history=spec["history"],
                    user_interest=user_interest,
                ),
            })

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
                rows_buffer.append({
                    "user_id": job["user_id"],
                    "item_id": job["item_id"],
                    "explain": extract_answer(explain_raw).strip(),
                    "history": job["history"],
                    "item_title": job["item_title"],
                })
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
    print(f"[Extra Input] user_interest_users={len(user_interest_map)}, user_interest_files={len(interest_paths)}")

    item_feature_paths = list(args.item_feature_files or [])
    if args.item_feature_file:
        item_feature_paths.append(args.item_feature_file)
    item_feature_paths = [path for path in item_feature_paths if path]
    if item_feature_paths:
        item_feature_map = _merge_item_feature_maps(item_feature_paths, args.max_item_feature_chars)
    else:
        item_feature_map = {}
    if args.interest_selector != "none":
        print(
            f"[Selector] mode={args.interest_selector}, topk={args.selected_interest_topk}, "
            f"user_interest_users={len(user_interest_map)}, item_feature_items={len(item_feature_map)}"
        )
    selector_idf = build_interest_idf(user_interest_map.values()) if args.interest_selector != "none" else {}
    allowed_pairs = _load_allowed_pairs(args.allowed_pairs_file)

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
        "user_id", "item_id", "item_title", "history", "user_interest",
        "user_interest_full", "item_feature_for_selection", "selector_prompt", "prompt",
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

        jobs = list(
            _build_jobs(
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
                args.text_infer_backend,
                args.api_port,
                args.api_model_name,
            )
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

    print("\n========== All Done ==========")
    print(f"[Output Dir] {os.path.abspath(output_dir)}")
    print(f"[Total Stats] rows_all={total_rows_all}, llm_calls_all={total_llm_calls_all}")
    print(f"[Note] Each generation has its own files: recommend_explain_gen1..gen{num_generations}.csv and recommend_explain_gen1..gen{num_generations}_prompts.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=str, default=DEFAULT_DATASET)
    parser.add_argument("--user_top_pct", type=float, default=100.0)
    parser.add_argument("--recommended_item_topk", type=int, default=5)
    parser.add_argument("--subset_strategy", type=str, default="hybrid", choices=["range", "spread", "hybrid"])
    parser.add_argument("--batch_size", type=int, default=200)
    parser.add_argument("--num_generations", type=int, default=1)
    parser.add_argument("--output_dir", type=str, default="outputs")
    parser.add_argument("--api_port", type=int, default=6012)
    parser.add_argument("--api_model_name", type=str, default="review_summary_agent")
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
    parser.add_argument("--num_workers", type=int, default=32)
    parser.add_argument("--prompt_type", type=str, default="specialized", choices=["specialized", "controlled"])
    parser.add_argument(
        "--user_interest_file",
        type=str,
        default="",
        help="用户兴趣文件路径；可直接传包含 interest / user_interest / review_interest / history_interest 列的 user_id 级文件。",
    )
    parser.add_argument(
        "--user_interest_files",
        type=str,
        nargs="*",
        default=[],
        help="可选：多个用户兴趣文件路径，会按顺序合并；适合同时传 review_interest 和 interact/history_interest 文件。",
    )
    parser.add_argument("--user_cot_file", type=str, default="", help=argparse.SUPPRESS)
    parser.add_argument("--max_history_items", type=int, default=16)
    parser.add_argument("--keep_full_history", action="store_true", default=True)
    parser.add_argument("--max_user_interest_chars", type=int, default=1024)
    parser.add_argument("--interest_selector", type=str, default="embedding_llm", choices=["none", "llm", "embedding", "embedding_llm"])
    parser.add_argument("--selected_interest_topk", type=int, default=5)
    parser.add_argument("--embedding_candidate_pool", type=int, default=3)
    parser.add_argument("--embedding_model_path", type=str, default="")
    parser.add_argument("--selected_interest_min_score", type=float, default=0.0)
    parser.add_argument("--item_feature_file", type=str, default="")
    parser.add_argument("--item_feature_files", type=str, nargs="*", default=[])
    parser.add_argument("--max_item_feature_chars", type=int, default=1024)
    parser.add_argument("--max_user_cot_chars", type=int, default=None, help=argparse.SUPPRESS)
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
        get_explain(args)
    finally:
        close_local_vllm()
