import ast
import re


_NUMERIC_DESC_KEYS = {
    'latitude',
    'longitude',
    'stars',
    'review_count',
    'is_open',
    'hotel_class',
    'region_id',
}


def check_price_format(price_str):
    if price_str is None:
        return False
    price_str = str(price_str).strip()
    if not price_str or price_str.lower() == 'nan':
        return False
    single_pattern = r'^\$\d+(\.\d+)?$'  # eg. $114.94
    range_pattern = r'^\$\d+(\.\d+)?\s*-\s*\$\d+(\.\d+)?$'  # eg. $74.84 - $175.88
    yelp_level_pattern = r'^[1-4]$'  # Yelp price range level
    return (
        bool(re.fullmatch(single_pattern, price_str))
        or bool(re.fullmatch(range_pattern, price_str))
        or bool(re.fullmatch(yelp_level_pattern, price_str))
    )


def _safe_literal_list(value):
    if value is None:
        return []
    value = str(value).strip()
    if not value or value.lower() == 'nan':
        return []
    try:
        parsed = ast.literal_eval(value)
    except Exception:
        return []
    return parsed if isinstance(parsed, list) else []


def _coerce_numeric_attr(value):
    value = str(value).strip()
    if not value or value.lower() == 'nan':
        return ''
    try:
        num = float(value)
    except ValueError:
        return ''
    if num.is_integer():
        return int(num)
    return num

def extract_attribute_feature(meta_item):
    # 数字类 属性
    title = str(meta_item.get('title', '') or '')
    raw_price = meta_item.get('price', '')
    price = str(raw_price).strip() if check_price_format(raw_price) else ''
    num_feature = {  # 可以动态添加 数字类 属性
        'title': title,
        'price': price
    }
    # 文本类 属性
    text_feature = str()
    brand = str(meta_item.get('brand', '') or '').strip()
    feature = meta_item.get('feature', '')
    description = meta_item.get('description', '')
    if brand:
        text_feature += f"this item's brand is {brand},"
    meta_features = _safe_literal_list(feature)
    descriptions = _safe_literal_list(description)

    if meta_features:
        text_feature += 'the feature of this item includes:\n'
        for idx, meta_feature in enumerate(meta_features):
            text_feature += f'{idx+1}. {meta_feature}\n'

    text_descriptions = []
    for description_item in descriptions:
        description_item = str(description_item).strip()
        if not description_item:
            continue
        if ': ' in description_item:
            key, value = description_item.split(': ', 1)
            key = key.strip()
            value = value.strip()
            if key in _NUMERIC_DESC_KEYS:
                numeric_value = _coerce_numeric_attr(value)
                if numeric_value != '':
                    num_feature[key] = numeric_value
                continue
        text_descriptions.append(description_item)

    if text_descriptions:
        text_feature += "it's description includes: \n"
        for idx, description_item in enumerate(text_descriptions):
            text_feature += f"{idx+1}. {description_item}\n"
    return num_feature, text_feature
