"""OpenAI SDK streaming + tiered model fallback router via 01gate (30% of official rates).

Guide: https://01gate.com/guides/cut-llm-api-costs-70-percent/
"""
import os
from openai import OpenAI, APIError

client = OpenAI(
    base_url="https://api.01gate.com/v1",
    api_key=os.environ["ZERO1GATE_API_KEY"],
    timeout=600.0,
)

FALLBACK_CHAIN = [
    "gpt-6.2-sol",
    "claude-sonnet-5-5",
    "deepseek-v4.1-flash",
]


def stream_with_fallback(prompt: str, models: list[str] = FALLBACK_CHAIN) -> str:
    last_err = None
    for model in models:
        try:
            chunks = []
            stream = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "Be direct, technical, and concise."},
                    {"role": "user", "content": prompt},
                ],
                stream=True,
            )
            for event in stream:
                delta = event.choices[0].delta.content if event.choices else None
                if delta:
                    print(delta, end="", flush=True)
                    chunks.append(delta)
            print()
            return "".join(chunks)
        except APIError as err:
            last_err = err
            continue
    raise RuntimeError(f"All models failed. Last error: {last_err}")


if __name__ == "__main__":
    stream_with_fallback("Give 3 concrete tips to improve LLM prompt cache hit rates.")
