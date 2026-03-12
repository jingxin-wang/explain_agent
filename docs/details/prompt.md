# 模块2
## 1. review 阶段1
single_review_interest_no_image:

1. Extract the reusable user preference signal revealed by the review below. Output only the preference description itself, written as a natural and coherent English description without bullet points or extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output plain sentiment, overall quality judgments, purchase or rental advice, summary verdicts such as 'good' or 'worth buying', or one-off item-specific judgments that do not generalize beyond this item. Focus on stable, transferable preferences such as favored qualities, styles, functions, use cases, themes, tones, design traits, performance characteristics, or other product or content attributes when they are supported by the review. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

2. Infer the user's reusable interest signal from the review below. Return only the interest description itself, written as a fluent and coherent English description without meta commentary. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output raw sentiment, recommendation language, usage advice, or a one-time opinion about this specific item. Keep only a reusable preference that could transfer to similar items, such as preferences about style, quality, function, use case, theme, tone, design, performance, or other stable attributes when supported by the review. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

3. State the reusable user preference implied by the review below. Output only the preference content itself as a natural English description, without extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output emotional reactions, generic judgments, purchase suggestions, or item-specific conclusions that cannot generalize. Keep only a transferable preference signal supported by the review, such as a preference about quality, style, function, use case, theme, tone, design, performance, or comparable attributes. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

4. Read the review below and identify the reusable user preference it supports. Output only the preference itself as a natural English description, without bullet points or extra explanation. Use English only. Output English only ASCII text. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Exclude plain sentiment, recommendation language, purchase advice, and item-specific verdicts that do not transfer beyond this item. Keep only stable preference evidence supported by the review. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

5. Based on the review below, describe only the user's stable and transferable preference signal. Output one natural English preference description and nothing else. Use English only. Output English only ASCII text. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output generic praise, summary verdicts, recommendation language, or one-time reactions about this specific item. Keep only a reusable preference supported by the review. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

## 2. review 阶段2
single_review_interest_with_image：

1. Extract the reusable user preference signal revealed jointly by the review and its attached images below. Output only the preference description itself, written as a natural and coherent English description without bullet points or extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output plain sentiment, overall quality judgments, purchase or rental advice, summary verdicts such as 'good' or 'worth buying', or one-off item-specific judgments that do not generalize beyond this item. Focus on stable, transferable preferences such as favored qualities, styles, functions, use cases, themes, tones, design traits, visual preferences, performance characteristics, or other product or content attributes when they are supported by the review and images. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

2. Infer the user's reusable interest signal from the review and attached images below. Return only the interest description itself, written as a fluent and coherent English description without meta commentary. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output raw sentiment, recommendation language, usage advice, or a one-time opinion about this specific item. Keep only a reusable preference that could transfer to similar items, such as preferences about style, quality, function, use case, theme, tone, design, visual presentation, performance, or other stable attributes when supported by the review and images. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

3. State the reusable user preference implied by the review and attached images below. Output only the preference content itself as a natural English description, without extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output emotional reactions, generic judgments, purchase suggestions, or item-specific conclusions that cannot generalize. Keep only a transferable preference signal supported by the review and images, such as a preference about quality, style, function, use case, theme, tone, design, visual presentation, performance, or comparable attributes. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

4. Read the review and attached images below and identify the reusable user preference they jointly support. Output only the preference itself as a natural English description, without bullet points or extra explanation. Use English only. Output English only ASCII text. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Exclude sentiment, recommendation language, purchase advice, and item-specific verdicts. Keep only stable, transferable preference evidence supported by the review and images. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

5. Based on the review and attached images below, describe only the user's stable and transferable preference signal. Output one natural English preference description and nothing else. Use English only. Output English only ASCII text. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output generic praise, recommendation language, or one-time reactions about this specific item. Keep only a reusable preference supported by the review and images. If no reusable preference is clearly supported, output: N/A

[Item]
{item_title}

