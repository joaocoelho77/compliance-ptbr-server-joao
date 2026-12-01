"""Gera data/index/<cenario>/ (vetores + manifest.json com o hash do corpus).

    python scripts/build_index.py --cenario oficial
    python scripts/build_index.py --cenario adversarial

O índice adversarial é separado e só é usado pela avaliação. Nunca indexa data/eval/.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.config import get_settings  # noqa: E402
from app.rag.retriever import construir_base  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--cenario", choices=["oficial", "adversarial"], required=True)
    args = p.parse_args()

    s = get_settings()
    base = construir_base(s, args.cenario, usar_indice_salvo=False)
    destino = s.caminho(s.index_dir) / args.cenario
    base.indice.salvar(destino, base.registro.versao_base)
    print(
        f"índice {args.cenario}: {len(base.indice.trechos)} trechos, embedder={s.embeddings_provider}, "
        f"{base.registro.versao_base} -> {destino.relative_to(RAIZ)}/manifest.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
