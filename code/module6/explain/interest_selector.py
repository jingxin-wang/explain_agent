import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Sequence, Tuple


_HF_EMBED_RUNTIME: Dict[Tuple[str, str], object] = {}
_HF_EMBED_CACHE: Dict[Tuple[str, str, str], List[float]] = {}


_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from", "good",
    "great", "have", "in", "into", "is", "it", "its", "of", "on", "or", "that", "the",
    "their", "this", "to", "with", "very", "more", "less", "over", "under", "user",
    "interest", "prefers", "preference", "likes", "enjoys", "values", "favors", "loves",
    "item", "items", "place", "places", "food", "service", "quality", "experience",
}
_EMPTY_MARKERS = {"", "n/a", "na", "none", "null", "nan"}
_GENERIC_PHRASE_PATTERNS = [
    r"\bfriendly staff\b",
    r"\bgood value\b",
    r"\bvalue for money\b",
    r"\bgood service\b",
    r"\bquick service\b",
]
_GENERIC_TOKEN_PENALTIES = {
    "friendly": 0.15,
    "staff": 0.15,
    "value": 0.15,
    "money": 0.15,
    "service": 0.12,
    "quick": 0.12,
}


def extract_interest_entries(text: str) -> List[str]:
    raw_text = str(text or "").replace("\\n", "\n").replace("\r", "\n").strip()
    if not raw_text or raw_text.lower() in _EMPTY_MARKERS:
        return []
    entries: List[str] = []
    for raw_line in raw_text.split("\n"):
        line = str(raw_line).strip()
        if not line:
            continue
        line = re.sub(r"(?im)^\s*(user_interest|review_interest|history_interest)\s*:\s*", "", line).strip()
        line = re.sub(r"(?im)^\s*interest[_ -]*\d+\s*:\s*", "", line).strip()
        line = re.sub(r"^\s*\d+\s*[\.\):\-]\s*", "", line).strip()
        line = re.sub(r"\s+", " ", line).strip(" \"'")
        if line and line.lower() not in _EMPTY_MARKERS:
            entries.append(line)
    return entries


def format_interest_entries(entries: Sequence[str], max_chars: int = 0) -> str:
    seen = set()
    cleaned = []
    for entry in entries:
        norm = re.sub(r"\s+", " ", str(entry or "")).strip()
        key = norm.lower()
        if not norm or key in seen:
            continue
        seen.add(key)
        cleaned.append(norm)
    if not cleaned:
        return ""
    text = "\n".join(f"{idx}. {entry}" for idx, entry in enumerate(cleaned, start=1))
    if max_chars > 0 and len(text) > max_chars:
        return text[:max_chars].rstrip() + " ..."
    return text


def _normalize_token(token: str) -> str:
    token = str(token or "").strip().lower()
    if not token or token in _STOPWORDS:
        return ""
    if len(token) <= 2 and not token.isdigit():
        return ""
    return token


def tokenize(text: str) -> List[str]:
    return [
        token
        for token in (_normalize_token(tok) for tok in _TOKEN_RE.findall(str(text or "").lower()))
        if token
    ]


def build_interest_idf(interest_texts: Iterable[str]) -> Dict[str, float]:
    doc_freq = Counter()
    total_docs = 0
    for text in interest_texts:
        entries = extract_interest_entries(text)
        for entry in entries:
            tokens = set(tokenize(entry))
            if not tokens:
                continue
            total_docs += 1
            for token in tokens:
                doc_freq[token] += 1
    if total_docs <= 0:
        return {}
    return {
        token: math.log(1.0 + (total_docs + 1.0) / (freq + 1.0))
        for token, freq in doc_freq.items()
    }


def _idf_weight(token: str, idf_map: Dict[str, float]) -> float:
    return float(idf_map.get(token, 1.0))


def _bigram_set(tokens: Sequence[str]) -> set[Tuple[str, str]]:
    if len(tokens) < 2:
        return set()
    return {(tokens[idx], tokens[idx + 1]) for idx in range(len(tokens) - 1)}


def _generic_penalty(entry: str, entry_tokens: Sequence[str]) -> float:
    text = str(entry or "").strip().lower()
    penalty = 0.0
    for pattern in _GENERIC_PHRASE_PATTERNS:
        if re.search(pattern, text):
            penalty += 0.35
    for token in set(entry_tokens):
        penalty += _GENERIC_TOKEN_PENALTIES.get(token, 0.0)
    if len(entry_tokens) <= 3:
        penalty += 0.1
    return penalty


