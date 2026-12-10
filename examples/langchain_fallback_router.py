"""LangChain / LangGraph streaming example with 01gate primary routing and official fallback.

Requires:
    pip install langchain-openai
    export ZERO1GATE_API_KEY="sk-01gate-your-key"
    export OPENAI_API_KEY="sk-official-backup-key"   # optional backup
"""
import os
from langchain_openai import ChatOpenAI


def build_resilient_llm(model: str = "gpt-6.2-sol"):
    primary = ChatOpenAI(
        model=model,
        base_url="https://api.01gate.com/v1",
        api_key=os.environ["ZERO1GATE_API_KEY"],
        streaming=True,
        timeout=600,
        max_retries=2,
    )
    backup_key = os.environ.get("OPENAI_API_KEY")
    if backup_key:
        fallback = ChatOpenAI(
            model=model,
            api_key=backup_key,
            streaming=True,
            timeout=600,
        )
        return primary.with_fallbacks([fallback])
    return primary


if __name__ == "__main__":
    llm = build_resilient_llm("gpt-6.2-sol")
    for chunk in llm.stream("Write a concise Python retry decorator with exponential backoff."):
        if chunk.content:
            print(chunk.content, end="", flush=True)
    print()
