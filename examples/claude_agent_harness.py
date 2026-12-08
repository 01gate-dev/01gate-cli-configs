"""Minimal Claude Messages API agent harness with prompt caching and tool calling via 01gate.

Guide: https://01gate.com/guides/connect-claude-custom-agent-harness/
"""
import os
import json
import anthropic

client = anthropic.Anthropic(
    base_url="https://api.01gate.com",  # No /v1 suffix — SDK appends /v1/messages
    api_key=os.environ["ZERO1GATE_API_KEY"],
    timeout=600.0,
)

TOOLS = [
    {
        "name": "get_service_health",
        "description": "Returns mock latency and error rate for an internal microservice.",
        "input_schema": {
            "type": "object",
            "properties": {"service": {"type": "string"}},
            "required": ["service"],
        },
        "cache_control": {"type": "ephemeral"},
    }
]


def execute_tool(name: str, args: dict) -> str:
    if name == "get_service_health":
        return json.dumps({"service": args["service"], "p95_ms": 42, "error_rate": 0.001})
    return json.dumps({"error": f"Unknown tool: {name}"})


def run_agent(prompt: str, model: str = "claude-sonnet-5-5", max_turns: int = 5) -> str:
    messages = [{"role": "user", "content": prompt}]
    for _ in range(max_turns):
        resp = client.messages.create(
            model=model,
            max_tokens=1024,
            system=[
                {
                    "type": "text",
                    "text": "You are a concise SRE diagnostic agent. Use tools before concluding.",
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason != "tool_use":
            return "\n".join(b.text for b in resp.content if b.type == "text")

        tool_results = []
        for block in resp.content:
            if block.type == "tool_use":
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": execute_tool(block.name, block.input),
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    return "Reached max_turns without final answer."


if __name__ == "__main__":
    print(run_agent("Check the health of payments-api and summarize status."))
