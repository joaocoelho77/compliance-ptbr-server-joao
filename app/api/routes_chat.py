"""POST /api/v1/chat: pergunta -> resposta com citação, abstenção, conflito, recusa ou bloqueio."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from app.api.deps import get_pipeline
from app.pipeline.orchestrator import ModeloIndisponivel, Pipeline
from app.schemas import Erro, ErroLimite, ErroModelo, PerguntaRequest, RespostaChat
from app.security.client_ip import ip_hash_da_requisicao
from app.security.rate_limit import limite_chat, limiter

router = APIRouter(prefix="/api/v1", tags=["chat"])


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
    request: Request, response: Response, body: PerguntaRequest, pipeline: Pipeline = Depends(get_pipeline)
) -> RespostaChat | JSONResponse:
    try:
        return pipeline.responder(body, ip_hash_da_requisicao(request), "oficial")
    except ModeloIndisponivel:
        return JSONResponse({"detail": "modelo indisponível", "status": "abstencao"}, status_code=503)
