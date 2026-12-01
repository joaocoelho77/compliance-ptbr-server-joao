"""Detector de abuso em memória: varredura (404/405 e caminhos-isca), força bruta (401/403) e bloqueio temporário.

Estado em memória (uma instância do servidor). Limitação declarada no README.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import datetime

from app.observability.store import Store
from app.schemas import EventoSeguranca

# TODO(seguranca): revisar a lista de caminhos-isca com o que aparecer nos logs reais da demo.
CAMINHOS_ISCA = ("/.env", "/wp-admin", "/wp-login.php", "/.git", "/phpmyadmin", "/admin.php", "/config.json")


ROTAS_COM_TOKEN = ("/api/v1/admin", "/api/v1/atendimentos", "/api/v1/registro")


class DetectorAbuso:
    def __init__(self, janela_s: int, limite_404: int, limite_401: int, bloqueio_s: int, store: Store | None):
        self.janela_s = janela_s
        self.limite_404 = limite_404
        self.limite_401 = limite_401
        self.bloqueio_s = bloqueio_s
        self.store = store
        self._404: dict[str, deque[float]] = defaultdict(deque)
        self._401: dict[str, deque[float]] = defaultdict(deque)
        self._bloqueados: dict[str, float] = {}

    def bloqueado(self, ip_hash: str) -> bool:
        ate = self._bloqueados.get(ip_hash)
        if ate is None:
            return False
        if time.monotonic() >= ate:
            del self._bloqueados[ip_hash]
            return False
        return True

    def _janela(self, fila: deque[float], agora: float) -> int:
        while fila and agora - fila[0] > self.janela_s:
            fila.popleft()
        return len(fila)

    def observar(self, ip_hash: str, rota: str, metodo: str, status_http: int) -> list[EventoSeguranca]:
        agora = time.monotonic()
        ts = datetime.now().astimezone()
        eventos: list[EventoSeguranca] = []

        def evento(tipo: str, detalhe: str) -> None:
            eventos.append(
                EventoSeguranca(
                    ts=ts,
                    tipo=tipo,
                    ip_hash=ip_hash,
                    rota=rota[:200],
                    metodo=metodo,
                    status_http=status_http,
                    detalhe=detalhe,
                )
            )

        if rota.lower().startswith(CAMINHOS_ISCA):
            evento("caminho_isca", f"acesso a caminho-isca {rota[:80]}")
        if status_http in (404, 405):
            self._404[ip_hash].append(agora)
            n = self._janela(self._404[ip_hash], agora)
            if n > self.limite_404 and not self.bloqueado(ip_hash):
                evento("varredura", f"{n} respostas 404/405 em {self.janela_s} s (limite {self.limite_404})")
        if status_http in (401, 403) and rota.startswith(ROTAS_COM_TOKEN):
            self._401[ip_hash].append(agora)
            n = self._janela(self._401[ip_hash], agora)
            if n > self.limite_401 and not self.bloqueado(ip_hash):
                evento(
                    "forca_bruta",
                    f"{n} tokens admin inválidos em {self.janela_s} s (limite {self.limite_401})",
                )

        if any(e.tipo in ("varredura", "forca_bruta") for e in eventos):
            self._bloqueados[ip_hash] = agora + self.bloqueio_s
            evento("bloqueio_ip", f"endereço bloqueado por {self.bloqueio_s} s")
        # TODO(seguranca): persistir bloqueios entre reinícios? (hoje somem num redeploy) e expor contagem em /admin.

        if self.store is not None:
            for e in eventos:
                self.store.registrar_evento(e)
        return eventos
