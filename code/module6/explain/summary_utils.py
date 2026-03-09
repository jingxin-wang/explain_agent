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


def _replace_first_ignore_case(text: str, target: str, repl: str) -> str:
    if not target:
        return text
    return re.sub(re.escape(target), repl, text, count=1, flags=re.I)


def compact_item_reference(item_title: str) -> str:
    title = normalize_text(item_title)
    if not title:
        return "this item"
    head = title.split(",", 1)[0].split("(", 1)[0].strip()
    tokens = [
        tok.lower()
        for tok in re.findall(r"[A-Za-z]+", head)
        if len(tok) >= 3
    ]
    if not tokens:
        return "this item"
    drop = {
        "pack", "count", "counts", "inch", "inches", "white", "black", "blue", "red",
        "green", "yellow", "pink", "gray", "grey", "clear", "assorted", "medium",
        "fine", "ultra", "point", "tip", "tips", "thick", "thin", "small", "large",
    }
    tokens = [tok for tok in tokens if tok not in drop]
    if not tokens:
        return "this item"
    if len(tokens) >= 2:
        return " ".join(tokens[-2:])
    return tokens[0]


def polish_explanation_for_lexical(text: str, item_title: str = "", max_words: int = 36) -> str:
    text = normalize_text(text).strip(" \"'")
    if not text:
        return ""

    text = re.sub(r"(?i)^(?:based on|given|considering|according to)\b.*?\bi recommend (?:the )?", "", text)
    text = re.sub(r"(?i)^i recommend (?:the )?", "", text)
    text = re.sub(r"(?i)^this item is (?:a )?suitable choice(?: for users)?(?: who [^,]+)?[, ]*", "", text)

    compact_ref = compact_item_reference(item_title)
    is_plural = compact_ref.split()[-1].endswith("s")
    subject = f"{'These' if is_plural else 'This'} {compact_ref}"

    def normalize_remainder(remainder: str) -> str:
        remainder = remainder.lstrip(" ,")
        remainder = re.sub(r"(?i)^(?:because|as) (?:it|they)\b\s*", "", remainder)
        remainder = re.sub(r"(?i)^(?:because|as)\b\s*", "", remainder)
        remainder = re.sub(r"(?i)^(?:which|that)\b\s*", "", remainder)
        if is_plural:
            remainder = re.sub(r"(?i)^is\b", "are", remainder)
            remainder = re.sub(r"(?i)^offers\b", "offer", remainder)
            remainder = re.sub(r"(?i)^provides\b", "provide", remainder)
            remainder = re.sub(r"(?i)^features\b", "feature", remainder)
            remainder = re.sub(r"(?i)^matches\b", "match", remainder)
            remainder = re.sub(r"(?i)^supports\b", "support", remainder)
            remainder = re.sub(r"(?i)^suits\b", "suit", remainder)
            remainder = re.sub(r"(?i)^aligns\b", "align", remainder)
        else:
            remainder = re.sub(r"(?i)^are\b", "is", remainder)
            remainder = re.sub(r"(?i)^offer\b", "offers", remainder)
            remainder = re.sub(r"(?i)^provide\b", "provides", remainder)
            remainder = re.sub(r"(?i)^feature\b", "features", remainder)
            remainder = re.sub(r"(?i)^match\b", "matches", remainder)
            remainder = re.sub(r"(?i)^support\b", "supports", remainder)
            remainder = re.sub(r"(?i)^suit\b", "suits", remainder)
            remainder = re.sub(r"(?i)^align\b", "aligns", remainder)
        return remainder.strip()

    if item_title and text.lower().startswith(normalize_text(item_title).lower()):
        remainder = normalize_remainder(text[len(normalize_text(item_title)):])
        text = f"{subject} {remainder}".strip()
    elif item_title and normalize_text(item_title).lower() in text.lower():
        text = _replace_first_ignore_case(text, normalize_text(item_title), compact_ref)
    elif re.match(r"(?i)^(because|which|that|with)\b", text):
        text = f"{subject} {normalize_remainder(text)}"

    text = re.sub(r"(?i)\b(?:based on|given|according to) the (?:provided|available) information\b", "", text)
    text = re.sub(r"\s+", " ", text).strip(" ,;:-")
    if text and text[-1] not in ".!?":
        text += "."

    words = text.split()
    if max_words > 0 and len(words) > max_words:
        text = " ".join(words[:max_words]).rstrip(" ,;:-")
        if text and text[-1] not in ".!?":
            text += "."

    if text:
        text = text[0].upper() + text[1:]
    return text


def _prepare_summary_text(text: str) -> str:
    text = str(text or "").replace("\\n", "\n").replace("\r", "\n")
    text = re.sub(r"</?think>", " ", text, flags=re.I)
    return text.strip()


