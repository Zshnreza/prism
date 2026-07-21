"""Use Prism as the backend for LangChain's ChatOpenAI.

    pip install langchain-openai
    python examples/langchain_example.py

Because Prism is OpenAI-compatible, LangChain (and LlamaIndex, etc.) work by
pointing `base_url` at the gateway — and you get cost tracking + fallback for
free across every chain and agent.
"""

from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    base_url="http://localhost:8000/v1",
    api_key="sk-prism-REPLACE_ME",
    model="gpt-4o",           # route to any provider via Prism aliases
    temperature=0.2,
)

print(llm.invoke("Give me a one-sentence pitch for an LLM gateway.").content)
