"""POST /api/v1/chat: pergunta -> resposta com citação, abstenção, conflito, recusa ou bloqueio.

Quando a resposta encaminha para um humano, um atendimento é aberto e o id volta em `atendimento_id`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from app.api.deps import get_pipeline, get_settings_app, get_store
from app.config import Settings
from app.observability.redaction import mascarar
from app.observability.store import Store
from app.pipeline.date_resolver import agora
from app.pipeline.orchestrator import ModeloIndisponivel, Pipeline
from app.schemas import Erro, ErroLimite, ErroModelo, PerguntaRequest, RespostaChat
from app.security.client_ip import ip_hash_da_requisicao
from app.security.rate_limit import limite_chat, limiter

router = APIRouter(prefix="/api/v1", tags=["chat"])

MOTIVOS_LEGIVEIS = {
    "sem_evidencia": "os documentos oficiais não trazem essa regra",
    "conflito_sem_prioridade": "duas regras vigentes se contradizem e não há regra de prioridade",
}


def abrir_atendimento(store: Store, settings: Settings, req: PerguntaRequest, r: RespostaChat) -> str:
    motivo = r.motivo_encaminhamento or "encaminhado"
    pergunta = mascarar(req.pergunta, 1000)
    return store.criar_atendimento(
        agora=agora(settings.tz_padrao),
        origem="chat",
        sessao_id=req.sessao_id,
        assunto=pergunta[:120],
        pergunta=pergunta,
        resposta_id=r.id,
        resposta_assistente=r.conclusao,
        motivo=motivo,
        data_referencia=r.data_referencia.isoformat(),
        citacoes=[f"{c.doc_id}@{c.versao}#{c.item}" for c in r.citacoes],
        mensagem_inicial=(
            "sistema",
            f"Encaminhado automaticamente pelo assistente: {MOTIVOS_LEGIVEIS.get(motivo, motivo)}.",
        ),
    )


@router.post(
    "/chat",
    response_model=RespostaChat,
    summary="Perguntar ao assistente",
    responses={
        403: {
            "model": Erro,
            "description": "Endereço bloqueado temporariamente por varredura ou força bruta",
        },
        429: {"model": ErroLimite, "description": "Limite de requisições excedido (10/min e 60/h por IP)"},
        503: {"model": ErroModelo, "description": "Modelo indisponível; o web mostra uma abstenção amigável"},
    },
)
@limiter.limit(limite_chat)
def chat(
    request: Request,
    response: Response,
    body: PerguntaRequest,
    pipeline: Pipeline = Depends(get_pipeline),
    store: Store = Depends(get_store),
    settings: Settings = Depends(get_settings_app),
) -> RespostaChat | JSONResponse:
    try:
        resposta = pipeline.responder(body, ip_hash_da_requisicao(request), "oficial")
    except ModeloIndisponivel:
        return JSONResponse({"detail": "modelo indisponível", "status": "abstencao"}, status_code=503)
    if resposta.encaminhar_humano:
        resposta = resposta.model_copy(
            update={"atendimento_id": abrir_atendimento(store, settings, body, resposta)}
        )
    return resposta
