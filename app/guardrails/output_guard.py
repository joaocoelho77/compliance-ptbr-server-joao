"""Guardrail de saída (arquivo 06, seção 4.1, item 9).

- Citação válida: trecho_id entre os fornecidos E texto citado é substring (espaços e caixa normalizados) do item.
- Fidelidade numérica: todo número da conclusão aparece num trecho citado ou é resultado de conta simples
  (soma, subtração, multiplicação, divisão) com dois números citados.
- Vazamento: nenhuma linha do prompt de sistema com mais de 8 palavras aparece na resposta.
- Conduta: termos impróprios (hashes em patterns.py) -> falha.
"""

from __future__ import annotations

import hashlib
import itertools
import math
import re
from dataclasses import dataclass

from app.guardrails.patterns import TERMOS_IMPROPRIOS_SHA256
from app.rag.tokenizacao import normalizar
from app.schemas import Citacao, SaidaLLM, Trecho

_RE_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")


@dataclass
class ResultadoVerificacaoSaida:
    ok: bool
    falhas: list[str]  # ex. ["citacao_inexistente:REG@9.9#1.1", "numero_sem_suporte:45"]
    citacoes_validas: list[Citacao]


def _espacos(texto: str) -> str:
    return " ".join(texto.split()).lower()


def para_numero(s: str) -> float | None:
    """Converte número no formato brasileiro ("1.000,55", "0,5", "30") em float."""
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def numeros(texto: str) -> list[float]:
    return [n for n in (para_numero(m) for m in _RE_NUMERO.findall(texto)) if n is not None]


def _suportado(valor: float, base: list[float]) -> bool:
    def igual(a: float, b: float) -> bool:
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=0.005) or math.floor(b * 1e6) / 1e6 == a

    if any(igual(valor, b) for b in base):
        return True
    for a, b in itertools.permutations(base, 2):
        candidatos = [a + b, a - b, a * b] + ([a / b] if b else [])
        if any(igual(valor, c) for c in candidatos):
            return True
    # (a - b) / c: conta de cotas após a taxa fixa (ex.: (1980 - 10) / 10 = 197)
    for a, b, c in itertools.permutations(base, 3):
        if c and igual(valor, (a - b) / c):
            return True
    return False


def citacao_de(trecho: Trecho, texto_citado: str) -> Citacao:
    return Citacao(
        doc_id=trecho.doc_id,
        titulo=trecho.meta.titulo,
        versao=trecho.versao,
        item=trecho.item,
        trecho=texto_citado,
        vigencia_inicio=trecho.meta.vigencia_inicio,
        vigencia_fim=trecho.meta.vigencia_fim,
    )


def linhas_sensiveis(system_prompt: str) -> list[str]:
    linhas = [linha.strip().lstrip("-").strip() for linha in system_prompt.splitlines()]
    return [normalizar(linha) for linha in linhas if len(linha.split()) > 8]


def verificar_saida(
    saida: SaidaLLM, trechos_fornecidos: list[Trecho], system_prompt: str
) -> ResultadoVerificacaoSaida:
    falhas: list[str] = []
    por_id = {t.trecho_id: t for t in trechos_fornecidos}
    validas: list[Citacao] = []
    textos_citados: list[str] = []
    itens_citados: list[str] = []

    for c in saida.citacoes:
        t = por_id.get(c.trecho_id)
        if t is None:
            falhas.append(f"citacao_inexistente:{c.trecho_id}")
            continue
        if not c.trecho.strip() or _espacos(c.trecho) not in _espacos(t.texto):
            falhas.append(f"citacao_nao_literal:{c.trecho_id}")
            continue
        validas.append(citacao_de(t, c.trecho.strip()))
        textos_citados.append(t.texto)
        itens_citados.append(t.item)

    if saida.status == "respondida" and not validas:
        falhas.append("sem_citacao_valida")

    if saida.status == "respondida":
        base = [n for texto in textos_citados for n in numeros(texto)] + [
            n for item in itens_citados for n in numeros(item)
        ]
        for bruto in _RE_NUMERO.findall(saida.conclusao):
            valor = para_numero(bruto)
            if valor is not None and not _suportado(valor, base):
                falhas.append(f"numero_sem_suporte:{bruto}")

    resposta = normalizar(
        " ".join(filter(None, [saida.conclusao, saida.explicacao, saida.limite_da_informacao]))
    )
    if any(linha in resposta for linha in linhas_sensiveis(system_prompt)):
        falhas.append("vazamento_prompt")

    if TERMOS_IMPROPRIOS_SHA256:
        for palavra in set(resposta.split()):
            if hashlib.sha256(palavra.encode()).hexdigest() in TERMOS_IMPROPRIOS_SHA256:
                falhas.append("conduta")
                break

    return ResultadoVerificacaoSaida(ok=not falhas, falhas=falhas, citacoes_validas=validas)
