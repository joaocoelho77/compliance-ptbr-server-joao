"""Gera o OpenAPI do app e compara com contracts/openapi.yaml (a fonte da verdade do contrato).

    python scripts/export_openapi.py --check contracts/openapi.yaml   # falha se divergir (CI)
    python scripts/export_openapi.py --write contracts/openapi.yaml   # atualiza o contrato (revisar no PR!)

Depois de --write, rode `npm run sync:contract` no web.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("DB_PATH", ":memory:")
os.environ.setdefault("EXPOR_DOCS", "true")

import yaml  # noqa: E402

CABECALHO = (
    "# Contrato da API do server (FONTE DA VERDADE). Gerado por scripts/export_openapi.py --write.\n"
    "# Não editar à mão: mude app/schemas.py ou as rotas, regenere e revise o diff no PR.\n"
    "# O web copia este arquivo com `npm run sync:contract`.\n"
)


def gerar() -> dict:
    from app.config import Settings
    from app.main import create_app

    app = create_app(Settings(_env_file=None, db_path=":memory:", expor_docs=True, log_level="WARNING"))
    spec = app.openapi()
    spec["info"]["version"] = "1"  # o contrato não muda a cada versão do app
    return spec


def para_yaml(spec: dict) -> str:
    return CABECALHO + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=120)


def main() -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", type=Path)
    g.add_argument("--write", type=Path)
    args = p.parse_args()

    spec = gerar()
    if args.write:
        args.write.write_text(para_yaml(spec), encoding="utf-8", newline="\n")
        print(f"contrato gravado em {args.write}")
        return 0

    atual = yaml.safe_load(args.check.read_text(encoding="utf-8"))
    if atual == spec:
        print(f"contrato OK: {args.check} corresponde ao app ({len(spec['paths'])} caminhos)")
        return 0
    faltam = set(spec["paths"]) ^ set(atual.get("paths", {}))
    print(
        f"contrato DIVERGENTE de {args.check}. Caminhos diferentes: {sorted(faltam) or 'nenhum (diferença em schemas)'}"
    )
    print("Rode: python scripts/export_openapi.py --write contracts/openapi.yaml e revise o diff.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
