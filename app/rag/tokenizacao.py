"""Normalização e tokenização de texto em português (sem dependências externas).

Usado pelo BM25, pelo embedder `hash`, pela medida de cobertura (evidência) e pelo provider fake.
O "radical" é propositalmente simples: tira acentos, caixa e plural e corta em 5 letras
("transferência" e "transferir" -> "trans"; "aprovada" e "aprovação" -> "aprov").
"""

from __future__ import annotations

import re
import unicodedata

STOPWORDS: frozenset[str] = frozenset(
    """
    a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para pra
    com sem sob sobre entre ate apos e ou mas se que qual quais quanto quantos quanta quantas como
    quando onde porque por que eu tu ele ela nos vos eles elas meu minha meus minhas seu sua seus suas
    nosso nossa me te lhe isso isto esse essa este esta aquele aquela ja nao sim ao aos a la lo
    ser e sao foi era estar esta estao ter tem tenho vou vai posso pode podem preciso quero existe
    ha mais menos muito pouco tambem so the of to and is are
    """.split()
)

_RE_TOKEN = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)*")


def sem_acentos(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalizar(texto: str) -> str:
    """Minúsculas, sem acentos e com espaços colapsados."""
    return re.sub(r"\s+", " ", sem_acentos(texto).lower()).strip()


def radical(palavra: str) -> str:
    if palavra[0].isdigit():
        return palavra
    if len(palavra) > 3 and palavra.endswith("s"):
        palavra = palavra[:-1]
    return palavra[:5]


def palavras(texto: str) -> list[str]:
    """Palavras normalizadas, sem stopwords (sem radical)."""
    return [t for t in _RE_TOKEN.findall(normalizar(texto)) if t not in STOPWORDS]


def tokens(texto: str) -> list[str]:
    """Radicais das palavras de conteúdo (usado por BM25, hash e cobertura)."""
    return [radical(p) for p in palavras(texto)]


def cobertura(consulta: str, texto: str) -> float:
    """Fração dos radicais distintos da consulta que aparecem no texto (0 a 1)."""
    q = set(tokens(consulta))
    if not q:
        return 0.0
    return len(q & set(tokens(texto))) / len(q)


def dividir_frases(texto: str) -> list[str]:
    """Divide um item em frases, sem quebrar números como "1.000,00" ou "7.2"."""
    partes = re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ<\-])", texto.strip())
    return [p.strip() for p in partes if p.strip()]
