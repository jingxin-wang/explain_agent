import pandas as pd
import random

cn_template = {
    'instruction': {
        'text_attribute': [
            '根据提供的物品编号和名称，输出其对应的属性特征。',
            '任务：输入包含物品编号和名称。请基于此信息，生成该物品的属性特征描述。',
            '输入中包含物品的唯一编号及其通用名称。你的目标是提取并输出描述该物品的关键属性特征。',
            '核心要求：输入是物品编号和名称，输出必须是该物品的属性特征。请据此执行。',
            '输入物品的标识（编号）和称谓（名称），输出其内在的属性特征描述。',
        ],
        'review': [
            '基于物品编号和名称，推测该物品在可能的用户评论中可能体现的特征，包括质量感知、用户体验或典型优缺点的合理推测。',
            '输入物品编号和名称，输出该物品在潜在评论中可能显示的特征，包括质量感知、用户体验或典型优缺点的合理推测。',
            '根据物品编号和名称，推断该物品在假设的用户评论中可能被提及的关键特征，包括质量感知、用户体验或典型优缺点的合理推测。',
            '给定物品编号和名称，预测其在可能的评论数据中显现的特征属性，包括质量感知、用户体验或典型优缺点的合理推测。',
            '任务：输入物品编号和名称，输出该物品在潜在用户评论中可能表现出的特征，包括质量感知、用户体验或典型优缺点的合理推测。',
        ],
        'image': [
            '给定物品编号和名称，请你描述该物品可以起到的作用或实现什么功能。',
            '请根据提供的物品编号及其对应名称，详细说明该物品的主要用途或能实现的功能。',
            '你的任务是：针对给出的物品编号和物品名称，生成一段文字，清晰阐述该物品在实际使用中起到的作用或具备的功能。',
            '基于给定的物品编号和物品名称，专注于描述该物品的核心功能和它能解决的实际问题或带来的效果。',
            '请根据物品的编号和名称信息，简要描述此物品的用途，重点说明它能实现什么功能或满足何种需求。',
        ],
    },
    'system': {
        'text_attribute': [
            '物品属性特征的推理任务，用一段清晰流畅的用中文回答我，要求准确自然。',
            '当前任务为物品属性特征的推理分析。请针对输入信息，运用逻辑推理能力，以清晰、流畅、准确且符合自然语言习惯的中文生成最终输出。',
            '推理物品属性特征。请用中文清晰、流畅、准确自然地作答。',
            '对物品的属性特征进行推理判断。请用中文给出清晰、流畅、准确且符合自然表达习惯的答案。',
            '对物品的属性特征进行推理，要求使用中文，确保表达清晰流畅、内容准确、语言自然。',
        ],
        'review': [
            '你的职责是进行合理的物品评论特征推测。在缺乏具体评论内容的情况下，基于常识推断其潜在的核心特征或评价维度。输出必须是一段准确、清晰、流畅自然的中文，并明确体现结论的推断性质。',
            '你的任务是基于物品评论的常见模式进行潜在特征推理。在未提供具体评论内容的前提下，请推断该物品可能具备的特征或用户关注点，并以一段清晰、流畅、准确、自然的中文表述你的推理结论，务必体现其推测性质。',
            '任务：推测物品的潜在评论特征。输出：一段清晰流畅、准确自然的中文，阐述该物品可能被提及的特征或优缺点。注意：无具体评论输入，基于典型模式推理。',
            '你将对某类物品进行评论特征的推断分析。基于对同类评论的普遍理解，提炼其可能反映的关键特性或用户评价倾向。输出为一段逻辑清晰、语言流畅、表达自然的中文推断性总结。',
            '系统指令：执行物品潜在评论特征的推断任务。处理方式：在无具体评论输入的前提下，基于物品类型和常见用户关注点，推断其可能被评价的核心特征。输出规范：生成一段清晰、流畅、准确、自然的中文推断性描述。',
        ],
        'image': [
            '任务简述：完成对指定物品功能与作用的推理分析。交付物要求：一段格式规范、内容清晰、表达流畅、结论准确且语言自然的中文论述报告。',
            '本任务的核心是对指定物品的功能与作用进行推理分析。请基于常识或给定信息，以清晰、流畅、准确且自然的中文段落阐述你的推理过程和结论。',
            '任务目标：推理物品的功能与作用。输出要求：生成一段结构清晰、语言流畅、表述准确自然的中文文本。请专注于构建逻辑链条并输出最终答案。',
            '系统指令：执行物品功能与作用推理任务。输出必须为单一中文段落，具备以下特质：表述清晰无歧义、语言流畅连贯、内容准确反映推理、风格自然不造作。请严格遵循。',
            '在本次交互中，你的角色是进行物品功能与作用的推理。请确保你的最终输出是一段连贯流畅、语言准确自然的中文文字，清晰传达你的推理结果。避免分点或列表形式。',
        ],
    },
}

