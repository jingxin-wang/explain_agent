import hashlib
import re
from typing import List, Tuple

from explain_prompt_template import en_prompt_template


SPECIALIZED_TEMPLATES = en_prompt_template["explain_specialized"]
CONTROLLED_SHARED_PREFIX = en_prompt_template["explain_controlled_shared_prefix"]
INTEREST_SELECTOR_TEMPLATES = en_prompt_template["interest_selector_llm"]
ROUTER_MODE_CHOICES = (
    "history-only",
    "user-interest",
    "item-feature",
    "user-interest-and-item-feature",
)
CONTROLLED_SECTION_LABELS = {
    "history": "User history",
    "user_interest": "User preference evidence",
    "item_feature": "Item feature evidence",
}
RECOMMENDED_ITEM_LABEL = "Recommended item"


def _controlled_sections(mode: str) -> List[Tuple[str, str]]:
    sections: List[Tuple[str, str]] = [("history", CONTROLLED_SECTION_LABELS["history"])]
    if mode in {"user-interest", "user-interest-and-item-feature"}:
        sections.append(("user_interest", CONTROLLED_SECTION_LABELS["user_interest"]))
    if mode in {"item-feature", "user-interest-and-item-feature"}:
        sections.append(("item_feature", CONTROLLED_SECTION_LABELS["item_feature"]))
    return sections