def _canonical_summary_key(raw_key: str) -> str:
    key = re.sub(r"[^a-z]+", "", str(raw_key or "").lower())
    mapping = {
        "preferencefocus": "preference_focus",
        "preference": "preference_focus",
        "decisionbasis": "decision_basis",
        "decision": "decision_basis",
        "basis": "decision_basis",
        "fitsignal": "fit_signal",
        "fit": "fit_signal",
        "signal": "fit_signal",
    }
    return mapping.get(key, "")


def _clean_summary_value(text: str, max_chars: int = 160) -> str:
    text = normalize_text(text)
    if not text:
        return ""
    text = re.split(
        r"(?i)\b(?:preference\s*[_ -]*focus|decision\s*[_ -]*basis|fit\s*[_ -]*signal)\s*:",
        text,
        maxsplit=1,
    )[0].strip()
    changed = True
    while changed and text:
        changed = False
        text_new = re.sub(r"^[\-\*\u2022#\s]+", "", text).strip()
        text_new = re.sub(r"^\*+\s*", "", text_new).strip()
        text_new = re.sub(r"^\**(Preference Focus|Decision Basis|Fit Signal)\**\s*:\s*", "", text_new, flags=re.I).strip()
        if text_new != text:
            changed = True
            text = text_new
    text = text.strip(" \"'")
    text = _strip_reasoning_preface(text)
    text = _trim_incomplete_tail(text)
    return clip_text(text, max_chars).rstrip(" .")


def _is_usable_summary_value(text: str, min_chars: int = 18, min_words: int = 8) -> bool:
    text = normalize_text(text)
    if not text or len(text) < min_chars:
        return False
    lower = text.lower()
    if _looks_like_reasoning_preface(text):
        return False
    if any(token in lower for token in ["let me", "okay, so", "i need to figure out"]):
        return False
    if not re.search(r"[a-z]", lower):
        return False
    if len(text.split()) < min_words:
        return False
    if not text.endswith((".", "!", "?")) and len(text.split()) < 6:
        return False
    bad_suffixes = (
        " the", " a", " an", " and", " or", " but", " because", " for", " with",
        " to", " of", " in", " on", " at", " by", " from", " that", " which",
        " suitable", " various", " creative", " organizational", "educational",
        "reliable", "portable", "durable",
    )
    if any(lower.endswith(suffix) for suffix in bad_suffixes):
        return False
    return True


def _fallback_summary_value(candidates, default: str = "", max_chars: int = 160) -> str:
    for candidate in candidates:
        cleaned = _clean_summary_value(candidate, max_chars=max_chars)
        if _is_usable_summary_value(cleaned):
            return cleaned
    return _clean_summary_value(default, max_chars=max_chars)


