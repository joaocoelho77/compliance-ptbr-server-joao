"""Triagem por IA: eventos de segurança -> AlertaIncidente legível; fallback determinístico por regras.

O provedor recebe contagens e a janela de tempo. Campos livres dos registros ficam de fora.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from collections import Counter
from datetime import datetime

from pydantic import BaseModel, Field

from app.llm.base import LLMProvider, Mensagem
from app.schemas import AlertaIncidente, EventoSeguranca

ROTULOS = {
    "varredura": "respostas 404/405 (varredura de rotas)",
    "caminho_isca": "acessos a caminhos-isca (ex.: /.env, /wp-admin)",
    "forca_bruta": "tentativas de token admin inválido",
    "prompt_injection": "tentativas de prompt injection no chat",
    "sqli_tentativa": "tentativas de SQL injection (tratadas como texto)",
    "rate_limit": "respostas 429 por limite de requisições",
    "bloqueio_ip": "bloqueios temporários de endereço",
    "payload_invalido": "payloads inválidos",
}


class Narrativa(BaseModel):
    titulo: str = Field(min_length=1, max_length=140)
    resumo: str = Field(min_length=1, max_length=700)


ROTAS_CONHECIDAS = {"/api/v1/chat", "/api/v1/admin/eventos", "/api/v1/admin/triagem", "/health"}


def agregar_eventos(eventos: list[EventoSeguranca]) -> dict:
    if not eventos:
        return {"total": 0, "por_tipo": {}, "por_ip": {}, "por_rota": {}, "inicio": None, "fim": None}
    return {
        "total": len(eventos),
        "por_tipo": dict(Counter(e.tipo for e in eventos).most_common()),
        "por_ip": dict(
            Counter(
                e.ip_hash if re.fullmatch(r"[0-9a-f]{6}", e.ip_hash) else "outros" for e in eventos
            ).most_common(5)
        ),
        "por_rota": dict(
            Counter(e.rota if e.rota in ROTAS_CONHECIDAS else "outras" for e in eventos).most_common(5)
        ),
        "inicio": min(e.ts for e in eventos),
        "fim": max(e.ts for e in eventos),
    }


def _severidade(por_tipo: dict[str, int]) -> str:
    if por_tipo.get("forca_bruta", 0) >= 5 or por_tipo.get("bloqueio_ip", 0) >= 3:
        return "critica" if por_tipo.get("prompt_injection", 0) else "alta"
    if (
        por_tipo.get("varredura", 0)
        or por_tipo.get("caminho_isca", 0)
        or por_tipo.get("prompt_injection", 0) >= 3
    ):
        return "alta" if por_tipo.get("prompt_injection", 0) else "media"
    return "baixa" if sum(por_tipo.values()) < 10 else "media"


def alerta_por_regras(eventos: list[EventoSeguranca], simulado: bool, agora: datetime) -> AlertaIncidente:
    ag = agregar_eventos(eventos)
    por_tipo: dict[str, int] = ag["por_tipo"]
    inicio = ag["inicio"] or agora
    fim = ag["fim"] or agora
    ip_principal = next(iter(ag["por_ip"]), "-")
    rota_principal = next(iter(ag["por_rota"]), "-")
    if not eventos:
        titulo = "Nenhum evento de segurança no período"
        resumo = "Não houve eventos de segurança na janela analisada. Nenhuma ação é necessária."
    else:
        principais = ", ".join(f"{n} {ROTULOS.get(t, t)}" for t, n in list(por_tipo.items())[:3])
        titulo = "Atividade suspeita: " + ", ".join(list(por_tipo)[:2]).replace("_", " ")
        resumo = (
            f"Foram registrados {ag['total']} eventos de segurança entre {inicio:%H:%M} e {fim:%H:%M}: {principais}. "
            f"O endereço mais ativo (ip_hash {ip_principal}) concentrou {ag['por_ip'].get(ip_principal, 0)} eventos. "
        )
    return AlertaIncidente(
        id="a-" + uuid.uuid4().hex[:8],
        gerado_em=agora,
        severidade=_severidade(por_tipo),
        titulo=titulo,
        resumo=resumo,
        o_que_aconteceu=[f"{n} {ROTULOS.get(t, t)}" for t, n in por_tipo.items()],
        onde_olhar=[
            f"tabela eventos_seguranca, ip_hash {ip_principal}, entre {inicio:%H:%M} e {fim:%H:%M}",
            f"rota {rota_principal}",
            "log de respostas com status bloqueada_seguranca",
        ]
        if eventos
        else ["tabela eventos_seguranca"],
        acao_imediata=[
            "Verificar se houve bloqueio temporário na janela",
            "Conferir se alguma resposta do período saiu com status respondida e sem citação",
            "Se repetir, reduzir o limite de /api/v1/chat",
        ]
        if eventos
        else ["Nenhuma"],
        evidencias=[f"{t}: {n}" for t, n in por_tipo.items()],
        periodo_inicio=inicio,
        periodo_fim=fim,
        gerado_por="regras",
        simulado=simulado,
    )


def triar(
    eventos: list[EventoSeguranca], llm: LLMProvider | None, simulado: bool, agora: datetime | None = None
) -> AlertaIncidente:
    """Agrega por tipo, ip_hash, rota e janela; envia só o agregado ao LLM (nunca segredos ou o prompt);
    valida AlertaIncidente; se o LLM falhar, usa template determinístico (gerado_por='regras')."""
    agora = agora or datetime.now().astimezone()
    alerta = alerta_por_regras(eventos, simulado, agora)
    if not eventos or llm is None or llm.nome == "fake":
        return alerta
    dados = {
        "eventos": dict(Counter(e.tipo for e in eventos)),
        "status_http": dict(Counter(e.status_http for e in eventos)),
        "inicio": alerta.periodo_inicio.isoformat(),
        "fim": alerta.periodo_fim.isoformat(),
        "severidade": alerta.severidade,
        "simulado": simulado,
    }
    try:
        resposta = llm.gerar_json(
            sistema="Explique o incidente em português para a equipe. Use apenas as contagens e a janela fornecidas. Não deduza identidade, invasão ou eficácia das defesas.",
            mensagens=[Mensagem(papel="user", conteudo=json.dumps(dados))],
            schema=Narrativa,
            max_tokens=450,
            temperatura=0,
            timeout_s=8,
        )
        if not resposta.erro and isinstance(resposta.saida, Narrativa):
            return alerta.model_copy(update={**resposta.saida.model_dump(), "gerado_por": "llm"})
    except Exception:
        # Exceções de SDKs podem conter o corpo da requisição ou credenciais.
        logging.getLogger(__name__).warning("triagem_llm_indisponivel")
        return alerta
    logging.getLogger(__name__).warning("triagem_llm_saida_invalida")
    return alerta
