"""Provider Anthropic (SDK `anthropic`), para a apresentação com um modelo Claude.

Observação: nesta versão do SDK, `messages.create` não recebe `temperature`; o parâmetro é ignorado aqui.
"""

from __future__ import annotations

import time

from pydantic import BaseModel

from app.llm.base import Mensagem, ResultadoLLM, instrucao_formato, resultado_de_erro, resultado_de_texto


class AnthropicLLM:
    nome = "anthropic"

    def __init__(self, modelo: str, api_key: str, cliente=None):
        if not api_key and cliente is None:
            raise ValueError("ANTHROPIC_API_KEY ausente (configure no .env local ou no painel do host)")
        # Confirme o nome do modelo e o preço na página oficial antes de usar.
        self.modelo = modelo or "claude-haiku-5-5"
        if cliente is None:
            import anthropic

            cliente = anthropic.Anthropic(api_key=api_key, max_retries=1)
        self._cliente = cliente

    def gerar_json(
        self,
        sistema: str,
        mensagens: list[Mensagem],
        schema: type[BaseModel],
        max_tokens: int,
        temperatura: float,
        timeout_s: float,
    ) -> ResultadoLLM:
        inicio = time.perf_counter()
        try:
            resp = self._cliente.messages.create(
                model=self.modelo,
                system=sistema + instrucao_formato(schema),
                messages=[{"role": m.papel, "content": m.conteudo} for m in mensagens],
                max_tokens=max_tokens,
                timeout=timeout_s,
            )
        except Exception as e:  # noqa: BLE001 - qualquer falha de rede/API vira erro controlado (503 na API)
            return resultado_de_erro(
                f"anthropic: {type(e).__name__}", int((time.perf_counter() - inicio) * 1000)
            )
        latencia = int((time.perf_counter() - inicio) * 1000)
        texto = "".join(getattr(b, "text", "") for b in getattr(resp, "content", []) or [])
        uso = getattr(resp, "usage", None)
        return resultado_de_texto(
            texto,
            schema,
            getattr(uso, "input_tokens", 0) or 0,
            getattr(uso, "output_tokens", 0) or 0,
            latencia,
        )
