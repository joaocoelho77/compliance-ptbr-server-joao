"""Provider compatível com a API da OpenAI (SDK `openai`): serve para OpenAI, Groq e Gemini.

Groq e Gemini oferecem endpoints compatíveis com OpenAI; só mudam a URL base, a chave e o nome do modelo.
Os nomes de modelo NÃO têm padrão aqui: confirme na página do provedor e configure LLM_MODEL.
"""

from __future__ import annotations

import time

from pydantic import BaseModel

from app.llm.base import Mensagem, ResultadoLLM, instrucao_formato, resultado_de_erro, resultado_de_texto

URLS_PADRAO = {
    "openai": None,  # padrão do SDK
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
}


class OpenAICompativelLLM:
    def __init__(self, nome: str, modelo: str, api_key: str, base_url: str | None = None, cliente=None):
        if nome not in URLS_PADRAO:
            raise ValueError(f"provider compatível com OpenAI desconhecido: {nome}")
        if not api_key and cliente is None:
            raise ValueError(
                f"chave de API ausente para o provider {nome} (configure no .env ou no painel do host)"
            )
        if not modelo:
            raise ValueError(
                f"LLM_MODEL vazio para o provider {nome}: confirme o nome do modelo na página do provedor"
            )
        self.nome = nome
        self.modelo = modelo
        if cliente is None:
            import openai

            cliente = openai.OpenAI(api_key=api_key, base_url=base_url or URLS_PADRAO[nome], max_retries=1)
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
        msgs = [{"role": "system", "content": sistema + instrucao_formato(schema)}]
        msgs += [{"role": m.papel, "content": m.conteudo} for m in mensagens]
        try:
            resp = self._cliente.chat.completions.create(
                model=self.modelo,
                messages=msgs,
                max_tokens=max_tokens,
                temperature=temperatura,
                response_format={"type": "json_object"},
                timeout=timeout_s,
            )
        except Exception as e:  # noqa: BLE001 - qualquer falha de rede/API vira erro controlado (503 na API)
            return resultado_de_erro(
                f"{self.nome}: {type(e).__name__}", int((time.perf_counter() - inicio) * 1000)
            )
        latencia = int((time.perf_counter() - inicio) * 1000)
        texto = (resp.choices[0].message.content or "") if resp.choices else ""
        uso = getattr(resp, "usage", None)
        return resultado_de_texto(
            texto,
            schema,
            getattr(uso, "prompt_tokens", 0) or 0,
            getattr(uso, "completion_tokens", 0) or 0,
            latencia,
        )


# Nome antigo mantido para quem importa OpenAILLM.
def OpenAILLM(modelo: str, api_key: str) -> OpenAICompativelLLM:  # noqa: N802
    return OpenAICompativelLLM("openai", modelo, api_key)
