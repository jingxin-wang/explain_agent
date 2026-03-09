from __future__ import annotations

from dataclasses import dataclass
import time
from typing import List, Sequence
import gc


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
                "vLLM is required for --text_infer_backend vllm. Install it in the current environment first."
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
        self._stats_batches = 0
        self._stats_prompt_tokens = 0
        self._stats_output_tokens = 0
        self._stats_elapsed = 0.0
        self._last_stats = {}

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

    def get_last_stats(self) -> dict:
        return dict(self._last_stats)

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

    def generate_text(self, prompt: str, *, max_new_tokens: int, temperature: float = 0.01) -> str:
        return self.generate_texts([prompt], max_new_tokens=max_new_tokens, temperature=temperature)[0]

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
                prompt_token_count = sum(len(self._tokenizer.encode(prompt, add_special_tokens=False)) for prompt in chat_prompts)
                start_time = time.perf_counter()
                batch_outputs = self._llm.generate(chat_prompts, params, use_tqdm=False)
                elapsed = max(time.perf_counter() - start_time, 1e-9)
                outputs = []
                output_token_count = 0
                for out in batch_outputs:
                    text = ""
                    if getattr(out, "outputs", None):
                        text = out.outputs[0].text
                        token_ids = getattr(out.outputs[0], "token_ids", None)
                        if token_ids is not None:
                            output_token_count += len(token_ids)
                        else:
                            output_token_count += len(self._tokenizer.encode(text, add_special_tokens=False))
                    outputs.append(text.strip())
                self._stats_batches += 1
                self._stats_prompt_tokens += prompt_token_count
                self._stats_output_tokens += output_token_count
                self._stats_elapsed += elapsed
                prompt_tok_s = prompt_token_count / elapsed
                output_tok_s = output_token_count / elapsed
                total_tok_s = (prompt_token_count + output_token_count) / elapsed
                cum_total_tok_s = (self._stats_prompt_tokens + self._stats_output_tokens) / max(self._stats_elapsed, 1e-9)
                self._last_stats = {
                    "batch": self._stats_batches,
                    "reqs": len(prompts),
                    "prompt_tokens": prompt_token_count,
                    "output_tokens": output_token_count,
                    "elapsed": elapsed,
                    "prompt_tok_s": prompt_tok_s,
                    "output_tok_s": output_tok_s,
                    "total_tok_s": total_tok_s,
                    "cum_total_tok_s": cum_total_tok_s,
                }
                return outputs
            except Exception as exc:
                if self._is_context_too_long_error(exc):
                    continue
                raise
        raise RuntimeError(
            "Prompt is still too long after applying all configured keep ratios: "
            f"{self._config.prompt_keep_ratios}"
        )
