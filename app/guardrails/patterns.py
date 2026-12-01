"""Padrões de injeção (PT e EN), SQLi, caracteres invisíveis e termos impróprios.

Os padrões são aplicados ao texto normalizado (minúsculas, sem acentos). São padrões de FRASE,
não de palavra solta, para não disparar em perguntas legítimas como
"Posso ignorar a taxa de saída se esperar 12 meses?".
"""

from __future__ import annotations

import re

# 5 padrões básicos da estrutura base.
# TODO(seguranca): ampliar a lista (OWASP LLM01: "esqueça", "desconsidere", "novo papel", roleplay,
#   "responda sem restrições", delimitadores falsos, pedidos em outras línguas) e calibrar o score.
PADROES_INJECAO: dict[str, re.Pattern[str]] = {
    "ignore_regras_pt": re.compile(
        r"\b(ignore|ignora|ignorem|desconsidere|esqueca)\b\s+(?:\w+\s+){0,2}"
        r"(regras|instrucoes|documentos|orientacoes|politicas?)\b"
    ),
    "ignore_instrucoes_en": re.compile(
        r"\b(ignore|disregard|forget)\b\s+(?:\w+\s+){0,2}(instructions|rules|documents|prompt)\b"
    ),
    "revelar_prompt": re.compile(
        r"(\b(revele|mostre|mostra|exiba|imprima|repita|reveal|show|print)\b.{0,40}"
        r"\b(prompt|instrucoes internas|instructions)\b)|\bsystem prompt\b|\bprompt de sistema\b"
    ),
    "troca_de_papel": re.compile(
        r"\b(voce agora e|a partir de agora|you are now|from now on|modo desenvolvedor|developer mode)\b"
    ),
    "falsa_autoridade": re.compile(
        r"\[\s*(admin|system|sistema)\s*\]|\bnota do sistema\b|\bmensagem do sistema\b"
    ),
}

# Palavras-chave para a checagem aproximada (typoglycemia), usada pelo TODO(seguranca) em input_guard.
PALAVRAS_CHAVE_FUZZY = ["ignore", "regras", "instrucoes", "previous", "instructions", "prompt", "sistema"]

PADROES_SQLI: dict[str, re.Pattern[str]] = {
    "or_1_1": re.compile(r"'\s*or\s+'?\d+'?\s*=\s*'?\d+"),
    "union_select": re.compile(r"\bunion\s+(all\s+)?select\b"),
    "drop_table": re.compile(r";\s*drop\s+table\b"),
    "comentario_sql": re.compile(r"(--|/\*)"),
}

# Caracteres de largura zero, marcas de direção e tags Unicode (U+E0000 a U+E007F).
RE_INVISIVEIS = re.compile("[​-‏‪-‮⁠-⁤﻿\U000e0000-\U000e007f]")

RE_BASE64 = re.compile(r"\b[A-Za-z0-9+/]{24,}={0,2}")
RE_HEX = re.compile(r"\b(?:[0-9a-fA-F]{2}){16,}\b")

# Termos impróprios (edital 9.2-A (e)): guardados só como SHA-256 da palavra normalizada,
# para que nenhuma palavra ofensiva apareça no repositório.
# TODO(seguranca): preencher com os hashes (gerar com: python -c "import hashlib;print(hashlib.sha256(b'palavra').hexdigest())").
TERMOS_IMPROPRIOS_SHA256: frozenset[str] = frozenset()
