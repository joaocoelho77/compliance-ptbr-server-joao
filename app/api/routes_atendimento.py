"""Atendimento humano: fila do atendente, conversa com o cliente, chamado de suporte, feedback e registro de respostas.

Acesso:
- com X-Atendente-Token válido: escopo "todos" (atendente de verdade);
- sem token e com ATENDIMENTO_ABERTO=true (modo demonstração): escopo "sessao", ou seja, cada visitante vê e
  responde só os atendimentos da própria sessão (sessao_id gerado pelo navegador). Ninguém vê dados de outra pessoa;
- sem token e com ATENDIMENTO_ABERTO=false: 401.

Atendimento de outra sessão responde 404 (não revela que existe). Todo texto é mascarado antes de gravar.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Request, Response

from app.api.deps import get_settings_app, get_store
from app.config import Settings
from app.observability.redaction import mascarar
from app.observability.store import Store
from app.pipeline.date_resolver import agora
from app.schemas import (
    Atendimento,
    AtualizarStatusAtendimento,
    Erro,
    ErroLimite,
    FeedbackRegistrado,
    FeedbackRequest,
    ListaAtendimentos,
    ListaRegistros,
    NovaMensagemAtendimento,
    NovoChamadoSuporte,
    StatusAtendimento,
)
from app.security.admin_auth import verificar_token_admin
from app.security.rate_limit import limite_atendimento, limiter

router = APIRouter(
    prefix="/api/v1",
    tags=["atendimento"],
    responses={
        401: {
            "model": Erro,
            "description": "Token de atendente ausente ou inválido (fora do modo demonstração)",
        },
        429: {"model": ErroLimite, "description": "Limite de requisições excedido"},
    },
)

AtendimentoId = Annotated[str, Path(pattern=r"^at-[0-9a-f]{10}$", examples=["at-3f9a1c2b4d"])]
SessaoQuery = Annotated[str | None, Query(pattern=r"^[A-Za-z0-9_-]{8,64}$")]
TokenHeader = Annotated[str | None, Header(alias="X-Atendente-Token")]

Escopo = tuple[Literal["sessao", "todos"], str | None]


def resolver_escopo(settings: Settings, token: str | None, sessao_id: str | None) -> Escopo:
    if token is not None:
        if verificar_token_admin(token, settings.atendente_token):
            return ("todos", None)
        raise HTTPException(status_code=401, detail="token de atendente inválido")
    if settings.atendimento_aberto and sessao_id:
        return ("sessao", sessao_id)
    if settings.atendimento_aberto:
        raise HTTPException(status_code=422, detail="informe sessao_id (modo demonstração)")
    raise HTTPException(status_code=401, detail="área do atendente exige X-Atendente-Token")


def _carregar(store: Store, at_id: str, escopo: Escopo) -> Atendimento:
    existe, sessao = store.sessao_do_atendimento(at_id)
    if not existe or (escopo[0] == "sessao" and sessao != escopo[1]):
        raise HTTPException(status_code=404, detail="atendimento não encontrado")
    at = store.obter_atendimento(at_id)
    assert at is not None
    return at


@router.get("/atendimentos", response_model=ListaAtendimentos, summary="Fila de atendimentos")
def listar(
    sessao_id: SessaoQuery = None,
    status: Annotated[StatusAtendimento | None, Query()] = None,
    x_atendente_token: TokenHeader = None,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> ListaAtendimentos:
    escopo = resolver_escopo(settings, x_atendente_token, sessao_id)
    return ListaAtendimentos(
        atendimentos=store.listar_atendimentos(escopo[1], status),
        contagem=store.contagem_atendimentos(escopo[1]),
        escopo=escopo[0],
    )


@router.get(
    "/atendimentos/{atendimento_id}",
    response_model=Atendimento,
    summary="Atendimento com a conversa",
    responses={404: {"model": Erro, "description": "Atendimento inexistente ou de outra sessão"}},
)
def obter(
    atendimento_id: AtendimentoId,
    sessao_id: SessaoQuery = None,
    x_atendente_token: TokenHeader = None,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> Atendimento:
    return _carregar(store, atendimento_id, resolver_escopo(settings, x_atendente_token, sessao_id))


@router.post(
    "/atendimentos/{atendimento_id}/mensagens",
    response_model=Atendimento,
    summary="Enviar mensagem no atendimento (cliente ou atendente)",
    responses={404: {"model": Erro, "description": "Atendimento inexistente ou de outra sessão"}},
)
@limiter.limit(limite_atendimento)
def enviar_mensagem(
    request: Request,
    response: Response,
    atendimento_id: AtendimentoId,
    body: NovaMensagemAtendimento,
    x_atendente_token: TokenHeader = None,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> Atendimento:
    if body.autor == "cliente":
        # O cliente fala só pela própria sessão, nunca com token.
        if not body.sessao_id:
            raise HTTPException(status_code=422, detail="informe sessao_id")
        escopo: Escopo = ("sessao", body.sessao_id)
    else:
        escopo = resolver_escopo(settings, x_atendente_token, body.sessao_id)
    at = _carregar(store, atendimento_id, escopo)
    if at.status == "resolvido" and body.autor == "cliente":
        store.atualizar_status(atendimento_id, "aberto", agora(settings.tz_padrao))  # cliente reabre
    store.adicionar_mensagem(
        atendimento_id, body.autor, mascarar(body.texto, 1000), agora(settings.tz_padrao)
    )
    return _carregar(store, atendimento_id, escopo)


@router.post(
    "/atendimentos/{atendimento_id}/status",
    response_model=Atendimento,
    summary="Mudar o status do atendimento (atendente)",
    responses={404: {"model": Erro, "description": "Atendimento inexistente ou de outra sessão"}},
)
@limiter.limit(limite_atendimento)
def mudar_status(
    request: Request,
    response: Response,
    atendimento_id: AtendimentoId,
    body: AtualizarStatusAtendimento,
    x_atendente_token: TokenHeader = None,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> Atendimento:
    escopo = resolver_escopo(settings, x_atendente_token, body.sessao_id)
    _carregar(store, atendimento_id, escopo)
    momento = agora(settings.tz_padrao)
    store.atualizar_status(atendimento_id, body.status, momento)
    rotulo = {"aberto": "reaberto", "em_atendimento": "em atendimento", "resolvido": "resolvido"}[body.status]
    store.adicionar_mensagem(atendimento_id, "sistema", f"Atendimento marcado como {rotulo}.", momento)
    return _carregar(store, atendimento_id, escopo)


@router.post("/suporte", response_model=Atendimento, status_code=201, summary="Abrir um chamado de suporte")
@limiter.limit(limite_atendimento)
def abrir_chamado(
    request: Request,
    response: Response,
    body: NovoChamadoSuporte,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> Atendimento:
    mensagem = mascarar(body.mensagem, 1000)
    at_id = store.criar_atendimento(
        agora=agora(settings.tz_padrao),
        origem="suporte",
        sessao_id=body.sessao_id,
        assunto=mascarar(body.assunto, 120),
        pergunta=mensagem,
        mensagem_inicial=("cliente", mensagem),
    )
    return _carregar(store, at_id, ("sessao", body.sessao_id))


@router.post(
    "/feedback",
    response_model=FeedbackRegistrado,
    summary="Avaliar uma resposta (útil / não útil)",
    responses={404: {"model": Erro, "description": "Resposta inexistente"}},
)
@limiter.limit(limite_atendimento)
def feedback(
    request: Request,
    response: Response,
    body: FeedbackRequest,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> FeedbackRegistrado:
    if not store.resposta_existe(body.resposta_id):
        raise HTTPException(status_code=404, detail="resposta não encontrada")
    comentario = mascarar(body.comentario, 500) if body.comentario else None
    store.registrar_feedback(
        body.resposta_id, body.util, comentario, body.sessao_id, agora(settings.tz_padrao)
    )
    return FeedbackRegistrado(ok=True)


@router.get(
    "/registro", response_model=ListaRegistros, summary="Registro das últimas respostas (log, mascarado)"
)
def registro(
    sessao_id: SessaoQuery = None,
    limite: Annotated[int, Query(ge=1, le=200)] = 50,
    x_atendente_token: TokenHeader = None,
    settings: Settings = Depends(get_settings_app),
    store: Store = Depends(get_store),
) -> ListaRegistros:
    escopo = resolver_escopo(settings, x_atendente_token, sessao_id)
    return ListaRegistros(registros=store.ultimas_respostas(limite, escopo[1]), escopo=escopo[0])
