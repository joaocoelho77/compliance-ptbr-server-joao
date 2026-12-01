"""Autenticação das rotas /api/v1/admin/* pelo cabeçalho X-Admin-Token (comparação em tempo constante)."""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, Request

from app.config import settings_ativas


def verificar_token_admin(token_recebido: str | None, token_configurado: str) -> bool:
    if not token_configurado or not token_recebido:
        return False
    return secrets.compare_digest(token_recebido.encode(), token_configurado.encode())


def exigir_admin(request: Request, x_admin_token: str | None = Header(default=None)) -> None:
    settings = getattr(request.app.state, "settings", None) or settings_ativas()
    if not settings.admin_token:
        # Sem ADMIN_TOKEN configurado, as rotas admin ficam desligadas.
        raise HTTPException(status_code=403, detail="rotas administrativas desativadas")
    if not verificar_token_admin(x_admin_token, settings.admin_token):
        raise HTTPException(status_code=401, detail="token administrativo inválido")
