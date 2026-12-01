"""Cabeçalhos de segurança (biblioteca `secure`) e CORS restrito às origens do web."""

from __future__ import annotations

import secure
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request

from app.config import Settings

# A API só devolve JSON: CSP fechada. As páginas /docs e /redoc (só em desenvolvimento) carregam
# scripts de CDN, então recebem uma CSP mais aberta.
CSP_API = secure.ContentSecurityPolicy().default_src("'none'").frame_ancestors("'none'")
CSP_DOCS = (
    secure.ContentSecurityPolicy()
    .default_src("'self'")
    .script_src("'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net")
    .style_src("'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net")
    .img_src("'self'", "data:", "https://fastapi.tiangolo.com")
    .frame_ancestors("'none'")
)
ROTAS_DOCS = ("/docs", "/redoc", "/openapi.json")


def _secure(csp: secure.ContentSecurityPolicy, producao: bool) -> secure.Secure:
    return secure.Secure(
        csp=csp,
        hsts=secure.StrictTransportSecurity().max_age(31536000).include_subdomains() if producao else None,
        xcto=secure.XContentTypeOptions(),
        xfo=secure.XFrameOptions().deny(),
        referrer=secure.ReferrerPolicy().no_referrer(),
        corp=secure.CrossOriginResourcePolicy().cross_origin(),
        server=secure.Server().set(""),
    )


def configurar_seguranca_http(app: FastAPI, settings: Settings) -> None:
    producao = settings.app_env == "production"
    sec_api = _secure(CSP_API, producao)
    sec_docs = _secure(CSP_DOCS, producao)

    @app.middleware("http")
    async def cabecalhos_seguranca(request: Request, call_next):
        resposta = await call_next(request)
        alvo = sec_docs if request.url.path.startswith(ROTAS_DOCS) else sec_api
        await alvo.set_headers_async(resposta)
        return resposta

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.lista_cors,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Atendente-Token"],
        allow_credentials=False,
        max_age=600,
    )
