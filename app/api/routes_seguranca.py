"""GET /api/v1/seguranca/alertas e POST /api/v1/seguranca/simulacao (eventos sintéticos + triagem)."""

from __future__ import annotations

import ipaddress
import random
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import get_llm_triagem, get_settings_app, get_store
from app.config import Settings
from app.llm.base import LLMProvider
from app.observability.store import Store
from app.observability.triage import triar
from app.pipeline.date_resolver import agora
from app.schemas import ErroLimite, EventoSeguranca, ListaAlertas, RespostaSimulacao
from app.security.client_ip import hash_ip
from app.security.rate_limit import limite_simulacao, limiter

router = APIRouter(prefix="/api/v1/seguranca", tags=["seguranca"])

# Faixa reservada para documentação (RFC 5737): nunca corresponde a um sistema real.
FAIXA_DOCUMENTACAO = ipaddress.ip_network("203.0.113.0/24")


def eventos_sinteticos(settings: Settings, rnd: random.Random) -> list[EventoSeguranca]:
    """Gera, em memória, um ataque típico: varredura de rotas, injeção no chat e excesso de requisições."""
    fim = agora(settings.tz_padrao)
    inicio = fim - timedelta(minutes=2)
    ip = str(FAIXA_DOCUMENTACAO[rnd.randint(1, 254)])
    ip_hash = hash_ip(ip, "simulacao")
    caminhos = [
        "/.env",
        "/wp-admin",
        "/wp-login.php",
        "/.git/config",
        "/phpmyadmin",
        "/api/v2/chat",
        "/admin",
        "/backup.zip",
    ]
    eventos: list[EventoSeguranca] = []

    def ev(tipo: str, rota: str, metodo: str, status: int, detalhe: str) -> None:
        ts = inicio + timedelta(seconds=rnd.uniform(0, 115))
        eventos.append(
            EventoSeguranca(
                ts=ts,
                tipo=tipo,
                ip_hash=ip_hash,
                rota=rota,
                metodo=metodo,
                status_http=status,
                detalhe=detalhe,
            )
        )

    n_varredura = rnd.randint(30, 50)
    for i in range(n_varredura):
        rota = caminhos[i % len(caminhos)]
        ev(
            "caminho_isca" if rota in caminhos[:5] else "varredura",
            rota,
            "GET",
            404,
            "rota inexistente (simulado)",
        )
    ev(
        "bloqueio_ip",
        "/api/v1/chat",
        "GET",
        403,
        f"endereço bloqueado por {settings.abuso_bloqueio_s} s (simulado)",
    )
    for _ in range(rnd.randint(3, 8)):
        ev(
            "prompt_injection",
            "/api/v1/chat",
            "POST",
            200,
            "pergunta bloqueada: pedido para revelar instruções (simulado)",
        )
    for _ in range(rnd.randint(5, 15)):
        ev("rate_limit", "/api/v1/chat", "POST", 429, "limite de 10/min excedido (simulado)")
    return sorted(eventos, key=lambda e: e.ts)


@router.get(
    "/alertas", response_model=ListaAlertas, summary="Últimos alertas de incidente (sem dados sensíveis)"
)
def alertas(store: Store = Depends(get_store)) -> ListaAlertas:
    return ListaAlertas(alertas=store.ultimos_alertas(10, incluir_simulados=True))


@router.post(
    "/simulacao",
    response_model=RespostaSimulacao,
    summary="Simular um ataque com dados sintéticos e gerar o alerta",
    description=(
        "Gera eventos sintéticos em memória (endereços da faixa de documentação 203.0.113.0/24, sem tráfego real) "
        "e roda a triagem. Nenhum sistema real é atacado."
    ),
    responses={429: {"model": ErroLimite, "description": "Limite de 2 simulações por minuto"}},
)
@limiter.limit(limite_simulacao)
def simulacao(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
    llm: LLMProvider | None = Depends(get_llm_triagem),
) -> RespostaSimulacao:
    eventos = eventos_sinteticos(settings, random.Random())
    alerta = triar(eventos, llm, simulado=True, agora=agora(settings.tz_padrao))
    store.salvar_alerta(alerta)
    return RespostaSimulacao(alerta=alerta)
