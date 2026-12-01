"""O runner roda 5 perguntas e grava um relatório com numerador/denominador em todas as métricas."""

import json

from app.eval import runner


def _todas_as_metricas(relatorio: dict):
    yield from relatorio["recuperacao"].values()
    yield from relatorio["resposta"].values()
    for metricas in relatorio["por_categoria"].values():
        yield from metricas.values()


def test_runner_grava_relatorio_com_fracoes(tmp_path, monkeypatch):
    saida = tmp_path / "avaliacao.json"
    assert (
        runner.main(["--split", "dev", "--cenarios", "oficial", "--limite", "5", "--saida", str(saida)]) == 0
    )
    relatorio = json.loads(saida.read_text(encoding="utf-8"))
    assert relatorio["config_modelo"]["provider"] == "fake"
    assert relatorio["versao_base"].startswith("base-")
    assert len(relatorio["itens"]) == 5
    metricas = list(_todas_as_metricas(relatorio))
    assert metricas
    for m in metricas:
        assert set(m) >= {"numerador", "denominador", "taxa"}
        assert m["denominador"] >= 0


def test_recuperacao_e_resposta_ficam_separadas(settings):
    rel = runner.avaliar(settings, "dev", ["oficial", "sem_kyc", "adversarial"], limite=None)
    assert {"recall_at_k", "mrr"} <= set(rel.recuperacao)
    assert {"acerto_respondiveis", "abstencao_correta", "conflito_explicado"} <= set(rel.resposta)
    assert {i["cenario"] for i in rel.itens} == {"oficial", "sem_kyc", "adversarial"}
