from __future__ import annotations

from dataclasses import dataclass
import gc
from typing import List, Sequence


@dataclass
class VLLMConfig:
    model_path: str
    tensor_parallel_size: int = 1
    gpu_memory_utilization: float = 0.85
    max_model_len: int = 4096
    max_num_seqs: int = 256
    dtype: str = "auto"
    prompt_keep_ratios: tuple[float, ...] = (1.0, 0.8, 0.6, 0.4, 0.25)


class OfflineTextLLM:
    def __init__(self, config: VLLMConfig):
        try:
            from vllm import LLM
        except ImportError as exc:
            raise ImportError(
                "vLLM is required for --text_infer_backend vllm. Install it first."
            ) from exc

        self._config = config
        self._llm = LLM(
            model=config.model_path,
            tensor_parallel_size=config.tensor_parallel_size,
            gpu_memory_utilization=config.gpu_memory_utilization,
            max_model_len=config.max_model_len,
            max_num_seqs=config.max_num_seqs,
            dtype=config.dtype,
            trust_remote_code=True,
        )
        self._tokenizer = self._llm.get_tokenizer()

    def close(self) -> None:
        llm = getattr(self, "_llm", None)
        if llm is None:
            return
        try:
            llm_engine = getattr(llm, "llm_engine", None)
            engine_core = getattr(llm_engine, "engine_core", None)
            shutdown = getattr(engine_core, "shutdown", None)
            if callable(shutdown):
                shutdown()
        except Exception:
            pass
        self._llm = None
        self._tokenizer = None
        gc.collect()

    @staticmethod
    def _truncate_text(text: str, keep_ratio: float) -> str:
        if not isinstance(text, str):
            return text
        keep_ratio = max(0.1, min(1.0, keep_ratio))
        keep_len = max(1, int(len(text) * keep_ratio))
        return text[:keep_len]

    @staticmethod
    def _is_context_too_long_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        return (
            "maximum model length" in msg
            or "context length" in msg
            or "input tokens" in msg
            or "prompt_token_ids" in msg
            or "resulting in a maximum input length" in msg
        )

    def _to_chat_prompt(self, prompt: str) -> str:
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": prompt},
        ]
        if hasattr(self._tokenizer, "apply_chat_template"):
            try:
                return self._tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                )
            except Exception:
                pass
        return prompt

    def generate_texts(
        self,
        prompts: Sequence[str],
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
    ) -> List[str]:
        if not prompts:
            return []

        from vllm import SamplingParams

        params = SamplingParams(
            temperature=temperature,
            max_tokens=max_new_tokens,
            skip_special_tokens=True,
        )
        for keep_ratio in self._config.prompt_keep_ratios:
            try:
                chat_prompts = [
                    self._to_chat_prompt(self._truncate_text(prompt, keep_ratio))
                    for prompt in prompts
                ]
                batch_outputs = self._llm.generate(chat_prompts, params, use_tqdm=False)
                outputs = []
                for out in batch_outputs:
                    text = ""
                    if getattr(out, "outputs", None):
                        text = out.outputs[0].text
                    outputs.append(text.strip())
                return outputs
            except Exception as exc:
                if self._is_context_too_long_error(exc):
                    continue
                raise
        raise RuntimeError(
            "Prompt is still too long after applying keep ratios: "
            f"{self._config.prompt_keep_ratios}"
        )

    def generate_text(
        self,
        prompt: str,
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
    ) -> str:
        outputs = self.generate_texts(
            [prompt],
            max_new_tokens=max_new_tokens,
            temperature=temperature,
        )
        return outputs[0] if outputs else ""

    def count_text_tokens(self, text: str) -> int:
        tokenizer = getattr(self, "_tokenizer", None)
        if tokenizer is None or not isinstance(text, str):
            return 0
        try:
            return len(tokenizer.encode(text, add_special_tokens=False))
        except Exception:
            try:
                return len(tokenizer.encode(text))
            except Exception:
                return 0
