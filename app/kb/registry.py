"""Catálogo em memória do corpus: documentos, versões, trechos, chaves de regra e versão da base."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from app.kb.chunker import dividir_em_trechos, linha_vigencia
from app.kb.loader import carregar_corpus
from app.schemas import DocumentoMeta, Trecho


@dataclass
class DocumentoCarregado:
    meta: DocumentoMeta
    corpo: str
    trechos: list[Trecho]

    @property
    def linha_vigencia(self) -> str:
        return linha_vigencia(self.corpo)


@dataclass
class Registro:
    pasta: Path
    documentos: dict[str, DocumentoCarregado] = field(default_factory=dict)  # "REG@2.0" -> doc
    versao_base: str = ""

    @property
    def trechos(self) -> list[Trecho]:
        return [t for d in self.documentos.values() for t in d.trechos]

    def trecho(self, trecho_id: str) -> Trecho | None:
        chave, _, item = trecho_id.partition("#")
        doc = self.documentos.get(chave)
        if doc is None:
            return None
        return next((t for t in doc.trechos if t.item == item), None)

    def documento(self, doc_id: str, versao: str) -> DocumentoCarregado | None:
        return self.documentos.get(f"{doc_id}@{versao}")


def hash_corpus(pasta: Path) -> str:
    """SHA-256 dos arquivos do corpus (nome + conteúdo), 7 caracteres, prefixo 'base-'."""
    h = hashlib.sha256()
    for caminho in sorted(pasta.glob("*.md")):
        h.update(caminho.name.encode())
        h.update(caminho.read_bytes().replace(b"\r\n", b"\n"))
    return "base-" + h.hexdigest()[:7]


def carregar_registro(pasta: Path, excluir_doc_ids: set[str] | frozenset[str] = frozenset()) -> Registro:
    reg = Registro(pasta=pasta, versao_base=hash_corpus(pasta))
    for meta, corpo in carregar_corpus(pasta, excluir_doc_ids):
        reg.documentos[meta.chave] = DocumentoCarregado(meta, corpo, dividir_em_trechos(meta, corpo))
    return reg
