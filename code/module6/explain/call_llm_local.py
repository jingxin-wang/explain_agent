from openai import OpenAI

def call_llm_no_image(prompt):
    client = OpenAI(
        api_key='',
        base_url=f"http://127.0.0.1:6006/v1",
    )
    completion = client.chat.completions.create(
        model = "review_summary_agent",
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ]
    )
    return completion.choices[0].message.content
def call_llm_with_image(prompt, image_urls):
    client = OpenAI(
        api_key='',
        base_url=f"http://127.0.0.1:6006/v1",
    )
    content = []
    for image_url in image_urls:
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    content.append({"type": "text", "text": prompt})
    completion = client.chat.completions.create(
        model="review_summary_agent",
        messages=[
            {"role": "system", "content": [{"type": "text", "text": "You are a helpful assistant"}]},
            {"role": "user", "content": content}
        ]
    )
    return completion.choices[0].message.content