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


def extrair_json(texto: str) -> str:
    """Tira cercas de código (```json ... ```) e texto em volta, devolvendo o primeiro objeto JSON."""
    t = texto.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        t = t.rsplit("```", 1)[0]
    inicio, fim = t.find("{"), t.rfind("}")
    return t[inicio : fim + 1] if inicio != -1 and fim > inicio else t


def instrucao_formato(schema: type[BaseModel]) -> str:
    """Texto anexado ao prompt de sistema pedindo JSON no formato do schema (funciona em qualquer provider)."""
    import json

    return (
        "\n\nResponda SOMENTE com um objeto JSON válido (sem texto antes ou depois, sem cercas de código) "
        "que siga este JSON Schema:\n" + json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )


def resultado_de_texto(
    bruto: str, schema: type[BaseModel], tokens_entrada: int, tokens_saida: int, latencia_ms: int
) -> ResultadoLLM:
    """Valida o texto do modelo contra o schema. JSON inválido vira `erro` (o pipeline trata como falha do modelo)."""
    from pydantic import ValidationError

    try:
        saida = schema.model_validate_json(extrair_json(bruto))
    except ValidationError as e:
        return ResultadoLLM(
            saida=None,
            texto_bruto=bruto[:2000],
            tokens_entrada=tokens_entrada,
            tokens_saida=tokens_saida,
            latencia_ms=latencia_ms,
            erro=f"saída fora do formato: {e.error_count()} erro(s) de validação",
        )
    return ResultadoLLM(
        saida=saida,  # type: ignore[arg-type]
        texto_bruto=bruto[:2000],
        tokens_entrada=tokens_entrada,
        tokens_saida=tokens_saida,
        latencia_ms=latencia_ms,
        erro=None,
    )


def resultado_de_erro(mensagem: str, latencia_ms: int = 0) -> ResultadoLLM:
    return ResultadoLLM(
        saida=None, texto_bruto="", tokens_entrada=0, tokens_saida=0, latencia_ms=latencia_ms, erro=mensagem
    )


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
