"""Verify LLM API model authenticity, token accounting, and non-degradation.

Works with ANY OpenAI-compatible or Anthropic-compatible API endpoint (official
providers, 01gate, OpenRouter, or self-hosted proxies) so you can verify model
quality directly instead of taking any gateway on faith.

4-Test Verification Battery:
  1. Pelican-on-a-Bicycle SVG visual test (saves .svg files to inspect in browser)
  2. Logic, math, and strict constraint-following traps (catches weak/downgraded models)
  3. Exact token-usage & streaming TTFT / tokens-per-second telemetry
  4. Optional side-by-side A/B comparison against a reference official endpoint

Usage:
    pip install openai anthropic
    export GATEWAY_API_KEY="sk-01gate-your-key"
    python examples/verify_model_authenticity.py --model claude-sonnet-5-5

    # Side-by-side comparison vs official OpenAI endpoint:
    export REF_API_KEY="sk-official-openai-key"
    python examples/verify_model_authenticity.py \
        --model gpt-6.2-sol \
        --compare-base-url https://api.openai.com/v1 \
        --compare-api-key "$REF_API_KEY"

    # Also test native Anthropic /v1/messages prompt-cache telemetry:
    python examples/verify_model_authenticity.py \
        --model claude-sonnet-5-5 \
        --anthropic-cache-test
"""
import argparse
import json
import os
import re
import time
from pathlib import Path
from openai import OpenAI

LOGIC_TESTS = [
    {
        "id": "logic_apples_modulo",
        "prompt": (
            "A warehouse has 3 crates labeled ONLY-APPLES, ONLY-ORANGES, and MIXED. "
            "Every single label is guaranteed to be WRONG. You may draw ONE fruit from ONE crate "
            "without looking inside. Which crate do you draw from, and if you pull an orange, "
            "what is inside each of the three labeled crates? Return strict JSON with keys: "
            "draw_from, ONLY-APPLES, ONLY-ORANGES, MIXED."
        ),
        "check": lambda txt: (
            "mixed" in txt.lower()
            and '"only-apples"' in txt.lower()
            and '"only-oranges"' in txt.lower()
        ),
    },
    {
        "id": "math_modular_trap",
        "prompt": (
            "Compute the exact integer value of (17^3 - 13^3) / (17 - 13) + 29 * 31. "
            "Show your brief steps and end with a single line: FINAL=<integer>"
        ),
        # (17^2 + 17*13 + 13^2) + 899 = (289 + 221 + 169) + 899 = 679 + 899 = 1578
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
        "check": lambda txt: _check_strict_json(txt),
    },
]

PELICAN_PROMPT = (
    "Generate a clean, self-contained, detailed SVG illustration (viewBox='0 0 800 500') "
    "of a pelican riding a bicycle along a coastal boardwalk. Include distinct recognizable "
    "elements: spoked bicycle wheels, frame, handlebars, pedals, pelican beak with pouch, "
    "wings gripping handlebars, and feet on pedals. Output ONLY the raw <svg>...</svg> markup."
)


def _check_strict_json(raw: str) -> bool:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.S).strip()
    try:
        obj = json.loads(cleaned)
    except Exception:
        return False
    if set(obj.keys()) != {"primes", "word_lengths", "palindrome"}:
        return False
    if obj["primes"] != [41, 43, 47, 53, 59]:
        return False
    if obj["word_lengths"] != {"pelican": 7, "bicycle": 7, "gateway": 7}:
        return False
    pal = str(obj["palindrome"]).strip().lower()
    return len(pal) == 7 and pal.isalpha() and pal == pal[::-1]