[Review]
{review}

## 3. review 阶段2
review_interest_from_signals：

1. Group the recurring, stable user preferences already present in the extracted signals below. Use English only. Do not reproduce any non-English text from the signals. Do not introduce any new topic, scenario, hobby, brand preference, or product category that is not explicitly supported by the provided signals. Prefer recurring and transferable preferences over one-off details, isolated item-specific facts, purchase suggestions, or generic quality judgments. Output each clearly supported stable preference on its own line using the format interest_1: ..., interest_2: ..., and so on.

[Signals]
{reviews}

2. Merge the extracted user-preference signals below into stable interest lines. Use English only. Do not reproduce any non-English text from the signals. Stay strictly grounded in the provided signals and do not invent any new subject beyond them. Keep only stable, reusable preferences that could transfer across similar items or content. Drop outlier details that appear only once, narrow item-specific conclusions, purchase advice, and generic judgments such as good quality or worth buying. Output every clearly supported stable preference as a separate line in the format interest_1: ..., interest_2: ..., and so on.

[Signals]
{reviews}

3. Read the extracted user-preference signals below and produce a conservative multi-line summary of stable user interests. Use English only. Do not reproduce any non-English text from the signals. Keep every stable preference that is directly repeated or clearly supported by multiple signals, and write each one on its own line as interest_1: ..., interest_2: ..., etc. Ignore isolated named items, one-off use cases, speculative interpretations, purchase suggestions, and generic evaluation-only statements.

[Signals]
{reviews}

4. Summarize the extracted preference signals below into stable user-interest lines. Use English only. Keep only recurring or clearly reusable preferences that are explicitly supported by the signals. Do not introduce new categories, inferred hobbies, or unsupported product preferences. Write each retained preference on its own line in the format interest_1: ..., interest_2: ..., and so on.

[Signals]
{reviews}

5. Consolidate the extracted preference signals below into a grounded multi-line description of stable user interests. Use English only. Preserve only supported, transferable preferences and remove isolated, item-specific, or recommendation-like details. Format the final answer as interest_1: ..., interest_2: ..., etc., with one stable preference per line.

[Signals]
{reviews}

# 模块3
## 1. review 阶段1
single_review_no_image：

1. Extract the reusable item-side feature signal supported by the review below. Output only the feature description itself, written as a natural and coherent English description without bullet points or extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output plain sentiment, overall quality judgments, purchase comments, delivery comments, recommendation language, or one-off reactions that do not describe the item itself. Focus only on transferable item-side characteristics supported by the review, such as design, structure, components, materials, functionality, format, style, content attributes, technical traits, visual presentation, or other persistent properties. Do not write ultra-short label fragments. Do not rewrite or summarize the whole review. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review mainly expresses opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

2. Infer the reusable item features supported by the review below. Return only the feature description itself, written as a fluent and coherent English description without meta commentary. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output raw sentiment, recommendation language, delivery comments, seller comments, or a one-time opinion about this specific purchase. Keep only stable item-side characteristics that could transfer across similar items, such as design, build, function, format, included elements, technical traits, content traits, visual traits, or other persistent properties when supported by the review. Do not output very short tag-like fragments, and do not turn the answer into a long review summary. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review mainly expresses opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

3. State the item features implied by the review below. Output only the feature content itself as a natural English description, without extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not output emotional reactions, generic judgments, purchase advice, delivery feedback, or comments that are external to the item itself. Keep only stable item-side characteristics supported by the review, such as materials, structure, included elements, functionality, style, content attributes, technical traits, visual traits, or comparable persistent features. Do not output ultra-short fragments or a full review-style recap. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review mainly expresses opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

4. Read the review below and extract only the stable features of the item. Output the result as one coherent English feature description with no bullet points and no extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Exclude sentiment, praise or criticism, purchase or delivery details, and generic statements unless they are tied to a concrete item-side feature. Keep only reusable item-side characteristics supported by the review. Do not output short keyword fragments, and do not produce a long review retelling. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review mainly expresses opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

