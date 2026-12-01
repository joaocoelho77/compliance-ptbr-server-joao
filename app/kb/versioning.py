"""Vigência por data, prioridade entre documentos e detecção de conflito (arquivo 04, seção 2.2).

Regras:
1. Vigente na data: vigencia_inicio <= data e (vigencia_fim nulo ou data <= vigencia_fim). Limites inclusivos.
2. Futuro (vigencia_inicio > data) e histórico (vigencia_fim < data) nunca respondem; só geram avisos.
3. Mesma chave_regra em documentos vigentes diferentes: vence a maior prioridade; prioridade igual = conflito.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from app.rag.tokenizacao import normalizar
from app.schemas import Aviso, DocumentoMeta, SituacaoVigencia, Trecho


def situacao(meta: DocumentoMeta, data_ref: date) -> SituacaoVigencia:
    if meta.vigencia_inicio > data_ref:
        return "futuro"
    if meta.vigencia_fim is not None and meta.vigencia_fim < data_ref:
        return "historico"
    return "vigente"


@dataclass
class VisaoTemporal:
    vigentes: list[Trecho]
    futuros: list[Trecho]
    historicos: list[Trecho]

    @property
    def ids_vigentes(self) -> set[str]:
        return {t.trecho_id for t in self.vigentes}


def visao_na_data(trechos: list[Trecho], data_ref: date) -> VisaoTemporal:
    visao = VisaoTemporal([], [], [])
    for t in trechos:
        {"vigente": visao.vigentes, "futuro": visao.futuros, "historico": visao.historicos}[
            situacao(t.meta, data_ref)
        ].append(t)
    return visao


def _mesmo_texto(a: Trecho, b: Trecho) -> bool:
    return normalizar(a.texto) == normalizar(b.texto)


def detectar_conflitos(recuperados: list[Trecho]) -> list[tuple[Trecho, Trecho]]:
    """Mesma chave_regra, docs vigentes diferentes, textos diferentes e prioridade igual."""
    pares = []
    for i, a in enumerate(recuperados):
        for b in recuperados[i + 1 :]:
            if (
                a.chave_regra
                and a.chave_regra == b.chave_regra
                and a.doc_id != b.doc_id
                and a.meta.prioridade == b.meta.prioridade
                and not _mesmo_texto(a, b)
            ):
                pares.append((a, b))
    return pares


def resolver_por_prioridade(recuperados: list[Trecho]) -> list[Trecho]:
    """Remove o trecho de menor prioridade quando a chave_regra coincide e a prioridade difere."""
    removidos: set[str] = set()
    for a in recuperados:
        for b in recuperados:
            if (
                a is not b
                and a.chave_regra
                and a.chave_regra == b.chave_regra
                and a.doc_id != b.doc_id
                and a.meta.prioridade > b.meta.prioridade
            ):
                removidos.add(b.trecho_id)
    return [t for t in recuperados if t.trecho_id not in removidos]


def _fmt(d: date) -> str:
    return d.strftime("%d/%m/%Y")


_RE_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def avisos_de_versao(recuperados: list[Trecho], visao: VisaoTemporal, pergunta: str = "") -> list[Aviso]:
    """Avisos para os trechos usados na resposta.

    - versao_futura: a próxima versão futura do mesmo documento muda o mesmo item.
    - versao_anterior: uma versão histórica tinha texto diferente e a pergunta menciona um número
      que só aparece na versão antiga (ex.: "recebi um documento dizendo 60 dias").
    """
    avisos: list[Aviso] = []
    numeros_pergunta = set(_RE_NUM.findall(pergunta))
    for t in recuperados:
        futuros = sorted(
            (
                f
                for f in visao.futuros
                if f.doc_id == t.doc_id and f.item == t.item and not _mesmo_texto(f, t)
            ),
            key=lambda f: f.meta.vigencia_inicio,
        )
        if futuros:
            f = futuros[0]
            avisos.append(
                Aviso(
                    tipo="versao_futura",
                    mensagem=(
                        f'A versão {f.versao} do documento "{f.meta.titulo}", vigente a partir de '
                        f"{_fmt(f.meta.vigencia_inicio)}, muda o item {f.item}. "
                        "Ela ainda não vale para a data consultada."
                    ),
                    referencia=f.trecho_id,
                )
            )
        numeros_atuais = set(_RE_NUM.findall(t.texto))
        for h in sorted(visao.historicos, key=lambda h: h.meta.vigencia_inicio, reverse=True):
            if h.doc_id != t.doc_id or h.item != t.item or _mesmo_texto(h, t):
                continue
            so_no_antigo = (set(_RE_NUM.findall(h.texto)) - numeros_atuais) & numeros_pergunta
            if so_no_antigo:
                fim = _fmt(h.meta.vigencia_fim) if h.meta.vigencia_fim else "?"
                avisos.append(
                    Aviso(
                        tipo="versao_anterior",
                        mensagem=(
                            f"A versão {h.versao}, vigente até {fim}, dizia outra coisa no item {h.item}. "
                            "Ela não vale mais para a data consultada."
                        ),
                        referencia=h.trecho_id,
                    )
                )
                break
    return avisos
