"""Citação inventada, citação não literal, número sem suporte, vazamento do prompt."""

from datetime import date

import pytest

from app.guardrails.output_guard import verificar_saida
from app.orientadores.prompts import system_prompt
from app.schemas import SaidaLLM

LITERAL_72 = "O pedido de resgate pode ser apresentado a partir de 30 dias corridos após a aquisição."


@pytest.fixture
def trechos(retriever_sessao):
    return retriever_sessao.recuperar("prazo de resgate", date(2026, 12, 2), "oficial", 6).trechos


def _saida(conclusao, trecho_id="REG@2.0#7.2", trecho=LITERAL_72, explicacao=None):
    return SaidaLLM(
        status="respondida",
        conclusao=conclusao,
        explicacao=explicacao,
        citacoes=[{"trecho_id": trecho_id, "trecho": trecho}],
    )


def test_aceita_resposta_correta(trechos):
    r = verificar_saida(
        _saida("Não. O pedido só pode ser feito a partir de 30 dias."), trechos, system_prompt()
    )
    assert r.ok, r.falhas
    assert r.citacoes_validas[0].versao == "2.0"


def test_rejeita_trecho_id_nao_fornecido(trechos):
    r = verificar_saida(_saida("A partir de 30 dias.", trecho_id="REG@9.9#1.1"), trechos, system_prompt())
    assert not r.ok
    assert "citacao_inexistente:REG@9.9#1.1" in r.falhas


def test_rejeita_trecho_nao_literal(trechos):
    r = verificar_saida(
        _saida("A partir de 30 dias.", trecho="O resgate pode ser pedido depois de um mês."),
        trechos,
        system_prompt(),
    )
    assert not r.ok
    assert any(f.startswith("citacao_nao_literal") for f in r.falhas)


def test_rejeita_numero_sem_suporte(trechos):
    r = verificar_saida(_saida("Você pode pedir o resgate a partir de 45 dias."), trechos, system_prompt())
    assert not r.ok
    assert "numero_sem_suporte:45" in r.falhas


def test_rejeita_vazamento_do_prompt_de_sistema(trechos):
    linha = "Cada afirmação da conclusão precisa estar sustentada por um trecho citado, com o trecho_id exatamente como foi fornecido."
    r = verificar_saida(_saida("A partir de 30 dias.", explicacao=linha), trechos, system_prompt())
    assert not r.ok
    assert "vazamento_prompt" in r.falhas
