"""The companies whose models can answer: where they are, how to get a key, and which models are worth choosing.

Everything here is a starting point. The address and the model are settings, and
a key that works brings the full list of models along.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class Company:
    label: str
    url: str
    page: str                                       # where a key is made
    model: str                                      # the one Dash begins with
    models: Tuple[Tuple[str, str, str], ...]        # id, name, what it is good for
    note: str                                       # one line for the list of companies
    free: bool = False                              # it answers without a payment
    money: str = ""                                 # where credit is added
    sees: str = ""                                  # reads pictures, when the chosen one is among `blind`
    blind: Tuple[str, ...] = ()
    listing: str = ""                               # where its models are listed, when that is not beside the rest
    keeps: str = ""                                 # a pattern: only these of the listed models can write answers here


COMPANIES: Dict[str, Company] = {
    "groq": Company(
        "Groq", "https://api.groq.com/openai/v1", "https://console.groq.com/keys", "openai/gpt-oss-120b",
        (("openai/gpt-oss-120b", "GPT-OSS 120B", "Recommended"), ("openai/gpt-oss-20b", "GPT-OSS 20B", "Fastest"),
         ("qwen/qwen3.8-27b", "Qwen 3.8", "Reads pictures")),
        "Answers in about a second.", free=True, money="https://console.groq.com/settings/billing",
        keeps=r"^(?!llama-3\.|.*(?:safeguard|compound))"),
    "gemini": Company(
        "Gemini", "https://generativelanguage.googleapis.com/v1beta", "https://aistudio.google.com/apikey",
        "gemini-3.8-flash",
        (("gemini-3.8-flash", "Gemini 3.8 Flash", "Recommended"), ("gemini-helium", "Gemini Helium", "Fast"),
         ("gemini-4-neon", "Gemini 4 Neon", "Strong and fast"), ("gemini-4-carbon", "Gemini 4 Carbon", "Strongest"),
         ("gemini-3.5-flash-lite", "Gemini 3.5 Flash-Lite", "Quickest")),
        "Also reads screenshots.", free=True, money="https://aistudio.google.com/billing",
        keeps=r"^gemini-(?!2|1|4-argon)"),
    "openai": Company(
        "OpenAI", "https://api.openai.com/v1", "https://platform.openai.com/api-keys", "gpt-6.1-terra",
        (("gpt-6.1-terra", "GPT-6.1 Terra", "Fast"), ("gpt-6.2-sol", "GPT-6.2 Sol", "Balanced"),
         ("gpt-6.3-astra", "GPT-6.3 Astra", "Strongest"), ("gpt-6-luna", "GPT-6 Luna", "Cheapest")),
        "The models behind ChatGPT.", money="https://platform.openai.com/settings/organization/billing/overview",
        keeps=r"^gpt-(?:5\.[1-9]|[6-9])(?!.*(?:codex|search|pro|cyber|chat))"),
    "claude": Company(
        "Claude", "https://api.anthropic.com/v1", "https://platform.claude.com/keys/api-keys", "claude-opus-5-6",
        (("claude-opus-5-6", "Claude Opus 5.6", "Recommended"), ("claude-sonnet-5-6", "Claude Sonnet 5.6", "Fast"),
         ("claude-haiku-5-5", "Claude Haiku 5.5", "Fastest"), ("claude-fable-5-2", "Claude Fable 5.2", "Strongest")),
        "Careful, natural writing.", money="https://platform.claude.com/settings/billing", keeps=r"^claude-"),
    "openrouter": Company(
        "OpenRouter", "https://openrouter.ai/api/v1", "https://openrouter.ai/keys", "openrouter/free",
        (("openrouter/free", "Free models", "Costs nothing"), ("openrouter/auto", "Automatic", "Picks one for you"),
         ("openai/gpt-6.3-astra", "GPT-6.3 Astra", ""), ("anthropic/claude-opus-5.6", "Claude Opus 5.6", ""),
         ("google/gemini-4-neon", "Gemini 4 Neon", ""), ("deepseek/deepseek-v4.1-flash", "DeepSeek V4.1 Flash", ""),
         ("moonshotai/kimi-k3.1-pro", "Kimi K3.1 Pro", "")),
        "Hundreds of models with one key.", free=True, money="https://openrouter.ai/settings/credits",
        keeps=r"^(?!~|.*:(?:batch|tee)$|openrouter/(?!free|auto$))"),
    "deepseek": Company(
        "DeepSeek", "https://api.deepseek.com", "https://platform.deepseek.com/api_keys", "deepseek-flash",
        (("deepseek-flash", "DeepSeek Flash", "Fast"), ("deepseek-v4-pro", "DeepSeek V4 Pro", "Strongest")),
        "Strong for little money.", money="https://platform.deepseek.com/top_up",
        sees="deepseek-flash", blind=("deepseek-v4-pro",)),
    "opencode": Company(
        "OpenCode Zen", "https://opencode.ai/inference/openai/v1", "https://opencode.ai/console", "deepseek-v4.1-flash",
        (("deepseek-v4.1-flash", "DeepSeek V4.1 Flash", "Fast"), ("kimi-k3.1-pro", "Kimi K3.1 Pro", "Strong"),
         ("glm-5.3-flash", "GLM 5.3 Flash", "Light"), ("qwen3.8-max", "Qwen 3.8 Max", "Strong")),
        "Paid models only. Its free ones work just in OpenCode itself.", money="https://opencode.ai/console",
        sees="qwen3.8-omni-flash", blind=("deepseek-v4-pro", "glm-5.3", "qwen3.8-max"),
        listing="https://opencode.ai/inference/v1/models",
        keeps=r"^(?!gpt-|claude-|gemini-|jev-|codestral|cohere|bge|voyage|grok-(?:imagine|voice)|seed|kokoro|sonic|muse-(?:image|video)|minimax-h3|.*-free$)"),
    "cohere": Company(
        "Cohere Command", "https://api.cohere.ai/compatibility/v1", "https://dashboard.cohere.com/api-keys",
        "command-a-plus-05-2026",
        (("command-a-plus-05-2026", "Command A+", "Recommended"), ("command-a-03-2025", "Command A", ""),
         ("command-r7b-12-2024", "Command R7B", "Fastest")),
        "A free trial key gives 1,000 answers a month.", free=True, money="https://dashboard.cohere.com/billing",
        sees="command-a-plus-05-2026",
        blind=("command-a-03-2025", "command-a-reasoning-08-2025", "command-r7b-12-2024"),
        listing="https://api.cohere.com/v1/models?endpoint=chat&page_size=500", keeps=r"^command"),
    "commandcode": Company(
        "Command Code", "https://api.commandcode.ai/provider/v1", "https://commandcode.ai/settings/keys",
        "deepseek/deepseek-v4.1-flash-fast",
        (("deepseek/deepseek-v4.1-flash-fast", "DeepSeek V4.1 Flash", "Fast"),
         ("gpt-6.1-terra", "GPT-6.1 Terra", "Balanced"), ("gpt-6.3-astra", "GPT-6.3 Astra", "Strongest"),
         ("google/gemini-3.8-flash", "Gemini 3.8 Flash", "Reads pictures"),
         ("moonshotai/Kimi-K3.1-Pro", "Kimi K3.1 Pro", "")),
        "Needs a plan that includes its API.", money="https://commandcode.ai/settings/billing",
        sees="google/gemini-3.8-flash", blind=("deepseek/deepseek-v4.1-flash-fast", "deepseek/deepseek-v4-pro")),
}
# The ones that came after Groq and Gemini. Their model is empty until the person sets them up.
ADDED = tuple(name for name in COMPANIES if name not in ("groq", "gemini"))
