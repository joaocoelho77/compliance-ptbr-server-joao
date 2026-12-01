"""Provider Anthropic (SDK `anthropic`). Esqueleto: a escolha do provedor ainda está pendente (decisão 1)."""

from __future__ import annotations

from pydantic import BaseModel

from app.llm.base import Mensagem, ResultadoLLM


class AnthropicLLM:
    nome = "anthropic"

    def __init__(self, modelo: str, api_key: str):
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY ausente (configure no .env local ou no painel do host)")
        self.modelo = modelo or "claude-haiku-5-5"
        self._api_key = api_key

    def gerar_json(
        self,
        sistema: str,
        mensagens: list[Mensagem],
        schema: type[BaseModel],
        max_tokens: int,
        temperatura: float,
        timeout_s: float,
    ) -> ResultadoLLM:
        # TODO(rag): implementar com anthropic.Anthropic(api_key=..., timeout=timeout_s).messages.create(
        #   model=self.modelo, system=sistema, messages=[...], max_tokens=max_tokens, temperature=temperatura),
        #   pedindo saída JSON no formato de `schema` (structured outputs / tool use) e validando com
        #   schema.model_validate_json. Erros de rede/timeout -> ResultadoLLM(erro=...), nunca exceção.
        #   Confirmar o nome do modelo e o preço na página oficial antes de usar.
        return ResultadoLLM(
            saida=None,
            texto_bruto="",
            tokens_entrada=0,
            tokens_saida=0,
            latencia_ms=0,
            erro="TODO(rag): provider anthropic ainda não implementado",
        )