5. Based on the review below, describe only the item's stable characteristics. The output must be a single coherent English description of item-side features, without bullet points, numbered lists, summaries, or extra explanation. Use English only. Do not reproduce any non-English text from the review. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review. Do not include recommendation language, overall judgments, delivery comments, seller comments, or one-off reactions. Keep only transferable item-side characteristics such as design, materials, structure, format, functionality, included elements, content traits, technical traits, visual traits, or similar persistent properties supported by the review. Do not output label-like fragments or an overly long review summary. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review mainly expresses opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}


## 2. review 阶段2
single_review_with_image：

1. Extract the reusable item-side feature signal supported jointly by the review and images below. Output only the feature description itself, written as a natural and coherent English description without bullet points or extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output plain sentiment, overall quality judgments, purchase comments, delivery comments, recommendation language, or one-off reactions that do not describe the item itself. Focus only on transferable item-side characteristics supported by the review and images, such as design, structure, components, materials, functionality, format, style, content attributes, technical traits, visual presentation, or other persistent properties. Do not write ultra-short label fragments. Do not rewrite or summarize the whole review. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review and images, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review and images mainly express opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

2. Infer the reusable item features supported by the review and images below. Return only the feature description itself, written as a fluent and coherent English description without meta commentary. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output raw sentiment, recommendation language, delivery comments, seller comments, or a one-time opinion about this specific purchase. Keep only stable item-side characteristics that could transfer across similar items, such as design, build, function, format, included elements, technical traits, content traits, visual traits, or other persistent properties when supported by the review and images. Do not output very short tag-like fragments, and do not turn the answer into a long review summary. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review and images, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review and images mainly express opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

3. State the item features implied by the review and images below. Output only the feature content itself as a natural English description, without extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not output emotional reactions, generic judgments, purchase advice, delivery feedback, or comments that are external to the item itself. Keep only stable item-side characteristics supported by the review and images, such as materials, structure, included elements, functionality, style, content attributes, technical traits, visual traits, or comparable persistent features. Do not output ultra-short fragments or a full review-style recap. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review and images, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review and images mainly express opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

4. Read the review and images below and extract only the stable features of the item. Output the result as one coherent English feature description with no bullet points and no extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Exclude sentiment, praise or criticism, purchase or delivery details, and generic statements unless they are tied to a concrete item-side feature. Keep only reusable item-side characteristics supported by the review and images. Do not output short keyword fragments, and do not produce a long review retelling. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review and images, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review and images mainly express opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

5. Based on the review and images below, describe only the item's stable characteristics. The output must be a single coherent English description of item-side features, without bullet points, numbered lists, summaries, or extra explanation. Use English only. Do not reproduce any non-English text from the review or the images. Do not mix English with Chinese or any other language, and do not copy non-English phrases from the review or the images. Do not include recommendation language, overall judgments, delivery comments, seller comments, or one-off reactions. Keep only transferable item-side characteristics such as design, materials, structure, format, functionality, included elements, content traits, technical traits, visual traits, or similar persistent properties supported by the review and images. Do not output label-like fragments or an overly long review summary. Do not retell the review itself or describe it as a sequence of events or observations. Focus on stable, reusable item-side characteristics supported by the review and images, and avoid retelling the review itself. Prefer concrete item-side characteristics rather than generic praise or criticism. If the review and images mainly express opinion, reaction, recommendation, or discussion without clearly describing item-side features, output: N/A

[Item]
{item_title}

[Review]
{single_item_review}

## 3. review 阶段3
review_summary：

1. Summarize the extracted item-side features below into one concise English description. Keep only stable and reusable item-side characteristics that are explicitly supported by the provided features. Do not introduce new information. Do not retell the review itself. Do not turn the output into an evaluative or review-style summary. Avoid subjective praise, criticism, recommendation language, and other opinion-like wording unless directly required to describe a concrete item-side characteristic. Keep the summary focused on concise item-side characteristics rather than narration, explanation, or experiential detail. Output only one coherent paragraph without bullet points or numbered lists.

