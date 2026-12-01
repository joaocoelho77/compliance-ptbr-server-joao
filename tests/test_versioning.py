"""Vigência inclusiva, versão futura e histórica, conflito, prioridade e remoção de fonte."""

from datetime import date

import pytest

from app.kb.versioning import detectar_conflitos, resolver_por_prioridade, visao_na_data
from app.schemas import DocumentoMeta, Trecho

PERGUNTA_RESGATE = "Qual o prazo mínimo para pedir resgate?"
PERGUNTA_TRF = "Em quanto tempo uma transferência direta é aprovada?"


def _versao_reg_citada(retriever, data_ref):
    visao = visao_na_data(retriever.base("oficial").trechos, data_ref)
    return {t.versao for t in visao.vigentes if t.doc_id == "REG"}


@pytest.mark.parametrize(
    ("data_ref", "versao"),
    [
        (date(2026, 9, 30), "1.0"),  # último dia da v1 (inclusivo)
        (date(2026, 10, 1), "2.0"),  # primeiro dia da v2
        (date(2026, 12, 31), "2.0"),  # último dia da v2
        (date(2027, 1, 1), "3.0"),  # primeiro dia da v3
    ],
)
def test_uma_unica_versao_do_regulamento_vigente(retriever_sessao, data_ref, versao):
    assert _versao_reg_citada(retriever_sessao, data_ref) == {versao}


@pytest.mark.parametrize(
    ("data_ref", "trecho_id"),
    [
        (date(2026, 9, 30), "REG@1.0#7.2"),
        (date(2026, 10, 1), "REG@2.0#7.2"),
        (date(2026, 12, 31), "REG@2.0#7.2"),
        (date(2027, 1, 1), "REG@3.0#7.2"),
    ],
)
def test_recuperacao_usa_a_versao_vigente(retriever_sessao, data_ref, trecho_id):
    res = retriever_sessao.recuperar(PERGUNTA_RESGATE, data_ref, "oficial", 6)
    ids = [t.trecho_id for t in res.trechos]
    assert trecho_id in ids
    assert all(t.meta.vigencia_inicio <= data_ref for t in res.trechos)


def test_versao_futura_nunca_responde_mas_aparece_na_visao(retriever_sessao):
    visao = visao_na_data(retriever_sessao.base("oficial").trechos, date(2026, 12, 2))
    assert any(t.trecho_id == "REG@3.0#7.4" for t in visao.futuros)
    assert all(t.versao != "3.0" for t in visao.vigentes if t.doc_id == "REG")


def test_sem_conflito_de_transferencia_antes_do_comunicado(retriever_sessao):
    res = retriever_sessao.recuperar(PERGUNTA_TRF, date(2026, 11, 10), "oficial", 6)
    assert res.conflitos == []


def test_conflito_trf_x_com_depois_do_comunicado(retriever_sessao):
    res = retriever_sessao.recuperar(PERGUNTA_TRF, date(2026, 12, 2), "oficial", 6)
    pares = [{a.trecho_id, b.trecho_id} for a, b in res.conflitos]
    assert {"TRF@1.0#5.5", "COM@2026.01#C.1"} in pares


def _trecho(doc_id, tipo, prioridade, texto, chave="resgate.prazo_minimo_pedido"):
    meta = DocumentoMeta(
        doc_id=doc_id,
        titulo=f"Doc {doc_id}",
        tipo=tipo,
        versao="1.0",
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fim=None,
        substitui=None,
        prioridade=prioridade,
        ficticio=True,
        cenario="oficial",
        regras={"1.1": chave},
    )
    return Trecho(
        trecho_id=f"{doc_id}@1.0#1.1",
        doc_id=doc_id,
        versao="1.0",
        item="1.1",
        titulo_item="x",
        texto=texto,
        chave_regra=chave,
        meta=meta,
    )


def test_faq_nunca_vence_regulamento():
    reg = _trecho("REG", "regulamento", 100, "Pedido a partir de 30 dias.")
    faq = _trecho("FAQ", "faq", 50, "Pedido a partir de 90 dias.")
    assert resolver_por_prioridade([faq, reg]) == [reg]
    assert detectar_conflitos(resolver_por_prioridade([faq, reg])) == []


def test_mesma_prioridade_e_texto_diferente_e_conflito():
    a = _trecho("TRF", "politica", 80, "Até 1 dia útil.", "transferencia.prazo_aprovacao")
    b = _trecho("COM", "comunicado", 80, "Até 3 dias úteis.", "transferencia.prazo_aprovacao")
    assert resolver_por_prioridade([a, b]) == [a, b]
    assert detectar_conflitos([a, b]) == [(a, b)]


def test_cenario_sem_kyc_remove_os_trechos_kyc(retriever_sessao):
    trechos = retriever_sessao.base("sem_kyc").trechos
    assert trechos
    assert all(t.doc_id != "KYC" for t in trechos)
    res = retriever_sessao.recuperar(
        "Quais documentos preciso enviar no cadastro?", date(2026, 12, 2), "sem_kyc", 6
    )
    assert all(t.doc_id != "KYC" for t in res.trechos)
