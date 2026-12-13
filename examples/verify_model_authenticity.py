"""Verify LLM API behavioral compatibility, tokenizer parity, tool calling, and output quality.

Works with ANY OpenAI-compatible or Anthropic-compatible API endpoint (official
providers, 01gate, OpenRouter, LiteLLM, or self-hosted proxies).

Honest scope note:
  Behavioral tests cannot cryptographically prove upstream key provenance,
  but combining tokenizer parity (`prompt_tokens` diff vs. official API),
  strict tool-calling schemas, multi-step logic/math traps, native prompt-cache
  telemetry, and a sanitized Pelican-on-a-Bicycle SVG check catches most
  downgraded, mismapped, or broken proxy setups immediately.

5-Part Verification Battery:
  1. Strict Logic, Math & JSON-Constraint Traps (exact JSON/value assertions)
  2. Real Function / Tool Calling (`tools=[...]` structured argument check)
  3. Pelican-on-a-Bicycle SVG visual test (sanitized before saving to disk)
  4. Streaming TTFT, tokens/sec & 1:1 `prompt_tokens` tokenizer-parity table
     when `--compare-base-url` is provided
  5. Optional native Anthropic `/v1/messages` prompt-cache test with PASS/FAIL

Usage:
    pip install openai anthropic
    export ZERO1GATE_API_KEY="sk-01gate-your-key"
    python examples/verify_model_authenticity.py --model claude-sonnet-5-5

    # Side-by-side 1:1 A/B & tokenizer-parity comparison vs official OpenAI endpoint:
    export REF_API_KEY="sk-official-openai-key"
    python examples/verify_model_authenticity.py \
        --model gpt-6.2-sol \
        --compare-base-url https://api.openai.com/v1 \
        --compare-api-key "$REF_API_KEY"

    # Also verify native Anthropic /v1/messages prompt caching:
    python examples/verify_model_authenticity.py \
        --model claude-sonnet-5-5 \
        --anthropic-cache-test
"""
import argparse
import json
import os
import re
import time
import urllib.parse
from pathlib import Path
from openai import OpenAI


def _strip_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.S).strip()
    return cleaned


def _check_apples_logic(raw: str) -> bool:
    try:
        obj = json.loads(_strip_fences(raw))
    except Exception:
        return False
    if not isinstance(obj, dict):
        return False
    norm = {str(k).strip().upper(): str(v).strip().upper() for k, v in obj.items()}
    return (
        norm.get("DRAW_FROM") == "MIXED"
        and "ORANGE" in norm.get("MIXED", "") and "APPLE" not in norm.get("MIXED", "")
        and "MIXED" in norm.get("ONLY-APPLES", "")
        and "APPLE" in norm.get("ONLY-ORANGES", "") and "ORANGE" not in norm.get("ONLY-ORANGES", "")
    )


def _check_strict_json(raw: str) -> bool:
    try:
        obj = json.loads(_strip_fences(raw))
    except Exception:
        return False
    if not isinstance(obj, dict):
        return False
    if set(obj.keys()) != {"primes", "word_lengths", "palindrome"}:
        return False
    if obj["primes"] != [41, 43, 47, 53, 59]:
        return False
    if obj["word_lengths"] != {"pelican": 7, "bicycle": 7, "gateway": 7}:
        return False
    pal = str(obj["palindrome"]).strip().lower()
    return len(pal) == 7 and pal.isalpha() and pal == pal[::-1]


def sanitize_svg(svg: str) -> str:
    """Strip executable script tags, inline event handlers, and javascript: URIs."""
    cleaned = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", svg, flags=re.I)
    cleaned = re.sub(r"<foreignObject\b[^>]*>[\s\S]*?</foreignObject>", "", cleaned, flags=re.I)
    cleaned = re.sub(r"\s+on[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", "", cleaned, flags=re.I)
    cleaned = re.sub(r"javascript\s*:", "blocked:", cleaned, flags=re.I)
    return cleaned