[Review Features]
{review_features}

2. Read the extracted item-side features below and merge them into one compact English paragraph. Stay strictly grounded in the provided features and do not add anything not already supported. Keep only stable and reusable item-side characteristics. Do not retell the review itself or turn the result into an evaluative summary. Avoid subjective praise, criticism, recommendation language, and other opinion-like wording unless directly required to describe a concrete item-side characteristic. Keep the output focused on concise item-side characteristics rather than narration, explanation, or experiential detail. Output only the final paragraph without bullet points or extra explanation.

[Review Features]
{review_features}

3. Generate a concise and coherent English overview of the item based only on the extracted review features below. Preserve concrete, stable, and reusable item-side characteristics, and do not introduce new details. Do not retell the review itself or rewrite the result as an evaluative summary. Avoid subjective praise, criticism, recommendation language, and other opinion-like wording unless directly required to describe a concrete item-side characteristic. Keep the output focused on concise item-side characteristics rather than narration, explanation, or experiential detail. The output must be a single logically cohesive paragraph.

[Review Features]
{review_features}

4. Write one compact English summary that describes the item using only the extracted review features below. Keep the output grounded in the provided features and focused on stable and reusable item-side characteristics. Do not retell the review itself or add evaluative commentary. Avoid subjective praise, criticism, recommendation language, and other opinion-like wording unless directly required to describe a concrete item-side characteristic. Keep the summary focused on concise item-side characteristics rather than narration, explanation, or experiential detail. The output must be a single coherent paragraph with no bullet points or numbered lists.

[Review Features]
{review_features}

5. Process the extracted review features below and produce one natural English paragraph summarizing the item. Keep only stable and reusable item-side characteristics supported by the provided features. Do not introduce new information. Do not retell the review itself. Do not turn the result into an evaluative or review-style summary. Avoid subjective praise, criticism, recommendation language, and other opinion-like wording unless directly required to describe a concrete item-side characteristic. Keep the output focused on concise item-side characteristics rather than narration, explanation, or experiential detail. Output only the final paragraph without bullet points.

[Review Features]
{review_features}

## 4. image 阶段1

image_understanding：

1. Analyze the role or function of the item shown below. The description must be based only on visible evidence in the image and should be sufficiently detailed. Respond in English.

[Item]
{item_title}

2. Provide a detailed description of the role or function that the item shown below plays in the image. Base the description only on visible elements and context from the image. Respond in fluent English.

[Item]
{item_title}

3. Identify and describe the role or function of the item shown below as depicted in the image. The description must be derived solely from the image content, be detailed and specific, and be written in fluent English.

[Item]
{item_title}

4. Analyze and explain the functional role that the item shown below fulfills in the image. The description must be detailed, objective, and based strictly on visual evidence from the image. Respond in fluent English.

[Item]
{item_title}

5. Describe in detail the function of the item shown below in the image. Base the description entirely on observable visual content such as location, state, and interaction with other elements. Do not add outside information or speculation. Use fluent English.

[Item]
{item_title}

## 5. image 阶段2

image_summary：

1. Summarize the image-based descriptions below into one concise English paragraph that captures only stable image-side item features. Keep only directly supported visible characteristics such as packaging, format, structure, materials, design, labels, branding, included elements, visible specifications, visual presentation, or other persistent item properties. Do not retell the image content as a scene description, and do not focus on people, actions, background events, or inferred story content. Output one coherent paragraph without bullet points or numbered lists.

[Item]
{item_title}

[Descriptions]
{descriptions}

