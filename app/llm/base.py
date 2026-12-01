"""Contrato comum dos provedores de LLM: mensagens, resultado e protocolo `gerar_json`."""

from __future__ import annotations

from typing import Literal, Protocol

from pydantic import BaseModel

from app.schemas import AlertaIncidente, SaidaLLM


class Mensagem(BaseModel):
    papel: Literal["user", "assistant"]
    conteudo: str


class ResultadoLLM(BaseModel):
    saida: SaidaLLM | AlertaIncidente | None
    texto_bruto: str
    tokens_entrada: int
    tokens_saida: int
    latencia_ms: int
    erro: str | None


class LLMProvider(Protocol):
    nome: str  # "anthropic" | "openai" | "fake"
    modelo: str

    def gerar_json(
        self,
        sistema: str,
        mensagens: list[Mensagem],
        schema: type[BaseModel],
        max_tokens: int,
        temperatura: float,
        timeout_s: float,
    ) -> ResultadoLLM: ...