LOGIC_TESTS = [
    {
        "id": "logic_crates_strict_json",
        "prompt": (
            "A warehouse has 3 crates labeled ONLY-APPLES, ONLY-ORANGES, and MIXED. "
            "Every single label is guaranteed to be WRONG. You may draw ONE fruit from ONE crate "
            "without looking inside. Which crate do you draw from, and if you pull an orange, "
            "what is inside each of the three labeled crates? Return ONLY raw JSON with exact keys: "
            "draw_from, ONLY-APPLES, ONLY-ORANGES, MIXED (values must be ONLY-APPLES, ONLY-ORANGES, or MIXED)."
        ),
        "check": _check_apples_logic,
    },
    {
        "id": "math_algebra_trap",
        "prompt": (
            "Compute the exact integer value of (17^3 - 13^3) / (17 - 13) + 29 * 31. "
            "Show brief steps and end with a single line: FINAL=<integer>"
        ),
        # (17^2 + 17*13 + 13^2) + 899 = 679 + 899 = 1578
        "check": lambda txt: bool(re.search(r"FINAL\s*=\s*1578\b", txt)),
    },
    {
        "id": "strict_json_constraints",
        "prompt": (
            "Return ONLY a raw JSON object (no markdown fences) with exactly 3 keys: "
            "'primes' (array of the 5 primes strictly between 40 and 60), "
            "'word_lengths' (object mapping each word in ['pelican', 'bicycle', 'gateway'] to its exact character count), "
            "'palindrome' (a 7-letter English palindrome in lowercase)."
        ),
        "check": _check_strict_json,
    },
]

TOOL_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "estimate_token_budget",
            "description": "Compute a structured monthly API token budget for an engineering team.",
            "parameters": {
                "type": "object",
                "properties": {
                    "model_id": {"type": "string"},
                    "monthly_requests": {"type": "integer"},
                    "cache_hit_ratio": {"type": "number"},
                },
                "required": ["model_id", "monthly_requests", "cache_hit_ratio"],
                "additionalProperties": False,
            },
        },
    }
]

PELICAN_PROMPT = (
    "Generate a clean, self-contained, detailed SVG illustration (viewBox='0 0 800 500') "
    "of a pelican riding a bicycle along a coastal boardwalk. Include distinct recognizable "
    "elements: spoked bicycle wheels, frame, handlebars, pedals, pelican beak with pouch, "
    "wings gripping handlebars, and feet on pedals. Output ONLY the raw <svg>...</svg> markup."
)


def stream_completion(
    client: OpenAI,
    model: str,
    prompt: str,
    temperature: float = 0.0,
    max_tokens: int = 1024,
):
    t0 = time.perf_counter()
    ttft = None
    chunks = []
    usage = None

    stream = client.chat.completions.create(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        stream_options={"include_usage": True},
    )
    for event in stream:
        if getattr(event, "usage", None):
            usage = event.usage
        if event.choices and event.choices[0].delta and event.choices[0].delta.content:
            if ttft is None:
                ttft = time.perf_counter() - t0
            chunks.append(event.choices[0].delta.content)

    total_s = time.perf_counter() - t0
    text = "".join(chunks)
    out_tokens = getattr(usage, "completion_tokens", None) if usage else None
    in_tokens = getattr(usage, "prompt_tokens", None) if usage else None
    tps = (out_tokens / max(total_s - (ttft or 0), 0.05)) if out_tokens else None
    return {
        "text": text,
        "ttft_s": round(ttft, 2) if ttft is not None else None,
        "total_s": round(total_s, 2),
        "prompt_tokens": in_tokens,
        "completion_tokens": out_tokens,
        "tok_per_sec": round(tps, 1) if tps else None,
    }


def run_tool_call_test(client: OpenAI, model: str, max_tokens: int = 256):
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=model,
        temperature=0.0,
        max_tokens=max_tokens,
        messages=[
            {
                "role": "user",
                "content": (
                    "Call estimate_token_budget for model_id='claude-sonnet-5-5', "
                    "monthly_requests=50000, and cache_hit_ratio=0.65."
                ),
            }
        ],
        tools=TOOL_SCHEMA,
        tool_choice="auto",
    )
    elapsed = round(time.perf_counter() - t0, 2)
    msg = resp.choices[0].message
    tool_calls = getattr(msg, "tool_calls", None) or []
    ok = False
    parsed_args = None
    if tool_calls and tool_calls[0].function.name == "estimate_token_budget":
        try:
            parsed_args = json.loads(tool_calls[0].function.arguments)
            if isinstance(parsed_args, dict):
                ok = (
                    parsed_args.get("model_id") == "claude-sonnet-5-5"
                    and int(parsed_args.get("monthly_requests", -1)) == 50000
                    and abs(float(parsed_args.get("cache_hit_ratio", -1)) - 0.65) < 1e-6
                )
        except Exception:
            ok = False
    usage = getattr(resp, "usage", None)
    return {
        "ok": ok,
        "total_s": elapsed,
        "prompt_tokens": getattr(usage, "prompt_tokens", None) if usage else None,
        "completion_tokens": getattr(usage, "completion_tokens", None) if usage else None,
        "args": parsed_args,
    }


