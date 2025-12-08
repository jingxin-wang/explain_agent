from item_feature_prompt_template import cn_prompt_template, en_prompt_template
from api_module3 import call_base_llm, call_vision_llm
import random

def extract_image_feature(item_title, image_urls, api_type):
    descriptions = str()
    for idx, image_url in enumerate(image_urls):
        prompt = random.choice(en_prompt_template['image_unerstanding']).format(item_title=item_title)
        feature = call_vision_llm(api_type, prompt, [image_url])
        descriptions += f'{idx+1}. {feature}'
    summary_prompt = random.choice(en_prompt_template['image_summary']).format(item_title=item_title, descriptions=descriptions)
    image_feature = call_base_llm(api_type, summary_prompt)
    return image_feature