"""IP real do cliente atrás de proxy confiável, e hash com sal (só o hash é gravado).

Com TRUST_PROXY_HEADERS=true, usa o ÚLTIMO endereço de X-Forwarded-For: é o que o proxy do host
(ex.: Railway) acrescentou ao receber a conexão. Os primeiros valores podem ser forjados pelo cliente.
"""

from __future__ import annotations

import hashlib
import logging

from starlette.requests import Request

from app.config import settings_ativas

log = logging.getLogger(__name__)
_SAL_DEV = "sal-de-desenvolvimento"


def ip_do_cliente(request: Request, confiar_proxy: bool | None = None) -> str:
    if confiar_proxy is None:
        confiar_proxy = settings_ativas().trust_proxy_headers
    if confiar_proxy:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            ultimo = xff.split(",")[-1].strip()
            if ultimo:
                return ultimo
    return request.client.host if request.client else "desconhecido"


def hash_ip(ip: str, sal: str | None = None) -> str:
    """SHA-256 com sal (IP_HASH_SALT), truncado em 6 caracteres."""
    if sal is None:
        sal = settings_ativas().ip_hash_salt
    if not sal:
        sal = _SAL_DEV
    return hashlib.sha256(f"{sal}:{ip}".encode()).hexdigest()[:6]


def ip_hash_da_requisicao(request: Request) -> str:
    return hash_ip(ip_do_cliente(request))