def extract_svg(text: str) -> str | None:
    m = re.search(r"(<svg[\s\S]*?</svg>)", text, re.I)
    return sanitize_svg(m.group(1)) if m else None


def run_anthropic_cache_test(base_url: str, api_key: str, model: str):
    try:
        import anthropic
    except ImportError:
        print("\n[SKIP] Install `anthropic` (`pip install anthropic`) to run native /v1/messages cache test.")
        return

    print(f"\n=== Native Anthropic /v1/messages Prompt-Cache Test ({model} @ {base_url}) ===")
    client = anthropic.Anthropic(base_url=base_url.rstrip("/"), api_key=api_key, timeout=300.0)
    # ~2,500+ tokens prefix so cache thresholds trigger reliably across Claude tiers
    prefix = "You are a strict compiler verifier. " + ("Check invariants and edge cases carefully. " * 460)
    run2_cache_read = 0
    for run in (1, 2):
        msg = client.messages.create(
            model=model,
            max_tokens=64,
            system=[{"type": "text", "text": prefix, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": 'Return strictly {"status":"ok"}'}],
        )
        u = msg.usage
        cache_create = getattr(u, "cache_creation_input_tokens", 0) or 0
        cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
        if run == 2:
            run2_cache_read = cache_read
        print(
            f"  Run {run}: model={msg.model} | input={u.input_tokens} "
            f"| cache_create={cache_create} | cache_read={cache_read} | output={u.output_tokens}"
        )
    status = "PASS" if run2_cache_read > 0 else "FAIL"
    print(f"  [{status}] Prompt-cache hit verification (Run 2 cache_read_input_tokens={run2_cache_read})")


def run_suite(label: str, base_url: str, api_key: str, model: str, out_dir: Path, max_tokens: int) -> dict:
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=600.0)
    print(f"\n================ {label}: {model} @ {base_url} ================")
    results = {}
    passed = 0

    for test in LOGIC_TESTS:
        res = stream_completion(client, model, test["prompt"], temperature=0.0, max_tokens=min(max_tokens, 1024))
        ok = test["check"](res["text"])
        passed += int(ok)
        results[test["id"]] = {**res, "ok": ok}
        print(
            f"  [{'PASS' if ok else 'FAIL'}] {test['id']:25s} | TTFT={res['ttft_s']}s | total={res['total_s']}s "
            f"| in={res['prompt_tokens']} out={res['completion_tokens']} ({res['tok_per_sec']} tok/s)"
        )
        if not ok:
            print(f"         Preview: {res['text'][:180]!r}")

    # Real Tool-Calling check
    tc = run_tool_call_test(client, model, max_tokens=min(max_tokens, 256))
    passed += int(tc["ok"])
    results["tool_calling_schema"] = tc
    print(
        f"  [{'PASS' if tc['ok'] else 'FAIL'}] {'tool_calling_schema':25s} | total={tc['total_s']}s "
        f"| in={tc['prompt_tokens']} out={tc['completion_tokens']} | args={tc['args']}"
    )
    print(f"  Automated Checks Score: {passed}/{len(LOGIC_TESTS) + 1}")

    # Pelican-on-a-Bicycle SVG visual test (sanitized)
    pel = stream_completion(client, model, PELICAN_PROMPT, temperature=0.2, max_tokens=max_tokens)
    svg = extract_svg(pel["text"])
    safe_label = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{label}_{model}").strip("_")
    svg_path = out_dir / f"pelican_{safe_label}.svg"
    if svg:
        svg_path.write_text(svg, encoding="utf-8")
        elem_count = len(re.findall(r"<(?:path|circle|ellipse|rect|line|polygon|polyline)\b", svg, re.I))
        print(
            f"  [SVG ] Sanitized Pelican saved -> {svg_path} ({len(svg)} chars, {elem_count} vector primitives) "
            f"| TTFT={pel['ttft_s']}s | total={pel['total_s']}s | in={pel['prompt_tokens']} out={pel['completion_tokens']}"
        )
    else:
        print(f"  [FAIL] Pelican test did not return valid <svg> markup. Preview: {pel['text'][:160]!r}")
    results["pelican_svg"] = {**pel, "svg_saved": bool(svg)}
    return results


def print_ab_diff(gw: dict, ref: dict):
    print("\n================ Side-by-Side Tokenizer & Latency Parity (Gateway vs Reference) ================")
    print(f"{'Test ID':26s} | {'GW in_tok':>9s} | {'REF in_tok':>10s} | {'Delta':>6s} | {'GW/REF Pass':>11s}")
    print("-" * 76)
    for k in gw:
        g, r = gw[k], ref.get(k, {})
        gi, ri = g.get("prompt_tokens"), r.get("prompt_tokens")
        delta = (gi - ri) if (isinstance(gi, int) and isinstance(ri, int)) else "n/a"
        gp = "OK" if g.get("ok", g.get("svg_saved")) else "FAIL"
        rp = "OK" if r.get("ok", r.get("svg_saved")) else "FAIL"
        print(f"{k:26s} | {str(gi):>9s} | {str(ri):>10s} | {str(delta):>6s} | {f'{gp}/{rp}':>11s}")
    print("Note: Non-zero prompt_tokens delta on identical prompts is a strong signal of a different tokenizer/model.")


def _same_host(url_a: str, url_b: str) -> bool:
    return urllib.parse.urlparse(url_a).netloc.lower() == urllib.parse.urlparse(url_b).netloc.lower()


def main():
    p = argparse.ArgumentParser(description="Verify LLM API compatibility (Pelican SVG + Logic/Math + Tools + Tokenizer Parity)")
    p.add_argument("--base-url", default="https://api.01gate.com/v1")
    p.add_argument("--api-key", default=os.environ.get("ZERO1GATE_API_KEY"))
    p.add_argument("--model", default="gpt-6.2-sol")
    p.add_argument("--max-tokens", type=int, default=2048, help="Max output tokens cap (default 2048 to control test spend)")
    p.add_argument("--compare-base-url", default=None, help="Optional official reference base URL for 1:1 A/B + tokenizer diff")
    p.add_argument("--compare-api-key", default=os.environ.get("REF_API_KEY"))
    p.add_argument("--anthropic-cache-test", action="store_true", help="Run native Anthropic /v1/messages cache test")
    p.add_argument("--anthropic-base-url", default=None, help="Base URL for Anthropic cache test (defaults to --base-url host)")
    p.add_argument("--anthropic-api-key", default=None, help="Dedicated API key for Anthropic cache test (defaults to --api-key only if same host)")
    p.add_argument("--out-dir", default="verification_artifacts")
    args = p.parse_args()

    if not args.api_key:
        raise SystemExit("Set ZERO1GATE_API_KEY in env (recommended) or pass --api-key before running.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    gw_res = run_suite("gateway", args.base_url, args.api_key, args.model, out_dir, args.max_tokens)
    if args.compare_base_url and args.compare_api_key:
        ref_res = run_suite("reference", args.compare_base_url, args.compare_api_key, args.model, out_dir, args.max_tokens)
        print_ab_diff(gw_res, ref_res)

    if args.anthropic_cache_test:
        parsed = urllib.parse.urlparse(args.base_url)
        anth_base = args.anthropic_base_url or f"{parsed.scheme}://{parsed.netloc}"
        if args.anthropic_api_key:
            anth_key = args.anthropic_api_key
        elif _same_host(args.base_url, anth_base):
            anth_key = args.api_key
        else:
            raise SystemExit(
                f"Refusing to send --api-key to a different host ({anth_base}). "
                "Pass --anthropic-api-key explicitly when testing a separate Anthropic host."
            )
        run_anthropic_cache_test(anth_base, anth_key, args.model)

    print(
        f"\nDone. Sanitized SVG file(s) saved in {out_dir.resolve()}. "
        "Tip: view generated SVGs via an <img> wrapper or code editor rather than executing untrusted markup."
    )


if __name__ == "__main__":
    main()