def score_interest_entry(
    entry: str,
    *,
    item_title: str,
    item_feature: str = "",
    history: str = "",
    idf_map: Dict[str, float] | None = None,
) -> float:
    idf_map = idf_map or {}
    entry_tokens = tokenize(entry)
    if not entry_tokens:
        return 0.0

    entry_set = set(entry_tokens)
    entry_mass = sum(_idf_weight(tok, idf_map) for tok in entry_set) or 1.0

    def _channel_score(text: str) -> float:
        query_tokens = tokenize(text)
        if not query_tokens:
            return 0.0
        query_set = set(query_tokens)
        overlap = entry_set.intersection(query_set)
        overlap_score = sum(_idf_weight(tok, idf_map) for tok in overlap) if overlap else 0.0
        coverage_score = overlap_score / entry_mass
        query_bigrams = _bigram_set(query_tokens)
        entry_bigrams = _bigram_set(entry_tokens)
        bigram_overlap = len(query_bigrams.intersection(entry_bigrams))
        exact_phrase_bonus = 0.0
        entry_norm = " ".join(entry_tokens)
        query_norm = " ".join(query_tokens)
        if entry_norm and entry_norm in query_norm:
            exact_phrase_bonus = 0.5
        return overlap_score + 1.5 * coverage_score + 0.35 * bigram_overlap + exact_phrase_bonus

    title_score = _channel_score(item_title)
    feature_score = _channel_score(item_feature)
    history_score = _channel_score(history)
    length_bonus = min(len(entry_tokens), 12) / 12.0
    penalty = _generic_penalty(entry, entry_tokens)
    title_feature_floor = title_score + feature_score

    score = (
        1.25 * title_score
        + 1.75 * feature_score
        + 0.35 * history_score
        + 0.15 * length_bonus
    )
    if title_feature_floor <= 0:
        score -= 0.75
    score -= penalty
    return score


def _char_ngrams(text: str, n: int = 3) -> List[str]:
    compact = re.sub(r"\s+", " ", str(text or "").strip().lower())
    if len(compact) < n:
        return [compact] if compact else []
    return [compact[idx:idx + n] for idx in range(len(compact) - n + 1)]


def _build_sparse_embedding(text: str) -> Dict[str, float]:
    token_counts = Counter(tokenize(text))
    char_counts = Counter(_char_ngrams(text, 3))
    vec: Dict[str, float] = {}
    for token, count in token_counts.items():
        vec[f"tok::{token}"] = float(count)
    for gram, count in char_counts.items():
        vec[f"chr::{gram}"] = 0.35 * float(count)
    return vec


