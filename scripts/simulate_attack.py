"""Reproduz eventos sintéticos no detector local e escreve um relatório JSON em stdout.

    python scripts/simulate_attack.py --cenario todos

Usa SQLite em memória, sem HTTP, tokens ou alterações no banco da aplicação.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.observability.store import Store  # noqa: E402
from app.observability.triage import triar  # noqa: E402
from app.schemas import AlertaIncidente, EventoSeguranca  # noqa: E402
from app.security.abuse_detector import DetectorAbuso  # noqa: E402
from app.security.client_ip import hash_ip  # noqa: E402


def simular(cenario: str) -> AlertaIncidente:
    inicio = datetime.now().astimezone()
    store = Store(":memory:")
    # Limiares pequenos e fixos para verificar a transição para bloqueio com poucas amostras.
    detector = DetectorAbuso(janela_s=60, limite_404=1, limite_401=1, bloqueio_s=60, store=store)
    for nome, rota, codigo, ip in (
        ("varredura", "/amostra", 404, "192.0.2.1"),
        ("forca_bruta", "/api/v1/atendimentos", 401, "192.0.2.2"),
    ):
        if cenario in (nome, "todos"):
            identificador = hash_ip(ip, "simulacao")
            for _ in range(2):
                detector.observar(identificador, rota, "GET", codigo)
            if not detector.bloqueado(identificador):
                raise RuntimeError("O detector não registrou o bloqueio esperado.")
    if cenario in ("rate_limit", "todos"):
        store.registrar_evento(
            EventoSeguranca(
                ts=inicio,
                tipo="rate_limit",
                ip_hash=hash_ip("192.0.2.3", "simulacao"),
                rota="/api/v1/chat",
                metodo="POST",
                status_http=429,
                detalhe="amostra sintética",
            )
        )
    eventos = store.eventos_desde(inicio)
    if not eventos:
        raise RuntimeError("Nenhum evento recuperado da simulação.")
    alerta = triar(eventos, llm=None, simulado=True)
    store.salvar_alerta(alerta)
    return store.ultimos_alertas(1, incluir_simulados=True)[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cenario", choices=["rate_limit", "varredura", "forca_bruta", "todos"], default="todos"
    )
    try:
        alerta = simular(parser.parse_args().cenario)
        print(alerta.model_dump_json())
    except (sqlite3.Error, OSError, RuntimeError) as exc:
        print(f"Falha na simulação local ({type(exc).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
