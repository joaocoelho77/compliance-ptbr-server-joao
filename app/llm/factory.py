"""Fábrica de provedores de LLM a partir de LLM_PROVIDER, JUDGE_PROVIDER e TRIAGE_PROVIDER.

fake: determinístico, sem rede | groq, gemini, openai: API compatível com OpenAI | anthropic: SDK anthropic.
"""

from __future__ import annotations

from typing import Literal

from app.config import Settings
from app.llm.base import LLMProvider
from app.llm.fake_provider import FakeLLM


def _chave(settings: Settings, provider: str) -> str:
    return {
        "openai": settings.openai_api_key,
        "groq": settings.groq_api_key,
        "gemini": settings.gemini_api_key,
        "anthropic": settings.anthropic_api_key,
    }.get(provider, "")


def criar_llm(settings: Settings, papel: Literal["gerador", "juiz", "triagem"] = "gerador") -> LLMProvider:
    provider, modelo = settings.llm_provider, settings.llm_model
    if papel == "juiz":
        provider, modelo = settings.judge_provider, settings.judge_model
        if provider == "none":
            provider = "fake"
    elif papel == "triagem" and settings.triage_provider:
        provider = settings.triage_provider

    match provider:
        case "fake":
            return FakeLLM()
        case "anthropic":
            from app.llm.anthropic_provider import AnthropicLLM

            return AnthropicLLM(modelo, _chave(settings, provider))
        case "openai" | "groq" | "gemini":
            from app.llm.openai_provider import OpenAICompativelLLM

            return OpenAICompativelLLM(
                provider, modelo, _chave(settings, provider), settings.llm_base_url or None
            )
        case _:
            raise ValueError(f"provider de LLM desconhecido: {provider}")
