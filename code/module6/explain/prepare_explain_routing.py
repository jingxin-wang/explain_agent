import csv
import os


_ORDER = ["history_only", "user_interest", "item_feature", "joint"]
_ALIASES = {
    "history_only": "history_only",
    "history-only": "history_only",
    "user_interest": "user_interest",
    "user-interest": "user_interest",
    "item_feature": "item_feature",
    "item-feature": "item_feature",
    "joint": "joint",
    "user_interest_and_item_feature": "joint",
    "user-interest-and-item-feature": "joint",
}


def _format_user_top_pct(value: str) -> str:
    text = str(value or "").strip()
    if text.isdigit():
        return f"{text}.0"
    return text


def _normalize_mode(value: str) -> str:
    return _ALIASES.get(str(value or "").strip().lower(), "")


def _has_usable_text(value: str) -> bool:
    text = str(value or "").strip()
    if not text:
        return False
    return text.upper() != "N/A"


def _count_interest_entries(value: str) -> int:
    text = str(value or "").strip()
    if not _has_usable_text(text):
        return 0
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    numbered = [line for line in lines if line[:2].isdigit() is False and line[:1].isdigit()]
    if numbered:
        return len(numbered)
    return len(lines)


def _resolve_routing_mode(
    prompt_mode: str,
    *,
    selected_user_interest: str,
    item_feature: str,
    min_joint_interest_chars: int,
    min_joint_interest_entries: int,
) -> str:
    normalized_mode = _normalize_mode(prompt_mode)
    has_user_interest = _has_usable_text(selected_user_interest)
    has_item_feature = _has_usable_text(item_feature)

    if not has_user_interest and not has_item_feature:
        return "history_only"
    if not has_user_interest:
        return "item_feature" if has_item_feature else "history_only"
    if not has_item_feature:
        return "user_interest"

    # Be conservative before sending a sample to the joint model.
    # Short or single-point user interests often lead to item-description-heavy explanations.
    user_interest_text = str(selected_user_interest or "").strip()
    interest_chars = len(user_interest_text)
    interest_entries = _count_interest_entries(user_interest_text)
    strong_user_interest = (
        interest_chars >= max(1, int(min_joint_interest_chars))
        or interest_entries >= max(1, int(min_joint_interest_entries))
    )

    if normalized_mode == "joint" and not strong_user_interest:
        return "item_feature"
    if normalized_mode == "user_interest" and not strong_user_interest:
        return "history_only"
    if strong_user_interest:
        return "joint"
    return "item_feature"


def main() -> None:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dataset = os.environ.get("DATASET", "Video_Games")
    rec_model = os.environ.get("REC_MODEL", "sasrec")
    user_top_pct = _format_user_top_pct(os.environ.get("USER_TOP_PCT", "1"))
    recommended_item_topk = os.environ.get("RECOMMENDED_ITEM_TOPK", "2")
    tag = os.environ.get("TAG", f"top{recommended_item_topk}")
    gold_prompt_file = os.environ.get(
        "GOLD_PROMPT_FILE",
        os.path.join(script_dir, "outputs", dataset, user_top_pct, tag, rec_model, "pseudo-gold", "pseudo_gold_joint_gen_prompts.csv"),
    )
    routing_dir = os.environ.get(
        "ROUTING_OUTPUT_DIR",
        os.path.join(script_dir, "outputs", dataset, user_top_pct, tag, rec_model, "ours", "routing"),
    )
    min_joint_interest_chars = int(os.environ.get("ROUTING_MIN_JOINT_INTEREST_CHARS", "80"))
    min_joint_interest_entries = int(os.environ.get("ROUTING_MIN_JOINT_INTEREST_ENTRIES", "2"))

    if not os.path.exists(gold_prompt_file):
        raise FileNotFoundError(f"gold prompt file not found: {gold_prompt_file}")

    os.makedirs(routing_dir, exist_ok=True)
    rows = {name: [] for name in _ORDER}

    with open(gold_prompt_file, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            mode = _resolve_routing_mode(
                row.get("prompt_mode", ""),
                selected_user_interest=row.get("selected_user_interest", ""),
                item_feature=row.get("item_feature", ""),
                min_joint_interest_chars=min_joint_interest_chars,
                min_joint_interest_entries=min_joint_interest_entries,
            )
            if mode not in rows:
                continue
            if not str(row.get("item_title", "") or "").strip():
                continue
            try:
                user_id = int(row["user_id"])
                item_id = int(row["item_id"])
            except Exception:
                continue
            rows[mode].append({"user_id": user_id, "item_id": item_id})

    total = sum(len(v) for v in rows.values())
    for name in _ORDER:
        out_path = os.path.join(routing_dir, f"{name}_pairs.csv")
        with open(out_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["user_id", "item_id"])
            writer.writeheader()
            writer.writerows(rows[name])
        ratio = (len(rows[name]) / total) if total else 0.0
        print(f"[routing] {name}={len(rows[name])} ratio={ratio:.2%} file={out_path}")
    print(
        "[routing] thresholds: "
        f"min_joint_interest_chars={min_joint_interest_chars}, "
        f"min_joint_interest_entries={min_joint_interest_entries}"
    )


if __name__ == "__main__":
    main()
