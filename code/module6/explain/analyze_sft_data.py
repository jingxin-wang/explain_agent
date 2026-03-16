import json
import os
from typing import Dict, List


def _dataset_slug(dataset: str) -> str:
    return str(dataset or "").strip().lower()


def _format_user_top_pct(value: str) -> str:
    text = str(value or "").strip()
    if text.isdigit():
        return f"{text}.0"
    return text


def _load_json_rows(path: str) -> List[Dict]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else []


def _read_count(path: str) -> int:
    return len(_load_json_rows(path))


def _pct(part: int, total: int) -> str:
    if total <= 0:
        return "0.00%"
    return f"{part / total:.2%}"


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Movies_and_TV")
    user_top_pct = _format_user_top_pct(os.environ.get("USER_TOP_PCT", "1"))
    recommended_item_topk = os.environ.get("RECOMMENDED_ITEM_TOPK", "2")
    output_root = os.environ.get(
        "SFT_OUTPUT_DIR",
        os.path.join(script_dir, "..", "LLaMA-Factory", "data", dataset),
    )

    exp_tag = f"{user_top_pct}+top{recommended_item_topk}"
    output_dir = os.path.normpath(output_root)
    if exp_tag not in output_dir.replace("\\", "/").split("/"):
        output_dir = os.path.join(output_dir, exp_tag)

    slug = _dataset_slug(dataset)
    file_map = {
        "history_only": os.path.join(output_dir, f"explain_history_only_{slug}.json"),
        "user_interest": os.path.join(output_dir, f"explain_user_interest_{slug}.json"),
        "item_feature": os.path.join(output_dir, f"explain_item_feature_{slug}.json"),
        "joint": os.path.join(output_dir, f"explain_user_interest_and_item_feature_{slug}.json"),
    }

    counts = {name: _read_count(path) for name, path in file_map.items()}
    total = counts["history_only"]
    analysis_dir = os.path.join(output_dir, "analysis")
    os.makedirs(analysis_dir, exist_ok=True)

    lines = [
        "# SFT Data Analysis",
        "",
        f"- dataset: `{dataset}`",
        f"- tag: `{exp_tag}`",
        f"- output_dir: `{output_dir}`",
        "",
        "## Count Summary",
        "",
        "| type | samples | ratio vs history_only | file |",
        "| --- | ---: | ---: | --- |",
    ]

    for name in ["history_only", "user_interest", "item_feature", "joint"]:
        lines.append(
            f"| {name} | {counts[name]} | {_pct(counts[name], total)} | `{os.path.relpath(file_map[name], start=output_dir)}` |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            f"- `history_only`: {counts['history_only']} samples. This is the full candidate set with no user-interest/item-feature filtering.",
            f"- `user_interest`: {counts['user_interest']} samples. These keep only cases with usable user-interest evidence.",
            f"- `item_feature`: {counts['item_feature']} samples. These keep only cases with usable item-feature evidence.",
            f"- `joint`: {counts['joint']} samples. These keep only cases where both user-interest and item-feature evidence are available.",
        ]
    )

    readme_path = os.path.join(analysis_dir, "README.md")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[sft-analysis] history_only={counts['history_only']}")
    print(f"[sft-analysis] user_interest={counts['user_interest']}")
    print(f"[sft-analysis] item_feature={counts['item_feature']}")
    print(f"[sft-analysis] joint={counts['joint']}")
    print(f"[sft-analysis] analysis saved to {readme_path}")


if __name__ == "__main__":
    main()
