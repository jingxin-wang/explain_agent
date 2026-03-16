import hashlib
import re
from typing import List, Tuple

from explain_prompt_template import en_prompt_template


SPECIALIZED_TEMPLATES = en_prompt_template["explain_specialized"]
CONTROLLED_SHARED_PREFIX = en_prompt_template["explain_controlled_shared_prefix"]
INTEREST_SELECTOR_TEMPLATES = en_prompt_template["interest_selector_llm"]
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


def _render_block_prompt(prefix: str, mode: str, values: dict) -> str:
    parts = [
        _strip_existing_evidence_blocks(prefix),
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
