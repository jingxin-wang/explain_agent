from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Iterable, List, Sequence
import gc
import math
import os
import time

from tqdm import tqdm


@dataclass
class VLLMConfig:
    model_path: str
    tensor_parallel_size: int = 1
    gpu_memory_utilization: float = 0.85
    max_model_len: int = 16384
    max_num_seqs: int = 256
    dtype: str = "auto"
    max_images_per_prompt: int = 4
    prompt_keep_ratios: tuple[float, ...] = (1.0, 0.8, 0.6, 0.4, 0.25)
    prompt_token_margin: int = 128
    vision_image_max_side: int = 1280
    vision_image_max_pixels: int = 1024 * 1024


class OfflineTextLLM:
    def __init__(self, config: VLLMConfig):
        try:
            from vllm import LLM
        except ImportError as exc:
            raise ImportError(
                "vLLM is required for --text_infer_backend vllm. "
                "Install it in the current environment first."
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
        cause_msg = str(getattr(exc, "__cause__", "") or "").lower()
        full_msg = f"{msg}\n{cause_msg}"
        return (
            "maximum model length" in full_msg
            or "context length" in full_msg
            or "input tokens" in full_msg
            or "prompt_token_ids" in full_msg
            or "resulting in a maximum input length" in full_msg
            or "mismatch in `image` token count" in full_msg
            or (
                "failed to apply" in full_msg
                and "processor" in full_msg
                and (
                    "truncation" in full_msg
                    or "max_length" in full_msg
                    or "image token count" in full_msg
                )
            )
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

    def _fit_text_prompt_to_budget(self, prompt: str, max_new_tokens: int) -> str:
        max_input_tokens = max(
            1,
            int(self._config.max_model_len) - int(max_new_tokens) - int(self._config.prompt_token_margin),
        )
        token_ids = self._tokenizer.encode(prompt, add_special_tokens=False)
        if len(token_ids) <= max_input_tokens:
            return prompt
        return self._tokenizer.decode(token_ids[:max_input_tokens], skip_special_tokens=False)

    def generate_texts(
        self,
        prompts: Sequence[str],
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
        batch_size: int = 256,
        desc: str = "vLLM",
    ) -> List[str]:
        if not prompts:
            return []

        from vllm import SamplingParams

        outputs: List[str] = []
        progress = tqdm(total=len(prompts), desc=desc)
        try:
            for start in range(0, len(prompts), max(1, batch_size)):
                batch_prompts = list(prompts[start:start + max(1, batch_size)])
                batch_outputs = self._generate_batch_with_retry(
                    batch_prompts,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                )
                outputs.extend(batch_outputs)
                progress.update(len(batch_prompts))
                stats = self.get_last_stats()
                if stats:
                    progress.set_postfix_str(
                        "tok/s in={:.1f} out={:.1f} total={:.1f} cum={:.1f}".format(
                            stats.get("prompt_tok_s", 0.0),
                            stats.get("output_tok_s", 0.0),
                            stats.get("total_tok_s", 0.0),
                            stats.get("cum_total_tok_s", 0.0),
                        )
                    )
        finally:
            progress.close()
        return outputs

    def _generate_batch_with_retry(
        self,
        prompts: Sequence[str],
        *,
        max_new_tokens: int,
        temperature: float,
    ) -> List[str]:
        from vllm import SamplingParams

        params = SamplingParams(
            temperature=temperature,
            max_tokens=max_new_tokens,
            skip_special_tokens=True,
        )
        last_exc: Exception | None = None
        for keep_ratio in self._config.prompt_keep_ratios:
            try:
                chat_prompts = [
                    self._fit_text_prompt_to_budget(
                        self._to_chat_prompt(self._truncate_text(prompt, keep_ratio)),
                        max_new_tokens,
                    )
                    for prompt in prompts
                ]
                prompt_token_count = sum(
                    len(self._tokenizer.encode(prompt, add_special_tokens=False))
                    for prompt in chat_prompts
                )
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
                last_exc = exc
                if self._is_context_too_long_error(exc):
                    continue
                raise
        print(
            "[WARN] Text batch still fails after all keep ratios. "
            "Falling back to per-sample retry and skipping only the problematic samples."
        )
        return self._generate_individual_with_retry(prompts, params, max_new_tokens, last_exc)

    def _generate_individual_with_retry(
        self,
        prompts: Sequence[str],
        params,
        max_new_tokens: int,
        last_exc: Exception | None = None,
    ) -> List[str]:
        outputs: List[str] = []
        skipped = 0
        for prompt in prompts:
            text = self._generate_single_with_retry(prompt, params, max_new_tokens)
            if text is None:
                skipped += 1
                outputs.append("")
            else:
                outputs.append(text)
        if skipped:
            print(f"[WARN] skipped {skipped} text sample(s) due to persistent overlength. last_batch_error={last_exc}")
        return outputs

    def _generate_single_with_retry(self, prompt: str, params, max_new_tokens: int) -> str | None:
        last_exc: Exception | None = None
        for keep_ratio in self._config.prompt_keep_ratios:
            try:
                prompt_text = self._fit_text_prompt_to_budget(
                    self._to_chat_prompt(self._truncate_text(prompt, keep_ratio)),
                    max_new_tokens,
                )
                generated = self._llm.generate([prompt_text], params, use_tqdm=False)
                if generated and getattr(generated[0], "outputs", None):
                    return generated[0].outputs[0].text.strip()
                return ""
            except Exception as exc:
                last_exc = exc
                if self._is_context_too_long_error(exc):
                    continue
                raise
        print(f"[WARN] skip one text sample after retry exhaustion: {last_exc}")
        return None


class OfflineVisionLLM:
    def __init__(self, config: VLLMConfig):
        try:
            from vllm import LLM
        except ImportError as exc:
            raise ImportError(
                "vLLM is required for --vision_infer_backend vllm. "
                "Install it in the current environment first."
            ) from exc
        try:
            from transformers import AutoProcessor
        except ImportError as exc:
            raise ImportError(
                "transformers is required for multimodal vLLM offline inference."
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
            limit_mm_per_prompt={"image": config.max_images_per_prompt},
        )
        self._processor = AutoProcessor.from_pretrained(
            config.model_path,
            trust_remote_code=True,
        )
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
        self._processor = None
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
        cause_msg = str(getattr(exc, "__cause__", "") or "").lower()
        full_msg = f"{msg}\n{cause_msg}"
        return (
            "maximum model length" in full_msg
            or "context length" in full_msg
            or "input tokens" in full_msg
            or "prompt_token_ids" in full_msg
            or "resulting in a maximum input length" in full_msg
            or "mismatch in `image` token count" in full_msg
            or (
                "failed to apply" in full_msg
                and "processor" in full_msg
                and (
                    "truncation" in full_msg
                    or "max_length" in full_msg
                    or "image token count" in full_msg
                )
            )
        )

    def _to_chat_prompt(self, prompt: str, num_images: int) -> str:
        image_parts = [{"type": "image"} for _ in range(max(1, num_images))]
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": image_parts + [{"type": "text", "text": prompt}]},
        ]
        if hasattr(self._processor, "apply_chat_template"):
            try:
                return self._processor.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                )
            except Exception:
                pass
        return prompt

    def _fit_vision_prompt_to_budget(self, prompt: str, max_new_tokens: int) -> str:
        max_input_tokens = max(
            1,
            int(self._config.max_model_len) - int(max_new_tokens) - int(self._config.prompt_token_margin),
        )
        token_ids = self._processor.tokenizer.encode(prompt, add_special_tokens=False)
        if len(token_ids) <= max_input_tokens:
            return prompt
        return self._processor.tokenizer.decode(token_ids[:max_input_tokens], skip_special_tokens=False)

    def _load_image(self, image_url: str):
        try:
            import requests
            from PIL import Image
        except ImportError as exc:
            raise ImportError(
                "requests and pillow are required for multimodal vLLM offline inference."
            ) from exc

        try:
            if os.path.exists(image_url):
                image = Image.open(image_url).convert("RGB")
                return self._resize_image_if_needed(image, Image)
            response = requests.get(image_url, timeout=20)
            response.raise_for_status()
            image = Image.open(BytesIO(response.content)).convert("RGB")
            return self._resize_image_if_needed(image, Image)
        except Exception as exc:
            print(f"[WARN] skip image fetch failed: {image_url} ({exc})")
            return None

    def _resize_image_if_needed(self, image, image_module):
        width, height = image.size
        if width <= 0 or height <= 0:
            return image

        max_side = max(1, int(self._config.vision_image_max_side))
        max_pixels = max(1, int(self._config.vision_image_max_pixels))
        scale_by_side = max_side / max(width, height)
        scale_by_pixels = math.sqrt(max_pixels / float(width * height))
        scale = min(1.0, scale_by_side, scale_by_pixels)
        if scale >= 1.0:
            return image

        new_size = (
            max(1, int(width * scale)),
            max(1, int(height * scale)),
        )
        resampling = getattr(image_module, "Resampling", None)
        if resampling is not None:
            resample_filter = resampling.LANCZOS
        else:
            resample_filter = getattr(image_module, "LANCZOS", getattr(image_module, "BICUBIC"))
        return image.resize(new_size, resample=resample_filter)

    def generate_texts(
        self,
        prompts: Sequence[str],
        image_urls_list: Sequence[Sequence[str]],
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
        batch_size: int = 64,
        desc: str = "vLLM-Vision",
    ) -> List[str]:
        if not prompts:
            return []
        if len(prompts) != len(image_urls_list):
            raise ValueError("prompts and image_urls_list must have the same length")

        from vllm import SamplingParams

        preloaded = []
        load_progress = tqdm(total=len(prompts), desc=f"{desc} load_images")
        try:
            for prompt, image_urls in zip(prompts, image_urls_list):
                valid_urls = [u for u in image_urls if isinstance(u, str) and u.strip()]
                images = [
                    img for img in
                    (self._load_image(url) for url in valid_urls[: self._config.max_images_per_prompt])
                    if img is not None
                ]
                preloaded.append((prompt, images))
                load_progress.update(1)
        finally:
            load_progress.close()

        outputs: List[str] = []
        progress = tqdm(total=len(preloaded), desc=desc)
        try:
            for start in range(0, len(preloaded), max(1, batch_size)):
                batch_preloaded = preloaded[start:start + max(1, batch_size)]
                batch_outputs = self._generate_batch_with_retry(
                    batch_preloaded,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                )
                outputs.extend(batch_outputs)
                progress.update(len(batch_preloaded))
                stats = self.get_last_stats()
                if stats:
                    progress.set_postfix_str(
                        "tok/s in={:.1f} out={:.1f} total={:.1f} cum={:.1f}".format(
                            stats.get("prompt_tok_s", 0.0),
                            stats.get("output_tok_s", 0.0),
                            stats.get("total_tok_s", 0.0),
                            stats.get("cum_total_tok_s", 0.0),
                        )
                    )
        finally:
            progress.close()
        return outputs

    def _generate_batch_with_retry(
        self,
        preloaded: Sequence[tuple[str, list]],
        *,
        max_new_tokens: int,
        temperature: float,
    ) -> List[str]:
        from vllm import SamplingParams

        params = SamplingParams(
            temperature=temperature,
            max_tokens=max_new_tokens,
            skip_special_tokens=True,
        )
        for keep_ratio in self._config.prompt_keep_ratios:
            try:
                inputs = []
                prompt_texts = []
                for prompt, images in preloaded:
                    if not images:
                        inputs.append(None)
                        continue
                    prompt_text = self._fit_vision_prompt_to_budget(
                        self._to_chat_prompt(self._truncate_text(prompt, keep_ratio), len(images)),
                        max_new_tokens,
                    )
                    mm_data = images[0] if len(images) == 1 else images
                    inputs.append(
                        {
                            "prompt": prompt_text,
                            "multi_modal_data": {"image": mm_data},
                        }
                    )
                    prompt_texts.append(prompt_text)
                valid_batch = [x for x in inputs if x is not None]
                generated = []
                if valid_batch:
                    prompt_token_count = sum(
                        len(self._processor.tokenizer.encode(prompt, add_special_tokens=False))
                        for prompt in prompt_texts
                    )
                    start_time = time.perf_counter()
                    generated = self._llm.generate(valid_batch, params, use_tqdm=False)
                    elapsed = max(time.perf_counter() - start_time, 1e-9)
                else:
                    prompt_token_count = 0
                    elapsed = 1e-9
                gen_iter = iter(generated)
                outputs = []
                output_token_count = 0
                for item in inputs:
                    if item is None:
                        outputs.append("")
                    else:
                        out = next(gen_iter)
                        text = ""
                        if getattr(out, "outputs", None):
                            text = out.outputs[0].text
                            token_ids = getattr(out.outputs[0], "token_ids", None)
                            if token_ids is not None:
                                output_token_count += len(token_ids)
                            else:
                                output_token_count += len(self._processor.tokenizer.encode(text, add_special_tokens=False))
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
                    "reqs": len(valid_batch),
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
        print(
            "[WARN] Multimodal batch still fails after all keep ratios. "
            "Falling back to per-sample retry and skipping only the problematic samples."
        )
        return self._generate_individual_with_retry(preloaded, params)

    def _generate_individual_with_retry(self, preloaded: Sequence[tuple[str, list]], params) -> List[str]:
        outputs: List[str] = []
        skipped = 0
        for prompt, images in preloaded:
            if not images:
                outputs.append("")
                continue
            text = self._generate_single_with_retry(prompt, images, params)
            if text is None:
                skipped += 1
                outputs.append("")
            else:
                outputs.append(text)
        if skipped:
            print(f"[WARN] skipped {skipped} multimodal sample(s) due to persistent prompt/image token mismatch or overlength.")
        return outputs

    def _generate_single_with_retry(self, prompt: str, images: list, params) -> str | None:
        mm_data = images[0] if len(images) == 1 else images
        last_exc: Exception | None = None
        for keep_ratio in self._config.prompt_keep_ratios:
            try:
                prompt_text = self._fit_vision_prompt_to_budget(
                    self._to_chat_prompt(self._truncate_text(prompt, keep_ratio), len(images)),
                    params.max_tokens,
                )
                generated = self._llm.generate(
                    [
                        {
                            "prompt": prompt_text,
                            "multi_modal_data": {"image": mm_data},
                        }
                    ],
                    params,
                    use_tqdm=False,
                )
                if generated and getattr(generated[0], "outputs", None):
                    return generated[0].outputs[0].text.strip()
                return ""
            except Exception as exc:
                last_exc = exc
                if self._is_context_too_long_error(exc):
                    continue
                raise
        print(f"[WARN] skip one multimodal sample after retry exhaustion: {last_exc}")
        return None
