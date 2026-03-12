from typing import List, Tuple


SPECIALIZED_TEMPLATES = {
    "history-only": """You are writing a recommendation explanation.
Use only the evidence below. Do not invent details.
Ignore empty, missing, or uninformative fields.

Write a detailed English explanation of why this item matches the user.
Refer to the user directly as "the user".
Integrate the matching analysis naturally into the explanation.
You may use more than one paragraph when it makes the explanation clearer.
Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

Recommended item: "{item_title}"
User history: "{history}"

Return only:
answer: <explanation>""",
    "user-interest": """You are writing a recommendation explanation.
Use only the evidence below. Do not invent details.
Ignore empty, missing, or uninformative fields.

Write a detailed English explanation of why this item matches the user.
Refer to the user directly as "the user".
User preference evidence is the most important evidence in this explanation.
The explanation must explicitly connect the recommendation to the provided user preference evidence whenever that evidence is informative.
Do not rely mainly on generic history patterns when clear user preference evidence is available.
If the user-side evidence is weak or mismatched, keep the explanation conservative instead of forcing a connection.
Integrate the matching analysis naturally into the explanation.
You may use more than one paragraph when it makes the explanation clearer.
Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

Recommended item: "{item_title}"
User history:
{history}
User preference evidence:
{user_interest}

Return only:
answer: <explanation>""",
    "item-feature": """You are writing a recommendation explanation.
Use only the evidence below. Do not invent details.
Ignore empty, missing, or uninformative fields.

Write a detailed English explanation of why this item matches the user.
Refer to the user directly as "the user".
Use the item-side evidence as the primary anchor.
When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
Integrate the matching analysis naturally into the explanation.
You may use more than one paragraph when it makes the explanation clearer.
Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

Recommended item: "{item_title}"
User history:
{history}
Item feature evidence:
{item_feature}

Return only:
answer: <explanation>""",
    "user-interest-and-item-feature": """You are writing a recommendation explanation.
Use only the evidence below. Do not invent details.
Ignore empty, missing, or uninformative fields.
User preference evidence and item feature evidence are the most important evidence. You should prioritize them over generic wording.

Write a detailed English explanation of why this item matches the user.
Refer to the user directly as "the user".
The explanation should explicitly ground itself in both user-side evidence and item-side evidence whenever both are informative.
Do not let the explanation collapse into an item-only description when meaningful user preference evidence is available.
When both evidence sources are informative, mention at least one concrete user-side cue and at least one concrete item-side cue, and explain how they connect.
If the user-side evidence is weak or mismatched, do not force a connection; state that the user-side support is limited and rely on the supported item-side evidence instead.
If the user-side evidence is unavailable or not informative, make that limitation explicit instead of pretending that both sides support the recommendation equally.
Do not merely rewrite the item feature evidence as a generic product description.
Do not use vague user claims such as the user values quality, reliability, convenience, or versatility unless those claims are directly supported by the provided user preference evidence.
When the item feature evidence contains different kinds of item traits, you may describe them in separate paragraphs or sections.
Integrate the matching analysis naturally into the explanation.
You may use more than one paragraph when it makes the explanation clearer.
Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

Recommended item: "{item_title}"
User history:
{history}
User preference evidence:
{user_interest}
Item feature evidence:
{item_feature}

Return only:
answer: <explanation>""",
}


CONTROLLED_SHARED_PREFIX = """You are writing a recommendation explanation.
Use only the evidence below. Do not invent details.
Ignore empty, missing, or uninformative fields.

Write a detailed English explanation of why this item matches the user.
Refer to the user directly as "the user".
Ground the explanation in the available evidence blocks below.
When more than one evidence block is informative, connect them explicitly rather than discussing them separately.
If some evidence blocks are weak, missing, or mismatched, do not force unsupported claims.
Integrate the matching analysis naturally into the explanation.
You may use more than one paragraph when it makes the explanation clearer.
Use concrete wording, reuse supported evidence terms, and avoid boilerplate, unsupported analogies, unsupported traits, and repetition.

Recommended item: "{item_title}"
"""


CONTROLLED_SECTION_LABELS = {
    "history": "User history",
    "user_interest": "User preference evidence",
    "item_feature": "Item feature evidence",
}


def _controlled_sections(mode: str) -> List[Tuple[str, str]]:
    sections: List[Tuple[str, str]] = [("history", CONTROLLED_SECTION_LABELS["history"])]
    if mode in {"user-interest", "user-interest-and-item-feature"}:
        sections.append(("user_interest", CONTROLLED_SECTION_LABELS["user_interest"]))
    if mode in {"item-feature", "user-interest-and-item-feature"}:
        sections.append(("item_feature", CONTROLLED_SECTION_LABELS["item_feature"]))
    return sections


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
        return SPECIALIZED_TEMPLATES[mode].format(**values)
    if prompt_type != "controlled":
        raise ValueError(f"Unsupported prompt_type: {prompt_type}")

    parts = [CONTROLLED_SHARED_PREFIX.format(item_title=item_title)]
    for key, label in _controlled_sections(mode):
        parts.append(f"{label}:\n{values[key]}")
    parts.append("\nReturn only:\nanswer: <explanation>")
    return "\n".join(parts)
