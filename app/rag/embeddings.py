"""Provedores de embeddings: hash (fake, determinístico), openai e fastembed (esqueletos).

Todos devolvem matriz (n, d) normalizada em L2. O `hash` usa os mesmos radicais do BM25
e serve para testes e CI sem rede; não mede semântica de verdade.
"""

from __future__ import annotations

import hashlib
from typing import Protocol

import numpy as np

from app.config import Settings
from app.rag.tokenizacao import tokens


class EmbeddingProvider(Protocol):
    nome: str
    dimensao: int

    def embed(self, textos: list[str]) -> np.ndarray: ...  # shape (n, d), normalizado L2


def _normalizar_l2(m: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(m, axis=1, keepdims=True)
    normas[normas == 0] = 1.0
    return m / normas


class HashEmbedder:
    """Saco de radicais com hashing estável (SHA-1) em `dimensao` posições. Sem rede, sem modelo."""

    nome = "hash"

    def __init__(self, dimensao: int = 512):
        self.dimensao = dimensao

    def _posicao(self, token: str) -> int:
        return (
            int.from_bytes(hashlib.sha1(token.encode(), usedforsecurity=False).digest()[:4], "big")
            % self.dimensao
        )

    def embed(self, textos: list[str]) -> np.ndarray:
        m = np.zeros((len(textos), self.dimensao), dtype=np.float32)
        for i, texto in enumerate(textos):
            for tok in tokens(texto):
                m[i, self._posicao(tok)] += 1.0
        return _normalizar_l2(m)


class OpenAIEmbedder:
    """Embeddings pela API da OpenAI (`text-embedding-3-small`). Vetores do corpus pré-calculados no build."""

    nome = "openai"

    def __init__(self, modelo: str, api_key: str, dimensao: int = 1536):
        self.modelo = modelo
        self.dimensao = dimensao
        self._api_key = api_key

    def embed(self, textos: list[str]) -> np.ndarray:
        # TODO(rag): chamar openai.OpenAI(api_key=...).embeddings.create(model=self.modelo, input=textos),
        # com timeout e tratamento de erro; normalizar com _normalizar_l2. Nunca registrar a chave em log.
        raise NotImplementedError(
            "TODO(rag): embeddings OpenAI ainda não implementados; use EMBEDDINGS_PROVIDER=hash"
        )


class FastEmbedEmbedder:
    """Embeddings locais com fastembed (`multilingual-e5-small`). Dependência opcional (1 GB+ de RAM)."""

    nome = "fastembed"

    def __init__(self, modelo: str = "intfloat/multilingual-e5-small", dimensao: int = 384):
        self.modelo = modelo
        self.dimensao = dimensao

    def embed(self, textos: list[str]) -> np.ndarray:
        # TODO(rag): importar fastembed sob demanda (requirements-local-embeddings.txt), usar prefixos
        # "query: "/"passage: " do e5 e verificar a licença da transitiva py_rust_stemmers antes de adotar.
        raise NotImplementedError("TODO(rag): fastembed ainda não implementado; use EMBEDDINGS_PROVIDER=hash")


def criar_embedder(settings: Settings) -> EmbeddingProvider | None:
    """None = só BM25."""
    match settings.embeddings_provider:
        case "hash":
            return HashEmbedder()
        case "openai":
            return OpenAIEmbedder(settings.embeddings_model, settings.openai_api_key)
        case "fastembed":
            return FastEmbedEmbedder()
        case _:
            return None