def _normalized_field_signature(text: str) -> str:
    text = normalize_text(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"\b(the|a|an|this|that|these|those|user|they|their|item|product|reason|purchased|bought|selected|chose)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _fields_too_similar(*values: str) -> bool:
    sigs = [_normalized_field_signature(v) for v in values if normalize_text(v)]
    if len(sigs) < 2:
        return False
    unique = set(sigs)
    if len(unique) == 1:
        return True
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            a, b = sigs[i], sigs[j]
            if not a or not b:
                continue
            short, long = (a, b) if len(a) <= len(b) else (b, a)
            if short and short in long and len(short) >= int(0.7 * len(long)):
                return True
    return False


def _repair_summary_fields(pref: str, basis: str, fit: str, source_text: str, max_chars: int = 160):
    sentences = [s for s in split_sentences(source_text) if not _looks_like_reasoning_preface(s)]
    candidates = [_clean_summary_value(s, max_chars=max_chars) for s in sentences]
    candidates = [c for c in candidates if _is_usable_summary_value(c)]

    def maybe_replace(current: str, used):
        if _is_usable_summary_value(current) and current not in used:
            return current
        for cand in candidates:
            if cand not in used:
                return cand
        return current

    used = set()
    pref = maybe_replace(pref, used)
    if pref:
        used.add(pref)
    basis = maybe_replace(basis, used)
    if basis:
        used.add(basis)
    fit = maybe_replace(fit, used)
    return pref, basis, fit


def _tokenize_keywords(text: str):
    text = normalize_text(text).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return {tok for tok in text.split() if len(tok) >= 4}


def _jaccard_similarity(a: str, b: str) -> float:
    sa = _tokenize_keywords(a)
    sb = _tokenize_keywords(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, len(sa | sb))


def _looks_incomplete(text: str) -> bool:
    text = normalize_text(text)
    if not text:
        return True
    low = text.lower()
    if low.endswith((
        " and", " or", " with", " for", " to", " of", " in", " on", " about",
        " because", " however", " but", " which", " that", " suitable",
        " various", " creative", " organizational", " educational", " reliable",
        " portable", " durable", " indicating that it", " they also talk about",
        " because it serves as", " aligns with", " aligns with their",
    )):
        return True
    if len(text.split()) < 6:
        return True
    if not text.endswith((".", "!", "?")) and len(text) > 80:
        return True
    return False


def _select_distinct_candidate(current: str, other_values, source_text: str, max_chars: int = 160) -> str:
    candidates = [s for s in split_sentences(source_text) if not _looks_like_reasoning_preface(s)]
    cleaned = [_clean_summary_value(s, max_chars=max_chars) for s in candidates]
    cleaned = [c for c in cleaned if _is_usable_summary_value(c)]
    if _is_usable_summary_value(current) and all(_jaccard_similarity(current, other) < 0.72 for other in other_values if other):
        return current
    for cand in cleaned:
        if all(_jaccard_similarity(cand, other) < 0.72 for other in other_values if other):
            return cand
    return ""


def _finalize_summary_fields(pref: str, basis: str, fit: str, source_text: str, max_chars: int = 160):
    pref = _clean_summary_value(pref, max_chars=max_chars)
    basis = _clean_summary_value(basis, max_chars=max_chars)
    fit = _clean_summary_value(fit, max_chars=max_chars)

    if not _is_usable_summary_value(pref) or _looks_incomplete(pref):
        pref = ""
    if not _is_usable_summary_value(basis) or _looks_incomplete(basis):
        basis = ""
    if not _is_usable_summary_value(fit) or _looks_incomplete(fit):
        fit = ""

    if basis:
        pref = _select_distinct_candidate(pref, [basis, fit], source_text, max_chars=max_chars) or pref
        fit = _select_distinct_candidate(fit, [basis, pref], source_text, max_chars=max_chars) or fit
    else:
        basis = _select_distinct_candidate(basis, [pref, fit], source_text, max_chars=max_chars)

    if pref and basis and _jaccard_similarity(pref, basis) >= 0.72:
        pref = _select_distinct_candidate("", [basis, fit], source_text, max_chars=max_chars)
    if fit and basis and _jaccard_similarity(fit, basis) >= 0.72:
        fit = _select_distinct_candidate("", [basis, pref], source_text, max_chars=max_chars)
    if pref and fit and _jaccard_similarity(pref, fit) >= 0.8:
        fit = _select_distinct_candidate("", [basis, pref], source_text, max_chars=max_chars)

    valid = [bool(pref), bool(basis), bool(fit)]
    if not basis:
        return "", "", ""
    if sum(valid) < 2:
        return "", "", ""

    if not pref:
        pref = basis
    if not fit:
        fit = basis
    return pref, basis, fit


def _satisfies_role(value: str, role: str) -> bool:
    value = normalize_text(value)
    low = value.lower()
    if not _is_usable_summary_value(value) or _looks_incomplete(value):
        return False
    preference_markers = [
        "prefer", "value", "like", "need", "seek", "want", "looking for",
        "interested in", "enjoy", "focus on", "prioritize",
    ]
    decision_markers = [
        "because", "due to", "reason", "chosen for", "purchased for", "selected for",
        "bought for", "to create", "to use", "cost-effective", "durable", "reliable",
        "affordable", "works well", "performance",
    ]
    fit_markers = [
        "matches", "aligns", "fits", "suits", "supports", "consistent with",
        "purchase history", "history", "routine", "use case", "workflow",
    ]
    if role == "preference_focus":
        return any(marker in low for marker in preference_markers)
    if role == "decision_basis":
        return any(marker in low for marker in decision_markers)
    if role == "fit_signal":
        return any(marker in low for marker in fit_markers)
    return True


def _is_valid_structured_summary(text: str) -> bool:
    text = _prepare_summary_text(text)
    if not text:
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 3:
        return False
    values = []
    for line, prefix in zip(
        lines,
        ("preference_focus:", "decision_basis:", "fit_signal:"),
    ):
        if not line.lower().startswith(prefix):
            return False
        values.append(line[len(prefix):].strip())
    pref, basis, fit = values
    if not all(_is_usable_summary_value(value) for value in values):
        return False
    if any(_looks_incomplete(value) for value in values):
        return False
    return True


def _looks_like_reasoning_preface(text: str) -> bool:
    lower = normalize_text(text).lower()
    patterns = [
        r"^okay[, ]",
        r"^okay so",
        r"^so i need to",
        r"^i need to figure out",
        r"^let me",
        r"^first[, ]",
        r"^let's",
        r"^the user is asking me",
        r"^i'll",
        r"^i will",
        r"^looking at",
        r"^based on the review",
        r"^to figure out why",
    ]
    return any(re.search(p, lower) for p in patterns)


def _strip_reasoning_preface(text: str) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return text
    kept = [s for s in sentences if not _looks_like_reasoning_preface(s)]
    if kept:
        return " ".join(kept)
    lower = normalize_text(text).lower()
    for marker in ["the user ", "they ", "this item ", "it "]:
        pos = lower.find(marker)
        if pos > 0:
            return text[pos:].strip()
    return text


def _trim_incomplete_tail(text: str) -> str:
    text = normalize_text(text)
    if not text:
        return ""
    if text.endswith((".", "!", "?")):
        return text
    low = text.lower()
    bad_suffixes = (
        " the", " a", " an", " and", " or", " but", " because", " for", " with",
        " to", " of", " in", " on", " at", " by", " from", " that", " which",
        " they", " it", " their", " this", " these", " those", " however",
        " appreciated the", " mentioned", " noted", " found", " bought", " chose",
    )
    for suffix in bad_suffixes:
        if low.endswith(suffix):
            cut = len(text) - len(suffix)
            return text[:cut].rstrip(" ,;:-")
    last_punc = max(text.rfind("."), text.rfind("!"), text.rfind("?"))
    if last_punc >= int(len(text) * 0.45):
        return text[: last_punc + 1].strip()
    last_sep = max(text.rfind(","), text.rfind(";"), text.rfind(" - "))
    if last_sep >= int(len(text) * 0.6):
        return text[:last_sep].rstrip(" ,;:-")
    return text


def _extract_structured_summary(text: str):
    text = _prepare_summary_text(text)
    if not text:
        return {}
    alias = r"(?:preference\s*[_ -]*focus|preference|decision\s*[_ -]*basis|decision|basis|fit\s*[_ -]*signal|fit|signal)"
    pattern = re.compile(
        rf"(?is)(?:^|[\n;])\s*(?:[-*]\s*)?(?:\*+)?(?P<key>{alias})(?:\*+)?\s*:\s*(?P<value>.*?)(?=(?:^|[\n;])\s*(?:[-*]\s*)?(?:\*+)?{alias}(?:\*+)?\s*:|\Z)"
    )
    found: Dict[str, str] = {}
    for match in pattern.finditer(text):
        key = _canonical_summary_key(match.group("key"))
        value = _clean_summary_value(match.group("value"), max_chars=160)
        if key and value:
            found.setdefault(key, value)
    return found


def format_user_preference_summary(text: str, max_chars_per_field: int = 160) -> str:
    text = _prepare_summary_text(text)
    if not text:
        return ""

    structured = _extract_structured_summary(text)

    if structured:
        pref = _fallback_summary_value(
            [structured.get("preference_focus", "")],
            default=structured.get("decision_basis", "") or structured.get("fit_signal", "") or text,
            max_chars=max_chars_per_field,
        )
        basis = _fallback_summary_value(
            [structured.get("decision_basis", ""), structured.get("preference_focus", "")],
            default=text,
            max_chars=max_chars_per_field,
        )
        fit = _fallback_summary_value(
            [structured.get("fit_signal", ""), structured.get("decision_basis", ""), structured.get("preference_focus", "")],
            default=text,
            max_chars=max_chars_per_field,
        )
        if _fields_too_similar(pref, basis, fit):
            pref, basis, fit = _repair_summary_fields(pref, basis, fit, text, max_chars=max_chars_per_field)
        pref, basis, fit = _finalize_summary_fields(pref, basis, fit, text, max_chars=max_chars_per_field)
    else:
        sentences = split_sentences(text)
        sentences = [s for s in sentences if not _looks_like_reasoning_preface(s)]
        if not sentences:
            sentences = [normalize_text(text)]
        pref = _fallback_summary_value(sentences[:1], default=text, max_chars=max_chars_per_field)
        basis = _fallback_summary_value(sentences[1:2] + sentences[:1], default=text, max_chars=max_chars_per_field)
        fit_sources = [" ".join(sentences[2:])] if len(sentences) > 2 else []
        fit_sources += sentences[-1:]
        fit_sources += sentences[1:2]
        fit_sources += sentences[:1]
        fit = _fallback_summary_value(fit_sources, default=text, max_chars=max_chars_per_field)
        if _fields_too_similar(pref, basis, fit):
            pref, basis, fit = _repair_summary_fields(pref, basis, fit, text, max_chars=max_chars_per_field)
        pref, basis, fit = _finalize_summary_fields(pref, basis, fit, text, max_chars=max_chars_per_field)

    summary = (
        f"preference_focus: {pref}\n"
        f"decision_basis: {basis}\n"
        f"fit_signal: {fit}"
    ).strip()
    return summary if _is_valid_structured_summary(summary) else ""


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