def _cosine_sparse(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = 0.0
    for key, value in vec_a.items():
        dot += value * vec_b.get(key, 0.0)
    if dot <= 0.0:
        return 0.0
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _get_hf_embedding_runtime(model_name: str, device: str = "cpu"):
    device = str(device or "cpu").strip().lower() or "cpu"
    runtime_key = (model_name, device)
    runtime = _HF_EMBED_RUNTIME.get(runtime_key)
    if runtime is not None:
        return runtime
    import torch
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModel.from_pretrained(model_name, trust_remote_code=True)
    if device == "cuda" and not torch.cuda.is_available():
        device = "cpu"
    model = model.to(device)
    model.eval()
    runtime = {
        "tokenizer": tokenizer,
        "model": model,
        "device": device,
        "torch": torch,
    }
    _HF_EMBED_RUNTIME[runtime_key] = runtime
    return runtime


def _mean_pool(last_hidden_state, attention_mask, torch_mod):
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    masked = last_hidden_state * mask
    summed = masked.sum(dim=1)
    counts = mask.sum(dim=1).clamp(min=1e-9)
    return summed / counts


def _hf_embed_text(text: str, model_name: str, device: str = "cpu") -> List[float]:
    device = str(device or "cpu").strip().lower() or "cpu"
    key = (model_name, device, str(text or ""))
    cached = _HF_EMBED_CACHE.get(key)
    if cached is not None:
        return cached

    runtime = _get_hf_embedding_runtime(model_name, device=device)
    tokenizer = runtime["tokenizer"]
    model = runtime["model"]
    device = runtime["device"]
    torch_mod = runtime["torch"]

    with torch_mod.no_grad():
        inputs = tokenizer(
            str(text or ""),
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        outputs = model(**inputs)
        if hasattr(outputs, "last_hidden_state"):
            emb = _mean_pool(outputs.last_hidden_state, inputs["attention_mask"], torch_mod)
        else:
            emb = outputs[0]
        emb = torch_mod.nn.functional.normalize(emb, p=2, dim=1)
        vec = emb[0].detach().cpu().tolist()
    _HF_EMBED_CACHE[key] = vec
    return vec


def close_hf_embedding_runtime(model_name: str = "", device: str = ""):
    keys_to_remove = []
    model_name = str(model_name or "").strip()
    device = str(device or "").strip().lower()
    for runtime_key in list(_HF_EMBED_RUNTIME.keys()):
        key_model, key_device = runtime_key
        if model_name and key_model != model_name:
            continue
        if device and key_device != device:
            continue
        runtime = _HF_EMBED_RUNTIME.get(runtime_key)
        if isinstance(runtime, dict):
            model = runtime.get("model")
            if model is not None:
                try:
                    model.cpu()
                except Exception:
                    pass
            torch_mod = runtime.get("torch")
            if key_device == "cuda" and torch_mod is not None:
                try:
                    torch_mod.cuda.empty_cache()
                except Exception:
                    pass
        keys_to_remove.append(runtime_key)
    for runtime_key in keys_to_remove:
        _HF_EMBED_RUNTIME.pop(runtime_key, None)

    cache_keys_to_remove = []
    for cache_key in list(_HF_EMBED_CACHE.keys()):
        key_model, key_device, _ = cache_key
        if model_name and key_model != model_name:
            continue
        if device and key_device != device:
            continue
        cache_keys_to_remove.append(cache_key)
    for cache_key in cache_keys_to_remove:
        _HF_EMBED_CACHE.pop(cache_key, None)


def _cosine_dense(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def score_interest_entry_embedding(
    entry: str,
    *,
    item_title: str,
    item_feature: str = "",
    history: str = "",
    embedding_model_path: str = "",
    embedding_device: str = "cpu",
) -> float:
    if embedding_model_path:
        query_parts = []
        if item_title:
            query_parts.append(f"item title: {item_title}")
        if item_feature:
            query_parts.append(f"item feature: {item_feature}")
        if history:
            query_parts.append(f"user history: {history}")
        query_text = "\n".join(query_parts).strip()
        if query_text:
            entry_vec = _hf_embed_text(entry, embedding_model_path, device=embedding_device)
            query_vec = _hf_embed_text(query_text, embedding_model_path, device=embedding_device)
            penalty = _generic_penalty(entry, tokenize(entry))
            return _cosine_dense(entry_vec, query_vec) - 0.03 * penalty

    entry_vec = _build_sparse_embedding(entry)
    title_vec = _build_sparse_embedding(item_title)
    feature_vec = _build_sparse_embedding(item_feature)
    history_vec = _build_sparse_embedding(history)
    title_score = _cosine_sparse(entry_vec, title_vec)
    feature_score = _cosine_sparse(entry_vec, feature_vec)
    history_score = _cosine_sparse(entry_vec, history_vec)
    penalty = _generic_penalty(entry, tokenize(entry))
    score = 1.15 * title_score + 1.65 * feature_score + 0.25 * history_score - 0.08 * penalty
    return score


def select_interest_entries_embedding(
    interest_text: str,
    *,
    item_title: str,
    item_feature: str = "",
    history: str = "",
    topk: int = 5,
    min_score: float = 0.0,
    embedding_model_path: str = "",
    embedding_device: str = "cpu",
) -> List[str]:
    entries = extract_interest_entries(interest_text)
    if not entries:
        return []

    scored = []
    for idx, entry in enumerate(entries):
        score = score_interest_entry_embedding(
            entry,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            embedding_model_path=embedding_model_path,
            embedding_device=embedding_device,
        )
        scored.append((score, idx, entry))

    scored.sort(key=lambda x: (-x[0], x[1]))
    selected = [entry for score, _, entry in scored if score >= float(min_score)]
    if topk > 0:
        selected = selected[:topk]
    if not selected:
        selected = [entry for _, _, entry in scored[: max(1, topk)]]
    return selected


def select_interest_entries(
    interest_text: str,
    *,
    item_title: str,
    item_feature: str = "",
    history: str = "",
    idf_map: Dict[str, float] | None = None,
    topk: int = 5,
    min_score: float = 0.0,
) -> List[str]:
    entries = extract_interest_entries(interest_text)
    if not entries:
        return []

    scored = []
    for idx, entry in enumerate(entries):
        score = score_interest_entry(
            entry,
            item_title=item_title,
            item_feature=item_feature,
            history=history,
            idf_map=idf_map,
        )
        scored.append((score, idx, entry))

    scored.sort(key=lambda x: (-x[0], x[1]))
    selected = [entry for score, _, entry in scored if score >= float(min_score)]
    if topk > 0:
        selected = selected[:topk]
    if not selected:
        selected = [entry for _, _, entry in scored[: max(1, topk)]]
    return selected
