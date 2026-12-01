import pytest
from pydantic import ValidationError

from app.eval.judge import VeredictoJuiz
from app.llm.base import resultado_de_texto


def test_veredicto_valido():
    v = VeredictoJuiz(
        sustentada=True,
        compativel=True,
        justificativa="Resposta sustentada."
    )
    assert v.sustentada and v.compativel


def test_veredicto_negativo():
    v = VeredictoJuiz(
        sustentada=False,
        compativel=True,
        justificativa="Evidencia insuficiente."
    )
    assert not (v.sustentada and v.compativel)


def test_veredicto_rejeita_tipo_invalido():
    with pytest.raises(ValidationError):
        VeredictoJuiz(
            sustentada="true",
            compativel=True,
            justificativa="Teste"
        )


def test_veredicto_rejeita_campos_extras():
    with pytest.raises(ValidationError):
        VeredictoJuiz(
            sustentada=True,
            compativel=True,
            justificativa="Teste",
            extra=True
        )


def test_contrato_provider_aceita_veredicto():
    bruto = (
        '{"sustentada": true, "compativel": true, '
        '"justificativa": "Resposta correta."}'
    )
    resultado = resultado_de_texto(
        bruto, VeredictoJuiz, 100, 20, 10
    )
    assert resultado.erro is None
    assert isinstance(resultado.saida, VeredictoJuiz)


def test_serializacao_preserva_veredicto():
    bruto = (
        '{"sustentada": true, "compativel": true, '
        '"justificativa": "Teste"}'
    )
    r = resultado_de_texto(
        bruto, VeredictoJuiz, 100, 20, 10
    )
    assert r.model_dump()["saida"] == {
        "sustentada": True,
        "compativel": True,
        "justificativa": "Teste",
    }
