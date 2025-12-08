import ast
import re

def check_price_format(price_str):
    single_pattern = r'^\$\d+(\.\d+)?$'  # eg. $114.94
    range_pattern = r'^\$\d+(\.\d+)?\s*-\s*\$\d+(\.\d+)?$'  # eg. $74.84 - $175.88
    return bool(re.fullmatch(single_pattern, price_str)) or bool(re.fullmatch(range_pattern, price_str))

def extract_attribute_feature(meta_item):
    # 数字类 属性
    title = meta_item['title']
    price = meta_item['price'] if check_price_format(meta_item['price']) else ''
    num_feature = {  # 可以动态添加 数字类 属性
        'title': title,
        'price': price
    }
    # 文本类 属性
    text_feature = str()
    if meta_item['brand']:
        text_feature += f"this item's brand is {meta_item['brand']},"
    if meta_item['feature']:
        text_feature += 'the feature of this item includes:\n'
        meta_features = ast.literal_eval(meta_item['feature'])
        for idx, meta_feature in enumerate(meta_features):
            text_feature += f'{idx+1}. {meta_feature}\n'
    if meta_item['description']:
        text_feature += "it's description includes: \n"
        descriptions = ast.literal_eval(meta_item['description'])
        for idx, description in enumerate(descriptions):
            text_feature += f"{idx+1}. {description}\n"
    return num_feature, text_feature