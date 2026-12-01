"""Rate limit por IP (slowapi). Limites lidos das Settings: padrão 120/min; /chat 10/min e 60/h;
simulação 2/min; admin 5/min. Resposta 429 com Retry-After e corpo {"detail", "retry_after_s"}."""

from __future__ import annotations

import math
import time

from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings_ativas
from app.security.client_ip import ip_do_cliente


def chave_limite(request: Request) -> str:
    return ip_do_cliente(request)


limiter = Limiter(
    key_func=chave_limite,
    default_limits=[lambda: settings_ativas().rate_limit_default],
    headers_enabled=False,
)


def limite_chat() -> str:
    return settings_ativas().rate_limit_chat


def limite_simulacao() -> str:
    return settings_ativas().rate_limit_simulacao


def limite_atendimento() -> str:
    return settings_ativas().rate_limit_atendimento


def limite_admin() -> str:
    return settings_ativas().rate_limit_admin


def retry_after_s(request: Request, exc: RateLimitExceeded) -> int:
    try:
        janela = request.app.state.limiter.limiter.get_window_stats(
            request.state.view_rate_limit[0], *request.state.view_rate_limit[1]
        )
        return max(1, math.ceil(janela.reset_time - time.time()))
    except Exception:  # noqa: BLE001 - qualquer falha aqui não pode impedir o 429
        return 60


def tratar_limite_excedido(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    segundos = retry_after_s(request, exc)
    return JSONResponse(
        {"detail": "limite de requisições excedido", "retry_after_s": segundos},
        status_code=429,
        headers={"Retry-After": str(segundos)},
    )
