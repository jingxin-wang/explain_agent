import glob
import os
import re


def format_user_top_pct_tag(user_top_pct) -> str:
    try:
        text = str(user_top_pct).strip()
        if re.fullmatch(r"\d+", text):
            return f"{text}.0"
        return text
    except Exception:
        return "100.0"


def format_experiment_tag(user_top_pct, recommended_item_topk) -> str:
    try:
        topk_tag = str(int(recommended_item_topk))
    except Exception:
        topk_tag = "10"
    return f"top{topk_tag}"


def _sort_key(path: str, preferred_subdir: str):
    norm = path.replace("\\", "/")
    name = os.path.basename(path)
    nums = [int(x) for x in re.findall(r"(\d+)", name)]
    preferred = 1 if preferred_subdir and f"/{preferred_subdir}/" in norm else 0
    return (preferred, nums[-1] if nums else -1, name)


def pick_latest_csv_recursive(base_dir: str, filename_pattern: str, preferred_subdir: str = "") -> str:
    matches = [
        path
        for path in glob.glob(os.path.join(base_dir, "**", filename_pattern), recursive=True)
        if os.path.isfile(path) and "/tmp/" not in path.replace("\\", "/")
    ]
    if not matches:
        return ""
    matches.sort(key=lambda path: _sort_key(path, preferred_subdir))
    return matches[-1]


def _extract_module3_experiment(path: str, dataset: str):
    norm = path.replace("\\", "/")
    marker = f"/module3/output/{dataset}/"
    idx = norm.find(marker)
    if idx < 0:
        return ("", None, "")
    remainder = norm[idx + len(marker):]
    parts = remainder.split("/")
    if len(parts) < 2:
        return ("", None, "")
    pct_tag = parts[0]
    top_part = parts[1]
    rec_model = parts[2] if len(parts) >= 3 else ""
    m = re.fullmatch(r"top(\d+)", top_part)
    if not m:
        return (pct_tag, None, rec_model)
    return (pct_tag, int(m.group(1)), rec_model)


def _pick_module3_feature_with_reuse(
    base_dir: str,
    dataset: str,
    user_top_pct,
    recommended_item_topk,
    filename_pattern: str,
    rec_model: str = "",
) -> str:
    requested_pct = format_user_top_pct_tag(user_top_pct)
    requested_topk = int(recommended_item_topk)
    requested_model = str(rec_model or "").strip().lower()
    matches = [
        path
        for path in glob.glob(os.path.join(base_dir, "**", filename_pattern), recursive=True)
        if os.path.isfile(path) and "/tmp/" not in path.replace("\\", "/")
    ]
    if not matches:
        return ""

    ranked = []
    for path in matches:
        pct_tag, topk, path_rec_model = _extract_module3_experiment(path, dataset)
        if pct_tag != requested_pct or topk is None:
            continue
        path_model_norm = str(path_rec_model or "").strip().lower()
        model_priority = 0 if (requested_model and path_model_norm == requested_model) else 1
        # priority:
        # 0: exact topk
        # 1: larger topk reusable for smaller requests, prefer the smallest sufficient one
        # 2: smaller topk fallback, prefer the largest available one
        if topk == requested_topk:
            priority = 0
            distance = 0
        elif topk > requested_topk:
            priority = 1
            distance = topk - requested_topk
        else:
            priority = 2
            distance = requested_topk - topk
        ranked.append((model_priority, priority, distance, topk, os.path.basename(path), path))

    if ranked:
        ranked.sort(key=lambda row: (row[0], row[1], row[2], -row[3] if row[1] == 2 else row[3], row[4]))
        return ranked[0][-1]

    preferred = format_experiment_tag(user_top_pct, recommended_item_topk)
    return pick_latest_csv_recursive(base_dir, filename_pattern, preferred)


def module2_review_interest_candidates(base_dir: str, user_top_pct) -> list[str]:
    preferred = format_user_top_pct_tag(user_top_pct)
    return [
        pick_latest_csv_recursive(base_dir, "review_interest_*_points.csv", preferred),
        pick_latest_csv_recursive(base_dir, "review_interest_*.csv", preferred),
    ]


def module3_item_feature_candidates(base_dir: str, user_top_pct, recommended_item_topk, rec_model: str = "") -> list[str]:
    dataset = os.path.basename(os.path.normpath(base_dir))
    return [
        _pick_module3_feature_with_reuse(base_dir, dataset, user_top_pct, recommended_item_topk, "review_feature_*.csv", rec_model=rec_model),
        _pick_module3_feature_with_reuse(base_dir, dataset, user_top_pct, recommended_item_topk, "image_feature_*.csv", rec_model=rec_model),
        _pick_module3_feature_with_reuse(base_dir, dataset, user_top_pct, recommended_item_topk, "text_attribute_feature*.csv", rec_model=rec_model),
    ]


def resolve_module2_output_prefix(path: str, dataset: str, user_top_pct) -> str:
    p = str(path or "").strip()
    if not p:
        return p
    norm = p.replace("\\", "/")
    marker = f"module2/output/{dataset}"
    if marker in norm and f"{marker}/{format_user_top_pct_tag(user_top_pct)}" not in norm:
        return p.replace(marker, f"{marker}/{format_user_top_pct_tag(user_top_pct)}", 1)
    return p


def resolve_module3_output_prefix(path: str, dataset: str, user_top_pct, recommended_item_topk) -> str:
    p = str(path or "").strip()
    if not p:
        return p
    norm = p.replace("\\", "/")
    marker = f"module3/output/{dataset}"
    pct_tag = format_user_top_pct_tag(user_top_pct)
    exp_tag = format_experiment_tag(user_top_pct, recommended_item_topk)
    expected = f"{marker}/{pct_tag}/{exp_tag}"
    if marker in norm and expected not in norm:
        return p.replace(marker, expected, 1)
    return p
