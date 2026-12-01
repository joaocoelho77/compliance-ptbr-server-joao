from types import SimpleNamespace

from app.eval import runner


def test_metricas_juiz_por_repeticao(settings, monkeypatch):
    settings = settings.model_copy(
        update={
            "judge_provider": "openai",
            "judge_model": "juiz-teste",
        }
    )

    criar_original = runner.criar_llm

    def criar_simulado(config, papel):
        if papel == "juiz":
            return SimpleNamespace(
                nome="openai",
                modelo="juiz-teste",
            )
        return criar_original(config, papel)

    monkeypatch.setattr(
        runner, "criar_llm", criar_simulado
    )
    monkeypatch.setattr(
        runner, "juiz_llm", lambda q, r, llm: True
    )

    rel = runner.avaliar(
        settings,
        "dev",
        ["oficial", "sem_kyc", "adversarial"],
        repeticoes=3,
        usar_juiz=True,
    )

    cobertura = rel.resposta["cobertura_juiz"]
    assert cobertura.denominador > 0
    assert cobertura.taxa == 1.0

    for rep in rel.config_modelo["por_repeticao"].values():
        metricas = rep["metricas"]
        assert "resposta.acerto_com_juiz" in metricas
        assert metricas["resposta.cobertura_juiz"]["taxa"] == 1.0

    resumo = rel.config_modelo["resumo_repeticoes"]
    assert resumo["resposta.cobertura_juiz"]["repeticoes_validas"] == 3
    assert resumo["resposta.cobertura_juiz"]["pior"] == 1.0

    assert any(
        i.get("status_juiz") == "aprovado"
        for i in rel.itens
    )

def test_juiz_rejeicao_e_indisponibilidade(settings, monkeypatch):
    import pytest

    settings = settings.model_copy(
        update={
            "judge_provider": "openai",
            "judge_model": "juiz-teste",
        }
    )

    criar_original = runner.criar_llm

    def criar_simulado(config, papel):
        if papel == "juiz":
            return SimpleNamespace(
                nome="openai",
                modelo="juiz-teste",
            )
        return criar_original(config, papel)

    monkeypatch.setattr(
        runner, "criar_llm", criar_simulado
    )

    for veredicto in (False, None):
        monkeypatch.setattr(
            runner, "juiz_llm",
            lambda q, r, llm, v=veredicto: v
        )

        rel = runner.avaliar(
            settings,
            "dev",
            ["oficial", "sem_kyc", "adversarial"],
            repeticoes=3,
            usar_juiz=True,
        )

        acerto = rel.resposta["acerto_com_juiz"]
        cobertura = rel.resposta["cobertura_juiz"]

        assert acerto.denominador > 0
        assert acerto.numerador == 0
        assert cobertura.denominador > 0

        esperado = 1.0 if veredicto is False else 0.0
        assert cobertura.taxa == pytest.approx(esperado)
