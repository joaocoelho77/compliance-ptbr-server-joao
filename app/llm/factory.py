"""Fábrica de provedores de LLM a partir de LLM_PROVIDER, JUDGE_PROVIDER e TRIAGE_PROVIDER."""

from __future__ import annotations

from typing import Literal

from app.config import Settings
from app.llm.base import LLMProvider
from app.llm.fake_provider import FakeLLM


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

            return AnthropicLLM(modelo, settings.anthropic_api_key)
        case "openai":
            from app.llm.openai_provider import OpenAILLM

            return OpenAILLM(modelo, settings.openai_api_key)
        case _:
            raise ValueError(f"provider de LLM desconhecido: {provider}")
