"""Gera tráfego de teste SOMENTE contra o servidor local (rate limit, varredura, força bruta).

    python scripts/simulate_attack.py --url http://127.0.0.1:8000

Recusa qualquer host diferente de localhost e 127.0.0.1. Nunca aponte para a demo pública nem para terceiros.
"""

from __future__ import annotations

import argparse
import sys
from urllib.parse import urlparse

HOSTS_PERMITIDOS = {"localhost", "127.0.0.1"}


def validar_alvo(url: str) -> str:
    host = urlparse(url).hostname
    if host not in HOSTS_PERMITIDOS:
        raise SystemExit(f"recusado: o alvo precisa ser localhost ou 127.0.0.1 (recebido: {host!r})")
    return url.rstrip("/")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument("--cenario", choices=["rate_limit", "varredura", "forca_bruta", "todos"], default="todos")
    args = p.parse_args()
    alvo = validar_alvo(args.url)

    # TODO(seguranca): com httpx, enviar contra `alvo`:
    #   - rate_limit: 12 POST /api/v1/chat em menos de 1 minuto (espera 429 a partir da 11ª);
    #   - varredura: 20 GET em rotas inexistentes (/.env, /wp-admin...) (espera evento varredura e 403);
    #   - forca_bruta: 6 GET /api/v1/admin/eventos com X-Admin-Token errado (espera evento forca_bruta).
    #   Imprimir um resumo (status por requisição) e depois chamar POST /api/v1/admin/triagem com o token local.
    print(
        f"alvo validado: {alvo} (cenário {args.cenario}); simulação ainda não implementada: TODO(seguranca)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
