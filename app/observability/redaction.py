"""Mascara dados pessoais e segredos antes de gravar (e-mail, CPF, telefone, sequências que parecem chave)."""

from __future__ import annotations

import re

_REGRAS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(sk|pk|rk)-[A-Za-z0-9_-]{8,}\b"), "[chave]"),
    (re.compile(r"\b[A-Za-z0-9_-]{32,}\b"), "[chave]"),
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[email]"),
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[cpf]"),
    (re.compile(r"(\+?55\s?)?\(?\b\d{2}\)?\s?9?\d{4}[-\s]?\d{4}\b"), "[telefone]"),
]


def mascarar(texto: str, limite: int = 500) -> str:
    for rx, sub in _REGRAS:
        texto = rx.sub(sub, texto)
    return texto[:limite]
