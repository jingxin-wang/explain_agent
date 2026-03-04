from openai import OpenAI
import random
import os
from openai import BadRequestError

base_server_ip = '127.0.0.1'
vision_server_ip = '127.0.0.1'
reasoning_server_ip = '127.0.0.1' # 待定

base_port = 6006
vision_port = 6007
reasoning_port = 6008

api_type_dict = {
    'local': {
        'model': {
            'base': os.getenv('MODULE3_LOCAL_BASE_MODEL', 'module3-base'),
            'vision': os.getenv('MODULE3_LOCAL_VISION_MODEL', 'module3-vision'),
            'reasoning': os.getenv('MODULE3_LOCAL_REASONING_MODEL', 'module3-reasoning')
        },
        'api_keys': ['.'] # 占位
    },
    'qwen': {
        'url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'model': {
            'base': 'qwen-max',
            'vision': 'qwen-vl-max'
        },
        'api_keys': [
            'sk-da08961cf7be40b0bddbdec89979e71c',
            'sk-8a08f0b152824ed2a7f4e12e2b73985b'
        ]
    },
    'deepseek': {
        'url': 'https://api.deepseek.com',
        'model': {
            'base': 'deepseek-chat',
            'reasoning': 'deepseek-reasoner'
        },
        'api_keys': [
            'sk-b5054e1b50fa42bb9b19a2456fcdf319',
            'sk-686d52dcf88b421cb5ee4230c211a229'
        ]
    },
}

_base_model_logged = False
_vision_model_logged = False

def _safe_content_from_completion(completion):
    choices = getattr(completion, "choices", None)
    if not choices:
        return ""
    first = choices[0]
    message = getattr(first, "message", None)
    if message is None:
        return ""
    content = getattr(message, "content", "")
    return content if isinstance(content, str) else ""

def _is_context_too_long_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        'maximum model length' in msg
        or 'context length' in msg
        or 'decoder prompt' in msg
        or 'input tokens' in msg
    )

def _truncate_text(text: str, keep_ratio: float) -> str:
    if not isinstance(text, str):
        return text
    keep_ratio = max(0.1, min(1.0, keep_ratio))
    keep_len = max(1, int(len(text) * keep_ratio))
    return text[:keep_len]

def call_base_llm(api_type, prompt):
    global _base_model_logged
    assert api_type in ['local', 'qwen', 'deepseek']
    model_name = api_type_dict[api_type]['model']['base']
    base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{base_server_ip}:{base_port}/v1'
    if not _base_model_logged:
        print(f"[API] base_llm api_type={api_type}, base_url={base_url}, model={model_name}")
        _base_model_logged = True
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url=base_url,
    )
    for keep_ratio in [1.0, 0.8, 0.6, 0.4, 0.25]:
        try:
            prompt_try = _truncate_text(prompt, keep_ratio)
            completion = client.chat.completions.create(
                model = model_name,
                messages = [
                    {"role": "system", "content": "You are a helpful assistant"},
                    {"role": "user", "content": [{"type": "text", "text": prompt_try}]}
                ],
                temperature=0.01
            )
            return _safe_content_from_completion(completion)
        except BadRequestError as exc:
            if _is_context_too_long_error(exc):
                continue
            raise
    return ""

def call_vision_llm(api_type, prompt, image_urls):
    global _vision_model_logged
    assert api_type in ['qwen', 'local']
    model_name = api_type_dict[api_type]['model']['vision']
    base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{vision_server_ip}:{vision_port}/v1'
    if not _vision_model_logged:
        print(f"[API] vision_llm api_type={api_type}, base_url={base_url}, model={model_name}")
        _vision_model_logged = True
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url=base_url,
    )
    valid_urls = [u for u in image_urls if isinstance(u, str) and u.strip()]
    if not valid_urls:
        return ""

    max_imgs = len(valid_urls)
    candidates = [
        (1.0, max_imgs),
        (0.8, max_imgs),
        (0.6, min(max_imgs, 2)),
        (0.4, 1),
        (0.25, 1),
    ]
    seen = set()
    for keep_ratio, n_img in candidates:
        key = (round(keep_ratio, 2), int(n_img))
        if key in seen:
            continue
        seen.add(key)
        try:
            content = []
            for image_url in valid_urls[:max(1, n_img)]:
                content.append({"type": "image_url", "image_url": {"url": image_url}})
            content.append({"type": "text", "text": _truncate_text(prompt, keep_ratio)})
            completion = client.chat.completions.create(
                model = model_name,
                messages = [
                    {"role": "system", "content": "You are a helpful assistant"},
                    {"role": "user", "content": content}
                ],
                temperature=0.01
            )
            return _safe_content_from_completion(completion)
        except BadRequestError as exc:
            if _is_context_too_long_error(exc):
                continue
            raise
    return ""

def call_reasoning_llm(api_type, prompt):
    assert api_type in ['deepseek', 'local']
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url=api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{reasoning_server_ip}:{reasoning_port}/v1',
    )
    model_name = api_type_dict[api_type]['model']['reasoning']
    for keep_ratio in [1.0, 0.8, 0.6, 0.4, 0.25]:
        try:
            prompt_try = _truncate_text(prompt, keep_ratio)
            completion = client.chat.completions.create(
                model = model_name,
                messages = [
                    {"role": "system", "content": "You are a helpful assistant"},
                    {"role": "user", "content": [{"type": "text", "text": prompt_try}]}
                ],
                temperature=0.01
            )
            return _safe_content_from_completion(completion)
        except BadRequestError as exc:
            if _is_context_too_long_error(exc):
                continue
            raise
    return ""
