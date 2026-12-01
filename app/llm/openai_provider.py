"""Provider OpenAI (SDK `openai`). Esqueleto: a escolha do provedor ainda está pendente (decisão 1)."""

from __future__ import annotations

from pydantic import BaseModel

from app.llm.base import Mensagem, ResultadoLLM


class OpenAILLM:
    nome = "openai"

    def __init__(self, modelo: str, api_key: str):
        if not api_key:
            raise ValueError("OPENAI_API_KEY ausente (configure no .env local ou no painel do host)")
        self.modelo = modelo or "gpt-6-luna"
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
        # TODO(rag): implementar com openai.OpenAI(api_key=..., timeout=timeout_s), saída estruturada
        #   (JSON schema de `schema`), temperatura e max_tokens; validar com schema.model_validate_json.
        #   Erros de rede/timeout -> ResultadoLLM(erro=...), nunca exceção.
        return ResultadoLLM(
            saida=None,
            texto_bruto="",
            tokens_entrada=0,
            tokens_saida=0,
            latencia_ms=0,
            erro="TODO(rag): provider openai ainda não implementado",
        )
