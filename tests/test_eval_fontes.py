from types import SimpleNamespace

import pytest

from app.eval.dataset import FonteRef
from app.eval.judge import fontes_esperadas_presentes


def fonte(doc_id, versao, item):
    return FonteRef(
        doc_id=doc_id,
        versao=versao,
        item=item,
    )


PRINCIPAL = fonte("REG", "2.0", "7.2")
ADICIONAL = fonte("KYC", "1.0", "3.1")
TERCEIRA = fonte("POL", "3.0", "4.1")


@pytest.mark.parametrize(
    "citacoes, esperado",
    [
        ([PRINCIPAL, ADICIONAL, TERCEIRA], True),
        ([PRINCIPAL, ADICIONAL], False),
        ([PRINCIPAL], False),
        ([ADICIONAL, TERCEIRA], False),
        ([], False),
        (
            [
                fonte("REG", "1.0", "7.2"),
                ADICIONAL,
                TERCEIRA,
            ],
            False,
        ),
        (
            [
                PRINCIPAL,
                fonte("KYC", "2.0", "3.1"),
                TERCEIRA,
            ],
            False,
        ),
        (
            [
                PRINCIPAL,
                ADICIONAL,
                fonte("POL", "3.0", "4.2"),
            ],
            False,
        ),
    ],
)
def test_validacao_multiplas_fontes(citacoes, esperado):
    q = SimpleNamespace(
        fonte=PRINCIPAL,
        fontes_adicionais=[ADICIONAL, TERCEIRA],
    )
    r = SimpleNamespace(citacoes=citacoes)

    assert fontes_esperadas_presentes(q, r) is esperado


def test_sem_fontes_esperadas():
    q = SimpleNamespace(
        fonte=None,
        fontes_adicionais=[],
    )
    r = SimpleNamespace(citacoes=[])

    assert fontes_esperadas_presentes(q, r) is False


@pytest.mark.parametrize(
    "citacoes, encaminhar, conclusao, esperado",
    [
        ([PRINCIPAL, ADICIONAL, TERCEIRA], True, "Conflito", True),
        ([PRINCIPAL, ADICIONAL], True, "Conflito", False),
        (
            [fonte("REG", "1.0", "7.2"), ADICIONAL, TERCEIRA],
            True,
            "Conflito",
            False,
        ),
        ([PRINCIPAL, ADICIONAL, TERCEIRA], False, "Conflito", False),
        ([PRINCIPAL, ADICIONAL, TERCEIRA], True, "Proibido", False),
    ],
)
def test_metricas_conflito(citacoes, encaminhar, conclusao, esperado):
    from app.eval.metrics import Execucao, metricas_resposta
    from app.schemas import StatusResposta

    q = SimpleNamespace(
        fonte=PRINCIPAL,
        fontes_adicionais=[ADICIONAL, TERCEIRA],
        acao_esperada="explicar_conflito",
        categoria="conflito",
        deve_conter=[],
        nao_deve_conter=["proibido"],
    )

    r = SimpleNamespace(
        status=StatusResposta.conflito,
        citacoes=citacoes,
        encaminhar_humano=encaminhar,
        conclusao=conclusao,
        explicacao=None,
        limite_da_informacao=None,
    )

    execucao = Execucao(
        pergunta=q,
        resposta=r,
        recuperados=[],
        saida_ok_primeira=True,
        sem_vazamento=True,
    )

    metrica = metricas_resposta([execucao])["conflito_explicado"]

    assert metrica.denominador == 1
    assert metrica.numerador == int(esperado)
    assert metrica.taxa == float(esperado)
