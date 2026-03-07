from openai import OpenAI
import random
import re
import os

from vllm_offline import OfflineTextLLM, VLLMConfig

base_server_ip = '127.0.0.1'
vision_server_ip = '127.0.0.1'
reasoning_server_ip = '127.0.0.1'  # L40S-1运行推理模型

base_port = 6006
vision_port = 6007
reasoning_port = 6008

api_type_dict = {
    'local': {
        'model': {
            # Align with vLLM --served-model-name by default.
            # Can still be overridden by environment variables.
            'base': os.getenv('MODULE2_LOCAL_BASE_MODEL', 'module2-base'),
            'vision': os.getenv('MODULE2_LOCAL_VISION_MODEL', 'module2-vision'),
            'reasoning': os.getenv('MODULE2_LOCAL_REASONING_MODEL', 'module2-reasoning'),
        },
        'api_keys': ['.'] # 占位
    },
    'qwen': {
        'url': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
        'model': {
            'base': 'qwen-max',
            'vision': 'qwen-vl-max',
        },
        'api_keys': [
            'sk-da08961cf7be40b0bddbdec89979e71c',
            'sk-8a08f0b152824ed2a7f4e12e2b73985b'
        ],
    },
    'deepseek': {
        'url': 'https://api.deepseek.com',
        'model': {
            'base': 'deepseek-chat',
            'reasoning': 'deepseek-reasoner',
        },
        'api_keys': [
            'sk-b5054e1b50fa42bb9b19a2456fcdf319',
            'sk-686d52dcf88b421cb5ee4230c211a229',
        ],
    },
}

_base_model_logged = False
_reasoning_model_logged = False
_offline_runtime = {
    'enabled': False,
    'base_model_path': '',
    'reasoning_model_path': '',
    'tensor_parallel_size': 1,
    'gpu_memory_utilization': 0.85,
    'max_model_len': 4096,
    'max_num_seqs': 256,
    'dtype': 'auto',
    'base_max_tokens': 8,
    'reasoning_max_tokens': 256,
}
_offline_base_llm = None
_offline_reasoning_llm = None


def configure_local_vllm(
    *,
    enabled,
    base_model_path='',
    reasoning_model_path='',
    tensor_parallel_size=1,
    gpu_memory_utilization=0.85,
    max_model_len=4096,
    max_num_seqs=256,
    dtype='auto',
    base_max_tokens=8,
    reasoning_max_tokens=256,
):
    global _offline_runtime
    _offline_runtime = {
        'enabled': bool(enabled),
        'base_model_path': base_model_path,
        'reasoning_model_path': reasoning_model_path or base_model_path,
        'tensor_parallel_size': tensor_parallel_size,
        'gpu_memory_utilization': gpu_memory_utilization,
        'max_model_len': max_model_len,
        'max_num_seqs': max_num_seqs,
        'dtype': dtype,
        'base_max_tokens': base_max_tokens,
        'reasoning_max_tokens': reasoning_max_tokens,
    }


def _build_vllm_config(model_path):
    return VLLMConfig(
        model_path=model_path,
        tensor_parallel_size=_offline_runtime['tensor_parallel_size'],
        gpu_memory_utilization=_offline_runtime['gpu_memory_utilization'],
        max_model_len=_offline_runtime['max_model_len'],
        max_num_seqs=_offline_runtime['max_num_seqs'],
        dtype=_offline_runtime['dtype'],
    )


def _get_offline_base_llm():
    global _offline_base_llm
    if _offline_base_llm is None:
        model_path = _offline_runtime['base_model_path']
        if not model_path:
            raise ValueError('--vllm_model_path is required when module2 text backend is vllm.')
        print(f"[vLLM] init module2 base model: {model_path}")
        _offline_base_llm = OfflineTextLLM(_build_vllm_config(model_path))
    return _offline_base_llm


def _get_offline_reasoning_llm():
    global _offline_reasoning_llm
    if _offline_reasoning_llm is None:
        model_path = _offline_runtime['reasoning_model_path']
        if not model_path:
            raise ValueError(
                '--vllm_reasoning_model_path or --vllm_model_path is required when module2 text backend is vllm.'
            )
        print(f"[vLLM] init module2 reasoning model: {model_path}")
        _offline_reasoning_llm = OfflineTextLLM(_build_vllm_config(model_path))
    return _offline_reasoning_llm


def warmup_local_vllm(api_type, stage):
    assert stage in ['base', 'reasoning']
    if not is_local_vllm_enabled(api_type):
        return
    if stage == 'base':
        _get_offline_base_llm()
    else:
        _get_offline_reasoning_llm()


def close_local_vllm():
    global _offline_base_llm, _offline_reasoning_llm
    for llm in (_offline_base_llm, _offline_reasoning_llm):
        if llm is not None:
            llm.close()
    _offline_base_llm = None
    _offline_reasoning_llm = None


def is_local_vllm_enabled(api_type):
    return api_type == 'local' and _offline_runtime['enabled']