en_template = {
    'instruction': {
        'text_attribute': [
            'Based on the provided item ID and name, output its corresponding attribute characteristics.',
            "Task: The input contains an item ID and name. Based on this information, generate a description of the item's attribute features.",
            'The input contains the unique identifier of the item and its generic name. Your goal is to extract and output the key attributes that describe the item.',
            'Core requirement: The input consists of the item ID and name, and the output must be the attributes of that item. Execute based on this.',
            "Input the item's identifier (code) and designation (name), and output a description of its intrinsic attributes.",
        ],
        'review': [
            'Based on the item ID and name, speculate on the possible features manifested in potential user reviews, including reasonable inferences about quality perception, user experience, or typical pros/cons.',
            'Input the item ID and name, output a reasonable speculation of features potentially displayed in reviews for that item, including quality perception, user experience, or typical pros and cons.',
            'Based on the item ID and name, infer the key features that might be mentioned in hypothetical user reviews, including perceptions of quality, user experience, or reasonable speculation about typical advantages and disadvantages.',
            "Based on item ID and name, predict it's manifested feature attributes in potential review data, including reasonable speculation on perceived quality, user experience, or typical pros and cons.",
            'Task: Input an item ID and name, then output a reasonable prediction of the characteristics this item might exhibit in potential user reviews. This should include perceived quality, user experience, or typical advantages/disadvantages.',
        ],
        'image': [
            'Given the item ID and name, please describe the function that the item can perform or what purpose it can serve.',
            "Based on the provided item ID and it's corresponding name, specify in detail the main purpose or function of the item.",
            'Your task is: Based on the given item ID and item name, generate a piece of text that clearly describes the role or function this item serves in practical use.',
            "Based on the given item ID and item name, focus on describing the item's core functionality and the practical problems it addresses or benefits it delivers.",
            "Based on the item's ID and name, briefly describe its purpose, focusing on what functionality it can achieve or what needs it can meet.",
        ],
    },
    'system': {
        'text_attribute': [
            'Reasoning task for item attribute features. Provide a clear and fluent response in English, ensuring accuracy and naturalness.',
            'The current task involves reasoning analysis of item attributes and characteristics. For the input information, apply logical reasoning skills to generate the final output that is clear, fluent, accurate, and natural-sounding in English.',
            'Infer the attributes and features of an item. Please respond in English, ensuring clarity, fluency, accuracy, and naturalness.',
            'Make reasoning judgments about the attributes and characteristics of items. Please provide answers in English that are clear, fluent, accurate, and conform to natural expression habits.',
            'Reason about the attribute features of items, requiring the use of English. Ensure the expression is clear and fluent, the content is accurate, and the language is natural.',
        ],
        'review': [
            'Your responsibility is to perform reasonable feature inference for item reviews. In the absence of specific review content, infer its potential underlying core features or evaluation dimensions based on common sense. The output must be an accurate, clear, and naturally fluent paragraph in English, and must clearly indicate the inferential nature of the conclusions.',
            'Your task is to infer potential features based on common patterns in product reviews. Without access to specific review content, deduce the possible characteristics or user concerns of the item, and present your conclusions in a clear, fluent, accurate, and natural English passage that must reflect its speculative nature.',
            'Task: Infer potential review features of an item.\nOutput: A clear, fluent, accurate, and natural English paragraph elaborating on the features or pros/cons the item might be mentioned for.\nNote: No specific review inputs are provided; inference should be based on typical patterns.',
            "You will conduct inferential analysis on the characteristics of reviews for a certain type of item. Based on a general understanding of similar reviews, distill the key attributes they may reflect or users' evaluation tendencies. The output should be a logically structured, fluently expressed, and naturally worded inferential summary in English.",
            'System Command:\nExecute the inference task for potential review features of items.\nProcessing Method:\nWithout specific review input, infer its core features likely to be evaluated based on item type and common user concerns.\nOutput Specification:\nGenerate a clear, fluent, accurate, and natural English inferential description.',
        ],
        'image': [
            'Task Overview: Conduct reasoning analysis on the function and purpose of a specified item.\nDeliverable Requirements: A formal report in English that is well-formatted, clearly articulated, smoothly expressed, accurately concluded, and uses natural language.',
            'The core of this task is to conduct reasoning analysis regarding the function and purpose of specified items. Based on common sense or given information, please articulate your reasoning process and conclusions in a clear, fluent, accurate, and natural English paragraph.',
            'Objective: To deduce the function and purpose of an item.\nOutput Requirements: Generate a well-structured, fluent, accurate, and natural English text. Focus exclusively on building the logical chain and outputting the final answer.',
            'System instruction: Execute the item function and purpose reasoning task. The output must consist of a single English paragraph possessing the following traits: clear and unambiguous expression, smooth and coherent language, content accurately reflecting the reasoning, and a natural, unaffected style. Strictly adhere to these requirements.',
            'In this interaction, your role is to reason about the functions and purposes of items. Ensure your final output is a coherent, fluent paragraph in accurate and natural English, clearly conveying your reasoning. Avoid using bullet points or list formats.',
        ],
    },
}

def get_finetune_data(feature_path, meta_items, type, attribute_start_idx=0, attribute_num=0):
    assert type in ['text_attribute', 'review', 'image']
    if type == 'text_attribute':
        if attribute_num < 0 or attribute_num <= 0:
            raise ValueError('Please assign values to the attribute_start_idx and attribute_num attributes. Requirements: attribute_start_idx >= 0, attribute_num > 0')
        df = pd.read_csv(feature_path, skiprows=attribute_start_idx+1, nrows=attribute_num, names=['item_id', 'feature'])
    else:
        df = pd.read_csv(feature_path)
    finetune_jsons = []
    for _, row in df.iterrows():
        feature = row['feature']
        if pd.isna(feature): continue
        item_id = row['item_id']
        title = meta_items[item_id]['title']
        input = f'item ID: {item_id}\nitem name: {title}'
        finetune_jsons.append({
            'instruction': random.choice(en_template['instruction'][type]),
            'input': input,
            'output': feature,
            'system': random.choice(en_template['system'][type])
        })
    print(f'{type} feature finetune data len: {len(finetune_jsons)}')
    return finetune_jsons