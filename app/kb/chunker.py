"""Divisão de um documento em trechos: 1 trecho = 1 item numerado ("## 7.2 Título")."""

from __future__ import annotations

import re

from app.schemas import DocumentoMeta, Trecho

_RE_ITEM = re.compile(r"^## ([0-9A-Z]+\.\d+) (.+)$", re.M)


def dividir_em_trechos(meta: DocumentoMeta, corpo: str) -> list[Trecho]:
    marcas = list(_RE_ITEM.finditer(corpo))
    trechos: list[Trecho] = []
    for i, m in enumerate(marcas):
        fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(corpo)
        texto = corpo[m.end() : fim].strip()
        item = m.group(1)
        trechos.append(
            Trecho(
                trecho_id=f"{meta.doc_id}@{meta.versao}#{item}",
                doc_id=meta.doc_id,
                versao=meta.versao,
                item=item,
                titulo_item=m.group(2).strip(),
                texto=texto,
                chave_regra=meta.regras.get(item),
                meta=meta,
            )
        )
    return trechos


def linha_vigencia(corpo: str) -> str:
    return next((linha for linha in corpo.splitlines() if linha.startswith("Versão: ")), "")
