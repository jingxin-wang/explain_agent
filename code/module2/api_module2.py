from openai import OpenAI
import random
import re

base_server_ip = '192.168.12.12'
vision_server_ip = '192.168.12.11'
reasoning_server_ip = '192.168.12.11'  # L40S-1运行推理模型

base_port = 6006
vision_port = 6007
reasoning_port = 6008

api_type_dict = {
    'local': {
        'model': {
            'base': 'Qwen/Qwen2.5-7B-Instruct',
            'vision': 'Qwen/Qwen2.5-VL-7B-Instruct',
            'reasoning': 'deepseek-ai/DeepSeek-R1-Distill-Qwen-7B',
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

def call_base_llm(api_type, prompt):
    assert api_type in ['local', 'qwen', 'deepseek']
    client = OpenAI(
        api_key = random.choice(api_type_dict[api_type]['api_keys']),
        base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{base_server_ip}:{base_port}/v1',
    )
    completion = client.chat.completions.create(
        model = api_type_dict[api_type]['model']['base'],
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]},
        ]
    )
    return completion.choices[0].message.content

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
    assert api_type in ['deepseek', 'local']
    client = OpenAI(
        api_key=random.choice(api_type_dict[api_type]['api_keys']),
        base_url = api_type_dict[api_type]['url'] if api_type != 'local' else f'http://{reasoning_server_ip}:{reasoning_port}/v1',
    )
    completion = client.chat.completions.create(
        model = api_type_dict[api_type]['model']['reasoning'],
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]},
        ],
        stream=False
    )
    # 获取思维链逻辑
    response = completion.choices[0].message.content
    pattern = r'<think>(.*?)</think>(.*)'
    match = re.search(pattern, response, re.DOTALL)
    if match:
        thought = match.group(1).strip()
        answer = match.group(2).strip()
        return thought, answer
    else:
        return "", response