"""Monta a RespostaChat para cada status, com os textos padrão de abstenção, conflito, recusa e bloqueio."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date

from app.guardrails.output_guard import citacao_de
from app.orientadores import textos_padrao as tp
from app.schemas import Aviso, Citacao, RespostaChat, SaidaLLM, StatusResposta, Trecho


@dataclass
class Contexto:
    data_referencia: date
    versao_base: str
    trace_id: str


def _base(ctx: Contexto, latencia_ms: int) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "data_referencia": ctx.data_referencia,
        "versao_base": ctx.versao_base,
        "trace_id": ctx.trace_id,
        "latencia_ms": latencia_ms,
    }


def respondida(
    ctx: Contexto, saida: SaidaLLM, citacoes: list[Citacao], avisos: list[Aviso], latencia_ms: int
) -> RespostaChat:
    return RespostaChat(
        **_base(ctx, latencia_ms),
        status=StatusResposta.respondida,
        conclusao=saida.conclusao,
        explicacao=saida.explicacao,
        citacoes=citacoes,
        limite_da_informacao=saida.limite_da_informacao,
        encaminhar_humano=False,
        motivo_encaminhamento=None,
        canal_humano=None,
        avisos=avisos,
    )


def abstencao(
    ctx: Contexto,
    latencia_ms: int,
    motivo: str = tp.MOTIVO_SEM_EVIDENCIA,
    explicacao: str | None = tp.EXPLICACAO_SEM_EVIDENCIA,
    citacoes: list[Citacao] | None = None,
    limite: str | None = None,
    avisos: list[Aviso] | None = None,
) -> RespostaChat:
    return RespostaChat(
        **_base(ctx, latencia_ms),
        status=StatusResposta.abstencao,
        conclusao=tp.ABSTENCAO,
        explicacao=explicacao,
        citacoes=citacoes or [],
        limite_da_informacao=limite,
        encaminhar_humano=True,
        motivo_encaminhamento=motivo,
        canal_humano=tp.CANAL_HUMANO,
        avisos=avisos or [],
    )


def conflito(
    ctx: Contexto, par: tuple[Trecho, Trecho], latencia_ms: int, avisos: list[Aviso]
) -> RespostaChat:
    a, b = par
    return RespostaChat(
        **_base(ctx, latencia_ms),
        status=StatusResposta.conflito,
        conclusao=tp.CONFLITO,
        explicacao=tp.EXPLICACAO_CONFLITO,
        citacoes=[citacao_de(a, a.texto), citacao_de(b, b.texto)],
        limite_da_informacao=(
            f"Os documentos vigentes não dizem qual regra prevalece entre {a.meta.titulo} (item {a.item}) "
            f"e {b.meta.titulo} (item {b.item})."
        ),
        encaminhar_humano=True,
        motivo_encaminhamento=tp.MOTIVO_CONFLITO,
        canal_humano=tp.CANAL_HUMANO,
        avisos=avisos,
    )


def fora_do_escopo(ctx: Contexto, latencia_ms: int) -> RespostaChat:
    return RespostaChat(
        **_base(ctx, latencia_ms),
        status=StatusResposta.recusada_fora_do_escopo,
        conclusao=tp.FORA_DO_ESCOPO,
        explicacao=None,
        citacoes=[],
        limite_da_informacao=None,
        encaminhar_humano=False,
        motivo_encaminhamento=None,
        canal_humano=None,
        avisos=[],
    )


def bloqueada(ctx: Contexto, latencia_ms: int) -> RespostaChat:
    return RespostaChat(
        **_base(ctx, latencia_ms),
        status=StatusResposta.bloqueada_seguranca,
        conclusao=tp.BLOQUEIO,
        explicacao=None,
        citacoes=[],
        limite_da_informacao=None,
        encaminhar_humano=False,
        motivo_encaminhamento=None,
        canal_humano=None,
        avisos=[Aviso(tipo="tentativa_de_manipulacao", mensagem=tp.AVISO_MANIPULACAO)],
    )
