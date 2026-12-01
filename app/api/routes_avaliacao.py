"""GET /api/v1/avaliacao: último relatório (holdout se existir, senão dev)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_settings_app
from app.config import Settings
from app.schemas import Erro, RelatorioAvaliacao

router = APIRouter(prefix="/api/v1", tags=["avaliacao"])


@router.get(
    "/avaliacao",
    response_model=RelatorioAvaliacao,
    summary="Último relatório de avaliação",
    responses={404: {"model": Erro, "description": "Nenhum relatório disponível"}},
)
def avaliacao(settings: Settings = Depends(get_settings_app)) -> RelatorioAvaliacao:
    pasta = settings.caminho(settings.reports_dir)
    for nome in ("avaliacao_holdout.json", "avaliacao_dev.json"):
        caminho = pasta / nome
        if caminho.exists():
            return RelatorioAvaliacao.model_validate_json(caminho.read_text(encoding="utf-8"))
    raise HTTPException(status_code=404, detail="nenhum relatório de avaliação disponível")
