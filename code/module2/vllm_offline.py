from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import List, Sequence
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
    vision_image_max_side: int = 1280
    vision_image_max_pixels: int = 1024 * 1024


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
        self._last_stats = {}
        self._cum_prompt_tokens = 0
        self._cum_output_tokens = 0
        self._cum_elapsed = 0.0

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
        self._last_stats = {}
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

    def generate_texts(
        self,
        prompts: Sequence[str],
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
        batch_size: int = 256,
        desc: str = "vLLM",
        show_progress: bool = True,
    ) -> List[str]:
        if not prompts:
            return []

        outputs: List[str] = []
        progress = tqdm(total=len(prompts), desc=desc, disable=(not show_progress))
        try:
            for start in range(0, len(prompts), max(1, batch_size)):
                batch_prompts = list(prompts[start:start + max(1, batch_size)])
                t0 = time.perf_counter()
                batch_outputs = self._generate_batch_with_retry(
                    batch_prompts,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                )
                elapsed = max(time.perf_counter() - t0, 1e-6)
                prompt_tokens = sum(self.count_text_tokens(p) for p in batch_prompts)
                output_tokens = sum(self.count_text_tokens(t) for t in batch_outputs)
                self._update_stats(prompt_tokens, output_tokens, elapsed)
                outputs.extend(batch_outputs)
                progress.update(len(batch_prompts))
                if show_progress:
                    stats = self.get_last_stats()
                    if stats:
                        progress.set_postfix_str(
                            f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                            f"out={stats.get('output_tok_s', 0.0):.0f} "
                            f"total={stats.get('total_tok_s', 0.0):.0f} "
                            f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                        )
        finally:
            progress.close()
        return outputs

    def _update_stats(self, prompt_tokens: int, output_tokens: int, elapsed: float) -> None:
        self._cum_prompt_tokens += int(prompt_tokens)
        self._cum_output_tokens += int(output_tokens)
        self._cum_elapsed += float(elapsed)
        total_tokens = int(prompt_tokens) + int(output_tokens)
        cum_total_tokens = self._cum_prompt_tokens + self._cum_output_tokens
        self._last_stats = {
            "prompt_tokens": int(prompt_tokens),
            "output_tokens": int(output_tokens),
            "total_tokens": total_tokens,
            "elapsed": float(elapsed),
            "prompt_tok_s": float(prompt_tokens) / elapsed if elapsed > 0 else 0.0,
            "output_tok_s": float(output_tokens) / elapsed if elapsed > 0 else 0.0,
            "total_tok_s": float(total_tokens) / elapsed if elapsed > 0 else 0.0,
            "cum_prompt_tokens": self._cum_prompt_tokens,
            "cum_output_tokens": self._cum_output_tokens,
            "cum_elapsed": self._cum_elapsed,
            "cum_total_tok_s": float(cum_total_tokens) / self._cum_elapsed if self._cum_elapsed > 0 else 0.0,
        }

    def get_last_stats(self) -> dict:
        return dict(self._last_stats)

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
            "Prompt is still too long after applying all configured keep ratios: "
            f"{self._config.prompt_keep_ratios}"
        )

    def generate_text(
        self,
        prompt: str,
        *,
        max_new_tokens: int,
        temperature: float = 0.01,
        show_progress: bool = False,
    ) -> str:
        outputs = self.generate_texts(
            [prompt],
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            batch_size=1,
            show_progress=show_progress,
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


class OfflineVisionLLM:
    def __init__(self, config: VLLMConfig):
        try:
            from vllm import LLM
        except ImportError as exc:
            raise ImportError(
                "vLLM is required for --vision_infer_backend vllm. Install it first."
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
        self._tokenizer = getattr(self._processor, "tokenizer", None)
        self._last_stats = {}
        self._cum_prompt_tokens = 0
        self._cum_output_tokens = 0
        self._cum_elapsed = 0.0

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
        self._tokenizer = None
        self._last_stats = {}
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

        preloaded = []
        load_progress = tqdm(total=len(prompts), desc=f"{desc} load_images")
        try:
            for prompt, image_urls in zip(prompts, image_urls_list):
                valid_urls = [u for u in image_urls if isinstance(u, str) and u.strip()]
                images = [
                    img
                    for img in (self._load_image(url) for url in valid_urls[: self._config.max_images_per_prompt])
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
                t0 = time.perf_counter()
                batch_outputs = self._generate_batch_with_retry(
                    batch_preloaded,
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                )
                elapsed = max(time.perf_counter() - t0, 1e-6)
                prompt_tokens = sum(self.count_text_tokens(prompt) for prompt, _ in batch_preloaded)
                output_tokens = sum(self.count_text_tokens(text) for text in batch_outputs)
                self._update_stats(prompt_tokens, output_tokens, elapsed)
                outputs.extend(batch_outputs)
                progress.update(len(batch_preloaded))
                stats = self.get_last_stats()
                if stats:
                    progress.set_postfix_str(
                        f"tok/s in={stats.get('prompt_tok_s', 0.0):.0f} "
                        f"out={stats.get('output_tok_s', 0.0):.0f} "
                        f"total={stats.get('total_tok_s', 0.0):.0f} "
                        f"cum={stats.get('cum_total_tok_s', 0.0):.0f}"
                    )
        finally:
            progress.close()
        return outputs

    def _update_stats(self, prompt_tokens: int, output_tokens: int, elapsed: float) -> None:
        self._cum_prompt_tokens += int(prompt_tokens)
        self._cum_output_tokens += int(output_tokens)
        self._cum_elapsed += float(elapsed)
        total_tokens = int(prompt_tokens) + int(output_tokens)
        cum_total_tokens = self._cum_prompt_tokens + self._cum_output_tokens
        self._last_stats = {
            "prompt_tokens": int(prompt_tokens),
            "output_tokens": int(output_tokens),
            "total_tokens": total_tokens,
            "elapsed": float(elapsed),
            "prompt_tok_s": float(prompt_tokens) / elapsed if elapsed > 0 else 0.0,
            "output_tok_s": float(output_tokens) / elapsed if elapsed > 0 else 0.0,
            "total_tok_s": float(total_tokens) / elapsed if elapsed > 0 else 0.0,
            "cum_prompt_tokens": self._cum_prompt_tokens,
            "cum_output_tokens": self._cum_output_tokens,
            "cum_elapsed": self._cum_elapsed,
            "cum_total_tok_s": float(cum_total_tokens) / self._cum_elapsed if self._cum_elapsed > 0 else 0.0,
        }

    def get_last_stats(self) -> dict:
        return dict(self._last_stats)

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
                for prompt, images in preloaded:
                    if not images:
                        inputs.append(None)
                        continue
                    mm_data = images[0] if len(images) == 1 else images
                    inputs.append(
                        {
                            "prompt": self._to_chat_prompt(self._truncate_text(prompt, keep_ratio), len(images)),
                            "multi_modal_data": {"image": mm_data},
                        }
                    )
                valid_batch = [x for x in inputs if x is not None]
                generated = []
                if valid_batch:
                    generated = self._llm.generate(valid_batch, params, use_tqdm=False)
                gen_iter = iter(generated)
                outputs = []
                for item in inputs:
                    if item is None:
                        outputs.append("")
                    else:
                        out = next(gen_iter)
                        text = ""
                        if getattr(out, "outputs", None):
                            text = out.outputs[0].text
                        outputs.append(text.strip())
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
                generated = self._llm.generate(
                    [
                        {
                            "prompt": self._to_chat_prompt(self._truncate_text(prompt, keep_ratio), len(images)),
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
