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
    return f"{format_user_top_pct_tag(user_top_pct)}+top{topk_tag}"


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


def module2_review_interest_candidates(base_dir: str, user_top_pct) -> list[str]:
    preferred = format_user_top_pct_tag(user_top_pct)
    return [
        pick_latest_csv_recursive(base_dir, "review_interest_*_points.csv", preferred),
        pick_latest_csv_recursive(base_dir, "review_interest_*.csv", preferred),
    ]


def module3_item_feature_candidates(base_dir: str, user_top_pct, recommended_item_topk) -> list[str]:
    preferred = format_experiment_tag(user_top_pct, recommended_item_topk)
    return [
        pick_latest_csv_recursive(base_dir, "review_feature_*.csv", preferred),
        pick_latest_csv_recursive(base_dir, "image_feature_*.csv", preferred),
        pick_latest_csv_recursive(base_dir, "text_attribute_feature*.csv", preferred),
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
    exp_tag = format_experiment_tag(user_top_pct, recommended_item_topk)
    if marker in norm and f"{marker}/{exp_tag}" not in norm:
        return p.replace(marker, f"{marker}/{exp_tag}", 1)
    return p
