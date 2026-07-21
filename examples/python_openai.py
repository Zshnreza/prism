"""Use Prism with the official OpenAI Python SDK.

    pip install openai
    python examples/python_openai.py

Only the base_url changes — everything else is standard OpenAI SDK usage.
"""

from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="sk-prism-REPLACE_ME",  # a virtual key, or your PRISM_MASTER_KEY
)

# Switch providers by changing only the model string.
for model in ["gpt-4o", "claude-3-5-sonnet", "gemini-1.5-flash", "ollama/llama3.1"]:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Say hello in five words."}],
    )
    print(f"{model:>20} -> {resp.choices[0].message.content}")
