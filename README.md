# 01gate CLI, IDE & Agent Starter Configs

Ready-to-use configuration templates and minimal Python harnesses for routing **Claude Code CLI**, **OpenAI Codex CLI**, **Cursor**, **Roo Code**, **Cline**, **OpenCode**, and custom AI agents through **[01gate](https://01gate.com/)** at **30% of official provider pricing (70% OFF)**.

## Why Use a Unified Multi-Model Gateway?

- **One API key & balance** across **20 active frontier models** (OpenAI GPT-6.3 Astra & GPT-6.2, Anthropic Claude 5.5 & Fable 5.2, Google Gemini 4 Argon / Neon / Hydrogen, xAI Grok 4.7, DeepSeek V4.1 Flash, GLM-5.3, Qwen 3.8, Step-5).
- **Native protocol support**:
  - OpenAI Chat Completions & Responses: `https://api.01gate.com/v1`
  - Anthropic Messages API (with prompt caching): `https://api.01gate.com`
- **30% of official retail rates** (70% savings) on input, output, and cached tokens.

Get your API key in 10 seconds via Telegram: [@api01gate_bot](https://t.me/api01gate_bot)

---

## December 2026 Active Models & Rates (USD / 1M tokens)

| Model ID | Official (In / Out / Cache) | 01gate 30% (In / Out / Cache) |
| --- | --- | --- |
| `gpt-6.3-astra` *(NEW)* | $8.00 / $40.00 / $0.40 | **$2.40 / $12.00 / $0.12** |
| `gpt-6.2-astra` | $8.00 / $40.00 / $0.40 | **$2.40 / $12.00 / $0.12** |
| `gpt-6.2-sol` | $2.00 / $10.00 / $0.10 | **$0.60 / $3.00 / $0.03** |
| `gpt-6.1-terra` | $1.00 / $5.00 / $0.05 | **$0.30 / $1.50 / $0.015** |
| `gpt-6-luna` | $0.10 / $0.50 / $0.01 | **$0.03 / $0.15 / $0.003** |
| `claude-fable-5-2` | $8.00 / $40.00 / $0.20 | **$2.40 / $12.00 / $0.06** |
| `claude-opus-5-5` | $4.00 / $20.00 / $0.20 | **$1.20 / $6.00 / $0.06** |
| `claude-sonnet-5-5` | $2.00 / $10.00 / $0.20 | **$0.60 / $3.00 / $0.06** |
| `claude-haiku-5-5` | $0.10 / $0.50 / $0.01 | **$0.03 / $0.15 / $0.003** |
| `gemini-4-argon` | $4.00 / $20.00 / $0.40 | **$1.20 / $6.00 / $0.12** |
| `gemini-4-neon` *(NEW)* | $3.00 / $15.00 / $0.15 | **$0.90 / $4.50 / $0.045** |
| `gemini-4-hydrogen` *(NEW)* | $1.50 / $7.50 / $0.075 | **$0.45 / $2.25 / $0.0225** |
| `gemini-3.8-flash` | $0.75 / $3.75 / $0.075 | **$0.225 / $1.125 / $0.0225** |
| `grok-4.7` | $2.00 / $6.00 / $0.50 | **$0.60 / $1.80 / $0.15** |
| `deepseek-v4.1-flash` | $0.15 / $0.60 / $0.01 | **$0.045 / $0.18 / $0.003** |
| `glm-5.3` | $1.40 / $4.40 / $0.26 | **$0.42 / $1.32 / $0.078** |
| `glm-5.3-flash` | $0.15 / $0.50 / $0.03 | **$0.045 / $0.15 / $0.009** |
| `qwen-3.8-27b` | $0.45 / $3.20 / $0.045 | **$0.135 / $0.96 / $0.0135** |
| `qwen-3.8-flash-next` | $0.15 / $0.47 / $0.016 | **$0.045 / $0.141 / $0.0048** |
| `step-5-preview` | $1.00 / $2.70 / $0.10 | **$0.30 / $0.81 / $0.03** |

Full pricing details & long-context rules: [LLM API Pricing Guide (Dec 2026)](https://01gate.com/guides/llm-api-pricing/)

---

## Included Templates

| Folder | Target Tool | Detailed Guide |
| --- | --- | --- |
| `claude-code/` | Claude Code CLI (`~/.claude/settings.json`) | [Claude Code & Codex CLI Setup](https://01gate.com/guides/claude-code-codex-cli-custom-gateway/) |
| `codex-cli/` | OpenAI Codex CLI (`~/.codex/config.toml` + `auth.json`) | [Claude Code & Codex CLI Setup](https://01gate.com/guides/claude-code-codex-cli-custom-gateway/) |
| `opencode/` | OpenCode / Continue.dev (`opencode.json`) | [Cursor, Roo Code & Cline Setup](https://01gate.com/guides/cursor-roo-cline-cheaper-api-setup/) |
| `examples/claude_agent_harness.py` | Minimal Anthropic Messages API tool-calling loop with prompt caching | [Connect Claude to Your Agent Harness](https://01gate.com/guides/connect-claude-custom-agent-harness/) |
| `examples/openai_streaming_fallback.py` | OpenAI SDK streaming + tiered Flash/Flagship fallback router | [Cut LLM API Costs by 70%](https://01gate.com/guides/cut-llm-api-costs-70-percent/) |
| `examples/langchain_fallback_router.py` | LangChain / LangGraph streaming client with automatic official-key fallback | [n8n, Dify & LangChain Setup Guide](https://01gate.com/guides/n8n-dify-langchain-cheaper-llm-gateway/) |
| `examples/verify_model_authenticity.py` | **Open-source verification suite**: Pelican-on-a-Bicycle SVG test, logic/math traps, TTFT/tok-s telemetry, native Anthropic cache check & A/B diff vs official APIs | [Launch Pricing & Model Verification](https://01gate.com/guides/trust-and-model-verification/) |

## Quick Verification (Don't Trust — Verify!)

Verify that any OpenAI- or Anthropic-compatible gateway returns authentic frontier responses (Pelican SVG visual test + logic/math traps + token parity + optional A/B comparison against an official key):

```bash
export ZERO1GATE_API_KEY="sk-01gate-your-key"

# 1. Run Pelican-on-a-Bicycle SVG + Logic/Math + TTFT benchmark
python examples/verify_model_authenticity.py --model claude-sonnet-5-5 --anthropic-cache-test

# 2. Optional: side-by-side A/B comparison against an official API endpoint
python examples/verify_model_authenticity.py \
  --model gpt-6.2-sol \
  --compare-base-url https://api.openai.com/v1 \
  --compare-api-key "$OPENAI_API_KEY"
```

## Documentation & Engineering Playbooks

- [AI SaaS / ChatGPT Wrapper: Double Your Profit With 70% Cheaper LLM APIs](https://01gate.com/guides/saas-chatgpt-wrapper-unit-economics-70-percent-cheaper-llm-api/)
- [Claude Code CLI & Cursor Setup for Opus 5.6 / Sonnet 5.6 (70% OFF)](https://01gate.com/guides/claude-code-cli-cursor-opus-5-6-sonnet-5-6-setup/)
- [Running Gemini Helium & Hydrogen Parallel Subagents (OpenAI SDK)](https://01gate.com/guides/gemini-helium-parallel-subagents-openai-sdk-guide/)
- [OpenRouter Feels Expensive, Ollama Feels Slow? Hybrid Setup at 70% OFF](https://01gate.com/guides/openrouter-expensive-ollama-slow-unified-llm-gateway/)
- [Claude Opus 5.6 vs Sonnet 5.6: What Changed vs 5.5 (70% OFF)](https://01gate.com/guides/claude-opus-5-6-vs-sonnet-5-6-pricing-benchmarks/)
- [Claude 3D Builds & Opus 5.6: STL, 3MF & STEP Workflow](https://01gate.com/guides/claude-3d-builds-opus-5-6-stl-cad-workflow/)
- [KV Prompt Caching in Production Agents: Cut Input Token Bills by 90%](https://01gate.com/guides/ai-agent-prompt-caching-architecture-guide/)
- [Migrating From Chat Completions to the OpenAI Responses API (/v1/responses)](https://01gate.com/guides/openai-responses-api-migration-guide-gpt-6/)
- [Grok 4.7 vs GLM-5.3 vs Step-5 Preview: Underrated Production LLMs at 70% OFF](https://01gate.com/guides/grok-4-7-vs-glm-5-3-vs-step-5-preview-api-guide/)
- [Configure LiteLLM Proxy With a 30%-Rate Upstream Gateway](https://01gate.com/guides/litellm-proxy-custom-upstream-70-percent-off/)
- [DeepSeek V4.1 Flash vs Claude Sonnet 5.5: Cost per Task & Cascade Router](https://01gate.com/guides/deepseek-v4-1-flash-vs-claude-sonnet-5-5-cost-per-task/)
- [What Does $1 Buy in Dec 2026? Tokens per Dollar Across 20 LLMs](https://01gate.com/guides/what-does-1-dollar-buy-tokens-per-dollar-20-llms-dec-2026/)
- [Gemini Helium (Dec 18, 2026): Benchmarks vs Hydrogen, Pricing & What Changed](https://01gate.com/guides/gemini-helium-vs-hydrogen-benchmarks-pricing/)
- [Gemini 4 Family Explained: Carbon vs Argon vs Neon vs Hydrogen vs Helium](https://01gate.com/guides/gemini-4-family-carbon-argon-neon-hydrogen-helium-which-to-pick/)
- [DeepSeek-V4.1-Flash (1214 Update) API: Flat $0.045/$0.18 Pricing 24/7](https://01gate.com/guides/deepseek-v4-1-flash-1214-update-no-peak-pricing/)
- [GPT-6.3 Astra, Gemini 4 Neon & Gemini 4 Hydrogen API at 30% Pricing (Dec 2026)](https://01gate.com/guides/gpt-6-3-astra-gemini-4-neon-hydrogen-api-guide/)
- [How to Call Gemini 4 Argon, Neon, Hydrogen & 3.8 Flash via the OpenAI SDK](https://01gate.com/guides/gemini-4-argon-3-8-flash-openai-sdk/)
- [Pay for OpenAI, Claude & Gemini API With Crypto (USDT, TON, BTC)](https://01gate.com/guides/pay-openai-claude-gemini-api-with-crypto/)
- [How to Detect Fake or Quantized LLM APIs: Pelican SVG, Logic Traps & Token-Parity Benchmark](https://01gate.com/guides/how-to-verify-llm-api-model-authenticity-pelican-svg-logic-tests/)
- [Connect n8n, Dify & LangChain to a Unified LLM Gateway at 30% Pricing](https://01gate.com/guides/n8n-dify-langchain-cheaper-llm-gateway/)
- [How to Cut LLM API Costs by 70% in Production](https://01gate.com/guides/cut-llm-api-costs-70-percent/)
- [OpenRouter Alternatives at 30% Official Pricing](https://01gate.com/guides/openrouter-alternatives-30-percent-pricing/)
- [Cursor, Roo Code & Cline Setup Guide](https://01gate.com/guides/cursor-roo-cline-cheaper-api-setup/)
- [DeepSeek V4.1 Flash vs Qwen 3.8 Flash Next vs GPT-6 Luna](https://01gate.com/guides/deepseek-v4-1-flash-vs-qwen-3-8-flash-next-vs-gpt-6-luna/)
- [Claude Fable 5.2 vs Opus 5.5 vs GPT-6.2 Astra](https://01gate.com/guides/claude-fable-5-2-vs-opus-5-5-vs-gpt-6-2-astra/)
- [Interactive 20-Model Cost Calculator](https://01gate.com/guides/calculator/)
- [Why 30% Launch Pricing Works & How to Verify Model Authenticity](https://01gate.com/guides/trust-and-model-verification/)
- [Privacy Policy & Zero-Data-Retention (ZDR)](https://01gate.com/guides/privacy/) · [Terms of Service](https://01gate.com/guides/terms/)
- [Machine-readable API summary (`llms.txt`)](https://01gate.com/llms.txt)

## Open-Source Desktop Software by 01gate

- **[01GATE Player v1.45](https://github.com/01gate-dev/01gate-player)** ([Download & Overview](https://01gate.com/guides/soft/01gate-player/)) — Lightweight, ad-free **Liquid Glass 4K** audio & video player for Windows (D3D11 zero-copy `libmpv`), macOS & Linux built in a single readable Python/PyQt6 file (Auto-Mini PiP on `Alt+Tab`, hold-to-2× speed, 36 themes, OLED `#000000`, GNU GPL v3.0).

## License

MIT