def stream_completion(client: OpenAI, model: str, prompt: str, temperature: float = 0.0):
    t0 = time.perf_counter()
    ttft = None
    chunks = []
    usage = None

    stream = client.chat.completions.create(
        model=model,
        temperature=temperature,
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


def extract_svg(text: str) -> str | None:
    m = re.search(r"(<svg[\s\S]*?</svg>)", text, re.I)
    return m.group(1) if m else None


def run_anthropic_cache_test(base_url: str, api_key: str, model: str):
    try:
        import anthropic
    except ImportError:
        print("\n[SKIP] Install `anthropic` (`pip install anthropic`) to run native /v1/messages cache test.")
        return

    print(f"\n=== Native Anthropic /v1/messages Prompt-Cache Test ({model}) ===")
    client = anthropic.Anthropic(base_url=base_url.rstrip("/"), api_key=api_key, timeout=300.0)
    prefix = "You are a strict compiler verifier. " + ("Check invariants carefully. " * 420)
    for run in (1, 2):
        msg = client.messages.create(
            model=model,
            max_tokens=64,
            system=[{"type": "text", "text": prefix, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": 'Return strictly {"status":"ok"}'}],
        )
        u = msg.usage
        print(
            f"  Run {run}: model={msg.model} | input={u.input_tokens} "
            f"| cache_create={getattr(u, 'cache_creation_input_tokens', 0)} "
            f"| cache_read={getattr(u, 'cache_read_input_tokens', 0)} | output={u.output_tokens}"
        )


def run_suite(label: str, base_url: str, api_key: str, model: str, out_dir: Path):
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=600.0)
    print(f"\n================ {label}: {model} @ {base_url} ================")
    passed = 0
    for test in LOGIC_TESTS:
        res = stream_completion(client, model, test["prompt"], temperature=0.0)
        ok = test["check"](res["text"])
        passed += int(ok)
        status = "PASS" if ok else "FAIL"
        print(
            f"  [{status}] {test['id']:24s} | TTFT={res['ttft_s']}s | total={res['total_s']}s "
            f"| in={res['prompt_tokens']} out={res['completion_tokens']} ({res['tok_per_sec']} tok/s)"
        )
        if not ok:
            print(f"         Preview: {res['text'][:180]!r}")

    print(f"  Logic & Math Score: {passed}/{len(LOGIC_TESTS)}")

    # Pelican-on-a-Bicycle SVG visual test
    pel = stream_completion(client, model, PELICAN_PROMPT, temperature=0.2)
    svg = extract_svg(pel["text"])
    safe_label = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{label}_{model}").strip("_")
    svg_path = out_dir / f"pelican_{safe_label}.svg"
    if svg:
        svg_path.write_text(svg, encoding="utf-8")
        elem_count = len(re.findall(r"<(?:path|circle|ellipse|rect|line|polygon|polyline)\b", svg, re.I))
        print(
            f"  [SVG ] Pelican saved -> {svg_path} ({len(svg)} chars, {elem_count} vector primitives) "
            f"| TTFT={pel['ttft_s']}s | total={pel['total_s']}s | out={pel['completion_tokens']} tok"
        )
    else:
        print(f"  [FAIL] Pelican test did not return valid <svg> markup. Preview: {pel['text'][:160]!r}")


def main():
    p = argparse.ArgumentParser(description="Verify LLM API model authenticity (Pelican SVG + Logic/Math + Cache)")
    p.add_argument("--base-url", default="https://api.01gate.com/v1")
    p.add_argument("--api-key", default=os.environ.get("ZERO1GATE_API_KEY") or os.environ.get("GATEWAY_API_KEY"))
    p.add_argument("--model", default="gpt-6.2-sol")
    p.add_argument("--compare-base-url", default=None, help="Optional official reference base URL for side-by-side A/B")
    p.add_argument("--compare-api-key", default=os.environ.get("REF_API_KEY"))
    p.add_argument("--anthropic-cache-test", action="store_true", help="Run native Anthropic /v1/messages cache test")
    p.add_argument("--anthropic-base-url", default="https://api.01gate.com")
    p.add_argument("--out-dir", default="verification_artifacts")
    args = p.parse_args()

    if not args.api_key:
        raise SystemExit("Set ZERO1GATE_API_KEY (or pass --api-key) before running.")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    run_suite("gateway", args.base_url, args.api_key, args.model, out_dir)
    if args.compare_base_url and args.compare_api_key:
        run_suite("reference", args.compare_base_url, args.compare_api_key, args.model, out_dir)
    if args.anthropic_cache_test:
        run_anthropic_cache_test(args.anthropic_base_url, args.api_key, args.model)

    print(f"\nDone. Open the generated SVG file(s) in {out_dir.resolve()} in any browser to visually inspect model quality.")


if __name__ == "__main__":
    main()
