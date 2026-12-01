"""Rotas administrativas (cabeçalho X-Admin-Token). O web nunca chama estas rotas."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response

from app.api.deps import exigir_admin, get_llm_triagem, get_settings_app, get_store
from app.config import Settings
from app.llm.base import LLMProvider
from app.observability.store import Store
from app.observability.triage import triar
from app.pipeline.date_resolver import agora
from app.schemas import Erro, ErroLimite, ListaEventos, RespostaSimulacao
from app.security.rate_limit import limite_admin, limiter

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    responses={
        401: {"model": Erro, "description": "Token administrativo inválido"},
        403: {"model": Erro, "description": "Rotas administrativas desativadas ou endereço bloqueado"},
        429: {"model": ErroLimite, "description": "Limite de 5 requisições por minuto"},
    },
)


@router.post(
    "/triagem", response_model=RespostaSimulacao, summary="Triagem dos eventos reais da última janela"
)
@limiter.limit(limite_admin)
def triagem(
    request: Request,
    response: Response,
    _: None = Depends(exigir_admin),
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
    llm: LLMProvider | None = Depends(get_llm_triagem),
) -> RespostaSimulacao:
    fim = agora(settings.tz_padrao)
    eventos = store.eventos_desde(fim - timedelta(seconds=max(settings.abuso_janela_s, 3600)))
    alerta = triar(eventos, llm, simulado=False, agora=fim)
    store.salvar_alerta(alerta)
    return RespostaSimulacao(alerta=alerta)


@router.get("/eventos", response_model=ListaEventos, summary="Eventos de segurança recentes (24 h)")
@limiter.limit(limite_admin)
def eventos(
    request: Request,
    response: Response,
    _: None = Depends(exigir_admin),
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> ListaEventos:
    return ListaEventos(
        eventos=store.eventos_desde(agora(settings.tz_padrao) - timedelta(hours=24), limite=200)
    )
