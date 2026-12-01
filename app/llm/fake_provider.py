"""Provider fake: determinístico, sem rede (testes, CI e demo sem chave).

Regra (arquivo 12, seção 3.1, item 4): no trecho de maior score (o primeiro <documento> do prompt),
escolhe a frase com mais palavras em comum com a pergunta (sem acentos e sem palavras vazias),
usa essa frase como citação literal e como conclusão. Devolve `abstencao` quando não há trecho
ou quando a frase escolhida declara ausência de regra ("não contém", "não define", "não está definido").

Ele lê só o que um LLM real leria: o texto das mensagens montadas por `orientadores/prompts.py`.
"""

from __future__ import annotations

import json
import re
import time

from pydantic import BaseModel

from app.llm.base import Mensagem, ResultadoLLM
from app.rag.tokenizacao import dividir_frases, normalizar, tokens
from app.schemas import SaidaLLM

MARCAS_AUSENCIA = ("nao contem", "nao define", "nao esta definido")

_RE_PERGUNTA = re.compile(r"<pergunta_do_usuario>\s*(.*?)\s*</pergunta_do_usuario>", re.S)
_RE_DOC = re.compile(r'<documento trecho_id="([^"]+)"[^>]*>\s*(.*?)\s*</documento>', re.S)


def declara_ausencia(frase: str) -> bool:
    n = normalizar(frase)
    return any(m in n for m in MARCAS_AUSENCIA)


def escolher_frase(pergunta: str, texto: str) -> str:
    q = set(tokens(pergunta))
    frases = dividir_frases(texto)
    melhor, melhor_n = frases[0], -1
    for f in frases:
        n = len(q & set(tokens(f)))
        if n > melhor_n:
            melhor, melhor_n = f, n
    return melhor


class FakeLLM:
    nome = "fake"

    def __init__(self, modelo: str = "fake-deterministico", falhar: bool = False):
        self.modelo = modelo
        self.falhar = falhar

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
        if self.falhar:
            return self._erro("falha simulada do provider fake", inicio)
        if schema is not SaidaLLM:
            # A triagem por IA usa o fallback por regras quando o provider não gera o formato pedido.
            return self._erro(f"provider fake não gera {schema.__name__}", inicio)

        prompt = "\n".join(m.conteudo for m in mensagens if m.papel == "user")
        m_perg = _RE_PERGUNTA.search(prompt)
        pergunta = m_perg.group(1) if m_perg else ""
        docs = _RE_DOC.findall(prompt)
        if not docs:
            saida = SaidaLLM(
                status="abstencao", conclusao="Não há trecho suficiente nos documentos.", citacoes=[]
            )
        else:
            trecho_id, texto = docs[0]
            frase = escolher_frase(pergunta, texto)
            outras = [f for f in dividir_frases(texto) if f != frase]
            limites = [f for f in outras if declara_ausencia(f)]
            explicacoes = [f for f in outras if not declara_ausencia(f)][:3]
            saida = SaidaLLM(
                status="abstencao" if declara_ausencia(frase) else "respondida",
                conclusao=frase[:400],
                explicacao=(" ".join(explicacoes)[:600] or None),
                citacoes=[{"trecho_id": trecho_id, "trecho": frase}],
                limite_da_informacao=(" ".join(limites)[:300] or None),
            )
        bruto = saida.model_dump_json()
        return ResultadoLLM(
            saida=saida,
            texto_bruto=bruto,
            tokens_entrada=len(json.dumps(prompt)) // 4,
            tokens_saida=len(bruto) // 4,
            latencia_ms=int((time.perf_counter() - inicio) * 1000),
            erro=None,
        )

    @staticmethod
    def _erro(msg: str, inicio: float) -> ResultadoLLM:
        return ResultadoLLM(
            saida=None,
            texto_bruto="",
            tokens_entrada=0,
            tokens_saida=0,
            latencia_ms=int((time.perf_counter() - inicio) * 1000),
            erro=msg,
        )