def _template_index(*parts: str, size: int) -> int:
    normalized = [str(part) for part in parts]
    digest = hashlib.md5("||".join(normalized).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % max(1, size)


def _strip_existing_evidence_blocks(text: str) -> str:
    cleaned = re.sub(
        r"(?is)\n*(?:\[Output\]\s*)?Return only:\s*answer:\s*<explanation>\s*$",
        "",
        str(text or "").strip(),
    ).rstrip()
    marker = re.search(r"(?im)^\s*(?:\[Recommended Item\]|Recommended item\s*:)\s*", cleaned)
    if marker:
        cleaned = cleaned[:marker.start()].rstrip()
    return cleaned


def _mode_specific_answer_rules(mode: str) -> str:
    shared_rules = [
        "[Answer Rules]",
        "- Do not write a generic product introduction or sales copy.",
        "- Prefer 2 to 4 sentences unless the evidence clearly needs more detail.",
        "- Explicitly cite concrete evidence terms from the provided blocks instead of vague claims such as quality, reliability, or versatility.",
        "- If the evidence only weakly supports the recommendation, say that the support is limited instead of forcing a strong positive match.",
    ]
    if mode == "history-only":
        mode_rules = [
            "- Use at least one concrete cue from the user history.",
            "- Explain the fit in relation to the history instead of listing item features by themselves.",
        ]
    elif mode == "user-interest":
        mode_rules = [
            "- Use at least one concrete cue from the user preference evidence whenever it is informative.",
            "- If user preference evidence is weak or missing, state that clearly and keep the explanation cautious.",
        ]
    elif mode == "item-feature":
        mode_rules = [
            "- Use at least one concrete item-side cue and explain why it helps the recommendation fit the user.",
            "- Do not simply paraphrase all item features into a standalone product description.",
        ]
    else:
        mode_rules = [
            "- When user preference evidence is informative, cite at least one user-side cue and one item-side cue, then explain how they connect.",
            "- If the user-side evidence is weak, missing, or generic, say that directly and rely on supported item-side evidence instead of pretending both sides are equally strong.",
            "- Do not let the answer collapse into an item-only description unless the user-side evidence is genuinely limited.",
        ]
    return "\n".join(shared_rules + mode_rules)


def _render_block_prompt(prefix: str, mode: str, values: dict) -> str:
    parts = [
        _strip_existing_evidence_blocks(prefix),
        "",
        _mode_specific_answer_rules(mode),
        "",
        f"[{RECOMMENDED_ITEM_LABEL}]",
        str(values["item_title"]).strip(),
    ]
    for key, label in _controlled_sections(mode):
        parts.extend(["", f"[{label}]", str(values[key]).strip()])
    parts.extend(["", "[Output]", "Return only:", "answer: <explanation>"])
    return "\n".join(parts)


def render_interest_selector_prompt(
    *,
    item_title: str,
    history: str,
    item_feature: str,
    candidate_user_interest_points: str,
    topk: int,
) -> str:
    values = {
        "item_title": item_title,
        "history": history,
        "item_feature": item_feature,
        "candidate_user_interest_points": candidate_user_interest_points,
        "topk": max(1, int(topk)),
    }
    index = _template_index(
        item_title,
        history,
        item_feature,
        candidate_user_interest_points,
        str(topk),
        "interest_selector_llm",
        size=len(INTEREST_SELECTOR_TEMPLATES),
    )
    return INTEREST_SELECTOR_TEMPLATES[index].format(**values)


def render_llm_router_prompt(
    *,
    item_title: str,
    history: str,
    user_interest: str,
    item_feature: str,
) -> str:
    mode_desc = "\n".join([
        "- history-only: use mainly user history; best when history is informative and user-interest/item-feature evidence is weak or unavailable.",
        "- user-interest: use mainly user preference evidence; best when user-interest evidence is concrete and clearly aligned with the item.",
        "- item-feature: use mainly item-side evidence; best when item-feature evidence is strong and user-side evidence is weak or generic.",
        "- user-interest-and-item-feature: jointly use user-interest and item-feature evidence; best only when both are informative and clearly connect.",
    ])
    return (
        "[Task]\n"
        "Choose the best explanation mode for this recommendation example.\n\n"
        "[Goal]\n"
        "- Select the explanation mode that is most likely to produce the strongest final recommendation explanation.\n"
        "- Prefer conservative routing when the evidence is weak.\n"
        "- Do not choose the joint mode unless both user-interest and item-feature evidence are clearly informative and connected.\n"
        "- If user-interest evidence is generic, missing, or weak, avoid relying on it.\n\n"
        "[Available Modes]\n"
        f"{mode_desc}\n\n"
        f"[{RECOMMENDED_ITEM_LABEL}]\n{str(item_title).strip() or 'N/A'}\n\n"
        "[User History]\n"
        f"{str(history).strip() or 'N/A'}\n\n"
        "[User Preference Evidence]\n"
        f"{str(user_interest).strip() or 'N/A'}\n\n"
        "[Recommended Item Feature Evidence]\n"
        f"{str(item_feature).strip() or 'N/A'}\n\n"
        "[Output]\n"
        "Return only valid JSON in this format:\n"
        '{"best_mode": "item-feature", "backup_mode": "history-only", "confidence": 0.73, "reason": "brief reason"}\n\n'
        "Rules:\n"
        f"- best_mode must be one of: {', '.join(ROUTER_MODE_CHOICES)}\n"
        f"- backup_mode must be one of: {', '.join(ROUTER_MODE_CHOICES)}\n"
        "- backup_mode should be different from best_mode.\n"
        "- confidence must be a number between 0 and 1.\n"
        "- Keep reason short.\n"
    )


def render_explain_prompt(
    mode: str,
    prompt_type: str,
    *,
    item_title: str,
    history: str,
    user_interest: str = "N/A",
    item_feature: str = "N/A",
) -> str:
    values = {
        "item_title": item_title,
        "history": history,
        "user_interest": user_interest,
        "item_feature": item_feature,
    }
    if prompt_type == "specialized":
        templates = SPECIALIZED_TEMPLATES[mode]
        index = _template_index(item_title, history, user_interest, item_feature, mode, prompt_type, size=len(templates))
        return _render_block_prompt(templates[index].format(**values), mode, values)
    if prompt_type != "controlled":
        raise ValueError(f"Unsupported prompt_type: {prompt_type}")

    index = _template_index(item_title, history, user_interest, item_feature, mode, prompt_type, size=len(CONTROLLED_SHARED_PREFIX))
    return _render_block_prompt(CONTROLLED_SHARED_PREFIX[index].format(item_title=item_title), mode, values)