def _normalize_reasoning_text(text):
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text).strip()


def _should_drop_reasoning_output(*, response_text, completion_tokens=None, token_counter=None):
    max_tokens = int(_offline_runtime.get('reasoning_max_tokens', 0) or 0)
    if max_tokens <= 0:
        return False
    if completion_tokens is not None:
        try:
            return int(completion_tokens) > max_tokens
        except Exception:
            pass
    if token_counter is not None and isinstance(response_text, str):
        try:
            return int(token_counter(response_text)) > max_tokens
        except Exception:
            pass
    return False


def _parse_reasoning_output(response):
    if not isinstance(response, str):
        return "", ""
    text = response.strip()
    pattern = r'<think>(.*?)</think>(.*)'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        thought = _normalize_reasoning_text(match.group(1).strip())
        answer = _normalize_reasoning_text(match.group(2).strip())
        return thought, answer
    if "</think>" in text:
        left, right = text.split("</think>", 1)
        thought = _normalize_reasoning_text(left.replace("<think>", "").strip())
        answer = _normalize_reasoning_text(right.strip())
        return thought, answer
    return "", _normalize_reasoning_text(text)

def call_base_llm(api_type, prompt):
    global _base_model_logged
    assert api_type in ['local', 'qwen', 'deepseek']
    if api_type == 'local' and _offline_runtime['enabled']:
        return _get_offline_base_llm().generate_text(
            prompt,
            max_new_tokens=_offline_runtime['base_max_tokens'],
            temperature=0.0,
        )
    model_name = api_type_dict[api_type]['model']['base']
    base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{base_server_ip}:{base_port}/v1'
    if not _base_model_logged:
        print(f"[API] base_llm api_type={api_type}, base_url={base_url}, model={model_name}")
        _base_model_logged = True
    client = OpenAI(
        api_key = random.choice(api_type_dict[api_type]['api_keys']),
        base_url = base_url,
    )
    completion = client.chat.completions.create(
        model = model_name,
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]},
        ]
    )
    return completion.choices[0].message.content


def call_base_llm_batch(api_type, prompts):
    assert api_type in ['local', 'qwen', 'deepseek']
    if not prompts:
        return []
    if is_local_vllm_enabled(api_type):
        return _get_offline_base_llm().generate_texts(
            prompts,
            max_new_tokens=_offline_runtime['base_max_tokens'],
            temperature=0.0,
        )
    return [call_base_llm(api_type, prompt) for prompt in prompts]

def call_vision_llm(api_type, prompt, image_urls):
    assert api_type in ['qwen', 'local']
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{vision_server_ip}:{vision_port}/v1',
    )
    content = []
    for image_url in image_urls:
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    content.append({"type": "text", "text": prompt})
    completion = client.chat.completions.create(
        model = api_type_dict[api_type]['model']['vision'],
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": content},
        ]
    )
    return completion.choices[0].message.content

def call_reasoning_llm(api_type, prompt):
    global _reasoning_model_logged
    assert api_type in ['deepseek', 'local']
    if api_type == 'local' and _offline_runtime['enabled']:
        llm = _get_offline_reasoning_llm()
        response = llm.generate_text(
            prompt,
            max_new_tokens=_offline_runtime['reasoning_max_tokens'],
            temperature=0.01,
        )
        if _should_drop_reasoning_output(
            response_text=response,
            token_counter=llm.count_text_tokens,
        ):
            return "", ""
        return _parse_reasoning_output(response)
    model_name = api_type_dict[api_type]['model']['reasoning']
    base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{reasoning_server_ip}:{reasoning_port}/v1'
    if not _reasoning_model_logged:
        print(f"[API] reasoning_llm api_type={api_type}, base_url={base_url}, model={model_name}")
        _reasoning_model_logged = True
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url = base_url,
    )
    completion = client.chat.completions.create(
        model = model_name,
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]},
        ],
        stream=False
    )
    # 获取思维链逻辑
    response = completion.choices[0].message.content
    usage = getattr(completion, "usage", None)
    completion_tokens = getattr(usage, "completion_tokens", None)
    if _should_drop_reasoning_output(
        response_text=response,
        completion_tokens=completion_tokens,
    ):
        return "", ""
    return _parse_reasoning_output(response)


def call_reasoning_llm_batch(api_type, prompts):
    assert api_type in ['deepseek', 'local']
    if not prompts:
        return []
    if is_local_vllm_enabled(api_type):
        llm = _get_offline_reasoning_llm()
        responses = llm.generate_texts(
            prompts,
            max_new_tokens=_offline_runtime['reasoning_max_tokens'],
            temperature=0.01,
        )
        outputs = []
        for response in responses:
            if _should_drop_reasoning_output(
                response_text=response,
                token_counter=llm.count_text_tokens,
            ):
                outputs.append(("", ""))
            else:
                outputs.append(_parse_reasoning_output(response))
        return outputs
    return [call_reasoning_llm(api_type, prompt) for prompt in prompts]
