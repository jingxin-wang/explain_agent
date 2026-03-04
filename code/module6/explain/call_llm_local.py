from openai import OpenAI

def call_llm_no_image(prompt, port, model_name="review_summary_agent"):
    client = OpenAI(
        api_key='',
        base_url=f"http://127.0.0.1:{port}/v1",
    )
    completion = client.chat.completions.create(
        model = model_name,
        messages = [
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ]
    )
    return completion.choices[0].message.content
