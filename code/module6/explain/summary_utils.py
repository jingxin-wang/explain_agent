import re
from typing import Dict


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def clip_text(text: str, max_chars: int) -> str:
    text = normalize_text(text)
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    clipped = text[:max_chars].rstrip()
    last_space = clipped.rfind(" ")
    if last_space >= max_chars * 0.6:
        clipped = clipped[:last_space]
    return clipped.rstrip(" ,;:-") + " ..."


def split_sentences(text: str):
    text = normalize_text(text)
    if not text:
        return []
    return [seg.strip(" \"'") for seg in re.split(r"(?<=[.!?])\s+", text) if seg.strip(" \"'")]


def format_user_preference_summary(text: str, max_chars_per_field: int = 160) -> str:
    text = str(text or "").strip()
    if not text:
        return ""

    structured: Dict[str, str] = {}
    for line in text.splitlines():
        clean = line.strip()
        if ":" not in clean:
            continue
        key, value = clean.split(":", 1)
        key = key.strip().lower().replace(" ", "_")
        if key in {"preference_focus", "decision_basis", "fit_signal"}:
            structured[key] = clip_text(value, max_chars_per_field).rstrip(" .")

    if structured:
        pref = structured.get("preference_focus", "")
        basis = structured.get("decision_basis", pref)
        fit = structured.get("fit_signal", basis or pref)
    else:
        sentences = split_sentences(text)
        if not sentences:
            sentences = [normalize_text(text)]
        pref = clip_text(sentences[0], max_chars_per_field).rstrip(" .")
        basis = clip_text(sentences[1] if len(sentences) > 1 else sentences[0], max_chars_per_field).rstrip(" .")
        fit_source = " ".join(sentences[2:]) if len(sentences) > 2 else sentences[-1]
        fit = clip_text(fit_source, max_chars_per_field).rstrip(" .")

    return (
        f"preference_focus: {pref}\n"
        f"decision_basis: {basis}\n"
        f"fit_signal: {fit}"
    ).strip()


def format_item_feature_summary(text: str, max_chars_per_source: int = 220) -> str:
    text = str(text or "").strip()
    if not text:
        return ""

    parts = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ":" in line:
            source, value = line.split(":", 1)
            source = source.strip().lower()
            value = clip_text(value, max_chars_per_source).strip()
            parts.append(f"{source}: {value}")
        else:
            parts.append(clip_text(line, max_chars_per_source))
    return "\n".join(parts)
