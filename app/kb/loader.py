"""Leitura dos documentos .md do corpus: front-matter YAML validado como DocumentoMeta.

Recusa documentos com `ficticio: false` (o modelo só aceita True) e falha com erro claro
quando o front-matter é inválido.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import ValidationError

from app.schemas import DocumentoMeta

_RE_FRONT = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)
_RE_ITEM = re.compile(r"^## ([0-9A-Z]+\.\d+) (.+)$", re.M)


class ErroCorpus(ValueError):
    """Documento do corpus inválido."""


def ler_documento(caminho: Path) -> tuple[DocumentoMeta, str]:
    texto = caminho.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = _RE_FRONT.match(texto)
    if not m:
        raise ErroCorpus(f"{caminho.name}: front-matter YAML ausente (o arquivo deve começar com '---')")
    try:
        dados = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        raise ErroCorpus(f"{caminho.name}: YAML inválido: {e}") from e
    if dados.get("ficticio") is not True:
        raise ErroCorpus(f"{caminho.name}: todo documento precisa de 'ficticio: true'")
    if "regras" in dados and dados["regras"] is not None:
        dados["regras"] = {str(k): str(v) for k, v in dados["regras"].items()}
    try:
        meta = DocumentoMeta.model_validate(dados)
    except ValidationError as e:
        raise ErroCorpus(f"{caminho.name}: front-matter inválido: {e}") from e
    return meta, m.group(2)


def carregar_corpus(
    pasta: Path, excluir_doc_ids: set[str] | frozenset[str] = frozenset()
) -> list[tuple[DocumentoMeta, str]]:
    """Lê todos os .md da pasta (ordem alfabética), exceto os doc_id excluídos."""
    if not pasta.is_dir():
        raise ErroCorpus(f"pasta do corpus não encontrada: {pasta}")
    docs = []
    for caminho in sorted(pasta.glob("*.md")):
        meta, corpo = ler_documento(caminho)
        if meta.doc_id in excluir_doc_ids:
            continue
        docs.append((meta, corpo))
    return docs


def validar_documento(meta: DocumentoMeta, corpo: str) -> list[str]:  # lista de erros
    """Exige: título com (FICTÍCIO), linha 'Versão: X. Vigência...', itens '## N.N Título', chaves de 'regras' existentes."""
    erros: list[str] = []
    linhas = [linha for linha in corpo.splitlines() if linha.strip()]
    if not linhas or not linhas[0].startswith("# ") or "(FICTÍCIO)" not in linhas[0]:
        erros.append("título '# ... (FICTÍCIO)' ausente na primeira linha")
    linha_versao = next((linha for linha in linhas if linha.startswith("Versão: ")), None)
    if linha_versao is None:
        erros.append("linha 'Versão: X. Vigência no cenário: ...' ausente")
    else:
        if not linha_versao.startswith(f"Versão: {meta.versao}."):
            erros.append(f"linha de versão não corresponde a versao={meta.versao}")
        if "Vigência" not in linha_versao:
            erros.append("linha de versão sem 'Vigência'")
    itens = _RE_ITEM.findall(corpo)
    if not itens:
        erros.append("nenhum item numerado '## N.N Título'")
    numeros = [n for n, _ in itens]
    repetidos = {n for n in numeros if numeros.count(n) > 1}
    if repetidos:
        erros.append(f"itens repetidos: {sorted(repetidos)}")
    for item in meta.regras:
        if item not in numeros:
            erros.append(f"chave de regra aponta para item inexistente: {item}")
    if meta.vigencia_fim is not None and meta.vigencia_fim < meta.vigencia_inicio:
        erros.append("vigencia_fim anterior a vigencia_inicio")
    return erros
