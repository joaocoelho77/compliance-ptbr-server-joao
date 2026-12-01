"""Índice híbrido em memória: BM25 (bm25s) + cosseno (numpy), fundidos por RRF (k_rrf=60).

Sem banco vetorial: o corpus tem algumas dezenas de trechos. Os vetores podem ser salvos em
data/index/<cenario>/ (vectors.npy + manifest.json) para não recalcular embeddings pagos no servidor.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import bm25s
import numpy as np

from app.rag.embeddings import EmbeddingProvider
from app.rag.tokenizacao import tokens
from app.schemas import Trecho

K_RRF = 60


def texto_indexado(t: Trecho) -> str:
    return f"{t.titulo_item}. {t.texto}"


class IndiceHibrido:
    def __init__(
        self,
        trechos: list[Trecho],
        embedder: EmbeddingProvider | None,
        vetores: np.ndarray | None = None,
    ):
        self.trechos = trechos
        self.embedder = embedder
        self._bm25 = bm25s.BM25()
        corpus_tokens = [tokens(texto_indexado(t)) or ["_vazio_"] for t in trechos]
        self._bm25.index(corpus_tokens, show_progress=False)
        if embedder is None:
            self.vetores = None
        elif vetores is not None:
            self.vetores = vetores
        else:
            self.vetores = embedder.embed([texto_indexado(t) for t in trechos])

    def buscar(self, consulta: str, permitidos: set[str], k: int) -> list[tuple[Trecho, float]]:
        """BM25 + cosseno (se houver embedder), fundidos por RRF (k_rrf=60), só trecho_id em 'permitidos'."""
        mascara = np.array([t.trecho_id in permitidos for t in self.trechos])
        if not mascara.any():
            return []
        rrf = np.zeros(len(self.trechos))

        q_tokens = tokens(consulta)
        if q_tokens:
            bm = np.asarray(self._bm25.get_scores(q_tokens), dtype=float)
            self._somar_rrf(rrf, bm, mascara)
        if self.embedder is not None and self.vetores is not None:
            q = self.embedder.embed([consulta])[0]
            cos = self.vetores @ q
            self._somar_rrf(rrf, cos, mascara)

        ordem = [i for i in np.argsort(-rrf, kind="stable") if mascara[i] and rrf[i] > 0]
        return [(self.trechos[i], float(rrf[i])) for i in ordem[:k]]

    @staticmethod
    def _somar_rrf(rrf: np.ndarray, scores: np.ndarray, mascara: np.ndarray) -> None:
        candidatos = [i for i in np.argsort(-scores, kind="stable") if mascara[i] and scores[i] > 0]
        for posicao, i in enumerate(candidatos, start=1):
            rrf[i] += 1.0 / (K_RRF + posicao)

    def salvar(self, pasta: Path, versao_base: str = "") -> None:
        pasta.mkdir(parents=True, exist_ok=True)
        if self.vetores is not None:
            np.save(pasta / "vectors.npy", self.vetores.astype(np.float32))
        manifest = {
            "versao_base": versao_base,
            "embedder": self.embedder.nome if self.embedder else "none",
            "dimensao": int(self.vetores.shape[1]) if self.vetores is not None else 0,
            "trechos": [t.trecho_id for t in self.trechos],
            "criado_em": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        (pasta / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    @classmethod
    def carregar(
        cls, pasta: Path, trechos: list[Trecho], embedder: EmbeddingProvider | None, versao_base: str = ""
    ) -> IndiceHibrido:
        """Carrega vetores salvos; falha (ValueError) se o manifest não corresponder ao corpus e ao embedder."""
        manifest_path = pasta / "manifest.json"
        if not manifest_path.exists():
            raise ValueError(f"índice não encontrado em {pasta}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        nome = embedder.nome if embedder else "none"
        if manifest.get("embedder") != nome:
            raise ValueError(f"índice gerado com embedder {manifest.get('embedder')}, esperado {nome}")
        if versao_base and manifest.get("versao_base") != versao_base:
            raise ValueError(
                "índice desatualizado: versao_base do corpus mudou (rode scripts/build_index.py)"
            )
        if manifest.get("trechos") != [t.trecho_id for t in trechos]:
            raise ValueError("índice desatualizado: lista de trechos mudou (rode scripts/build_index.py)")
        vetores = np.load(pasta / "vectors.npy") if embedder is not None else None
        return cls(trechos, embedder, vetores=vetores)
