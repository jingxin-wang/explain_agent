try:
    from openai import OpenAI
except Exception:
    OpenAI = None
from vllm_offline import OfflineTextLLM, VLLMConfig


_offline_runtime = {
    "enabled": False,
    "llm": None,
    "max_new_tokens": 128,
}


def configure_local_vllm(
    *,
    enabled: bool,
    model_path: str = "",
    tensor_parallel_size: int = 1,
    gpu_memory_utilization: float = 0.85,
    max_model_len: int = 4096,
    max_num_seqs: int = 256,
    dtype: str = "auto",
    max_new_tokens: int = 128,
):
    close_local_vllm()
    _offline_runtime["enabled"] = bool(enabled)
    _offline_runtime["max_new_tokens"] = int(max_new_tokens)
    if not enabled:
        return
    if not model_path:
        raise ValueError("--vllm_model_path is required when --text_infer_backend vllm")
    _offline_runtime["llm"] = OfflineTextLLM(
        VLLMConfig(
            model_path=model_path,
            tensor_parallel_size=tensor_parallel_size,
            gpu_memory_utilization=gpu_memory_utilization,
            max_model_len=max_model_len,
            max_num_seqs=max_num_seqs,
            dtype=dtype,
        )
    )


def warmup_local_vllm() -> None:
    llm = _offline_runtime.get("llm")
    if llm is None:
        return
    llm.generate_text("answer: warmup", max_new_tokens=8, temperature=0.0)


def close_local_vllm() -> None:
    llm = _offline_runtime.get("llm")
    if llm is not None:
        llm.close()
    _offline_runtime["llm"] = None
    _offline_runtime["enabled"] = False


def is_local_vllm_enabled(infer_backend: str) -> bool:
    return str(infer_backend or "").strip().lower() == "vllm"


def get_local_vllm_last_stats() -> dict:
    llm = _offline_runtime.get("llm")
    if llm is None:
        return {}
    getter = getattr(llm, "get_last_stats", None)
    if not callable(getter):
        return {}
    return getter()

def call_llm_no_image(prompt, port, model_name="review_summary_agent", infer_backend="api"):
    if is_local_vllm_enabled(infer_backend):
        llm = _offline_runtime.get("llm")
        if llm is None:
            raise RuntimeError("Offline vLLM runtime is not configured.")
        return llm.generate_text(
            prompt,
            max_new_tokens=_offline_runtime["max_new_tokens"],
            temperature=0.0,
        )
    if OpenAI is None:
        raise ImportError("openai package is required for infer_backend=api")
    client = OpenAI(
        api_key='',
        base_url=f"http://127.0.0.1:{port}/v1",
    )
    completion = client.chat.completions.create(
        model = model_name,
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a strict scoring evaluator. "
                    "You must follow the requested output format exactly. "
                    "Refer to the user in third person as 'the user'. "
                    "Do not add explanations, markdown, headers, or extra text."
                ),
            },
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ]
    )
    return completion.choices[0].message.content


def call_llm_no_image_batch(prompts, port, model_name="review_summary_agent", infer_backend="api"):
    if is_local_vllm_enabled(infer_backend):
        llm = _offline_runtime.get("llm")
        if llm is None:
            raise RuntimeError("Offline vLLM runtime is not configured.")
        return llm.generate_texts(
            prompts,
            max_new_tokens=_offline_runtime["max_new_tokens"],
            temperature=0.0,
        )
    return [call_llm_no_image(prompt, port, model_name, infer_backend=infer_backend) for prompt in prompts]