2. Based on the item title and image-based descriptions below, produce a compact English paragraph describing stable image-side item features. Stay grounded in the provided descriptions and keep only directly observable item properties such as packaging, format, structure, materials, design, labels, branding, included elements, visible specifications, visual presentation, or other persistent characteristics. Do not rewrite the image content as a scene or action description. Output only the final paragraph without bullet points or extra explanation.

[Item]
{item_title}

[Descriptions]
{descriptions}

3. Use the image-based descriptions below to extract and merge the stable image-side features of the item into one cohesive English summary. Preserve only directly supported visible item properties, and avoid people, actions, background details, scene narration, or inferred content. Do not omit important item-side visual characteristics such as packaging, format, labels, branding, included elements, visible specifications, or physical presentation. Output one coherent paragraph without bullet points or numbered lists.

[Item]
{item_title}

[Descriptions]
{descriptions}

4. Consolidate the image-based descriptions below into one coherent English paragraph focused on stable image-side item features. Keep only directly observable item characteristics such as packaging, format, structure, materials, design, labels, branding, included elements, visible specifications, visual presentation, or other persistent properties. Do not describe people, actions, scenes, or inferred content. Output only the final paragraph without bullet points or point-by-point formatting.

[Item]
{item_title}

[Descriptions]
{descriptions}

5. Summarize the item using the image-based descriptions below. Write one fluent English paragraph that captures only stable image-side item features directly supported by the descriptions. Focus on visible item properties rather than scene narration, background events, people, actions, or inferred content. Do not use bullet points, numbered lists, or point-by-point formatting.

[Item]
{item_title}

[Descriptions]
{descriptions}

## 6. attribute 阶段1

attribute_refine：

1. Rewrite the metadata below into one concise English paragraph describing only the item's stable attribute-based features. Keep only information grounded in the provided metadata. Do not invent details, ratings, opinions, or user preferences. Describe metadata-based item attributes rather than the content narrative. Remove template wording such as 'this item' or 'it includes' when possible. Focus on brand, format, materials, structure, included elements, specifications, and other notable item details that help understand the item. Output only the rewritten paragraph.

[Item]
{title}

[Metadata Summary]
{raw_text_feature}

2. Convert the metadata below into one fluent English attribute summary for the item. Keep only stable item-side details explicitly supported by the metadata. Do not add outside information, opinions, recommendations, or user preferences. Avoid template-like phrasing when a more natural expression is possible. Describe metadata-based item attributes rather than the content narrative. Focus on brand, visible format, specifications, included elements, and other concrete metadata-based features. Output only the final paragraph.

[Item]
{title}

[Metadata Summary]
{raw_text_feature}

3. Use the metadata below to write one natural English paragraph summarizing the item's attribute-based features. Stay strictly grounded in the provided metadata. Do not invent details or rewrite the result as an opinion, rating, or recommendation. Describe metadata-based item attributes rather than the content narrative. Prefer concise item-side attributes such as brand, format, structure, included parts, specifications, and description details that clarify what the item is. Output only the paragraph.

[Item]
{title}

[Metadata Summary]
{raw_text_feature}

4. Read the metadata below and rewrite it as one compact English paragraph describing the item's stable attributes. Keep only metadata-supported item details. Do not introduce new information, user preferences, or evaluative language. Describe metadata-based item attributes rather than the content narrative. Remove awkward template phrasing where possible. Preserve concrete details such as brand, format, edition, materials, included elements, specifications, and other persistent properties. Output only the rewritten paragraph.

[Item]
{title}

[Metadata Summary]
{raw_text_feature}

5. Summarize the metadata below into one coherent English paragraph focused on the item's attribute-based features. Keep only stable details that are directly supported by the metadata. Do not add opinions, recommendations, ratings, or user-preference language. Describe metadata-based item attributes rather than the content narrative. Avoid template wording and keep the result natural. Focus on brand, format, description details, included elements, specifications, and other notable metadata-based characteristics. Output only the final paragraph.

[Item]
{title}

[Metadata Summary]
{raw_text_feature}


# 6. attribute
