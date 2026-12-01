"""recall@k nas perguntas dev com o provider fake (embedder hash + BM25)."""

import pytest

from app.eval.dataset import carregar_perguntas, filtrar


def _recall(settings, retriever):
    perguntas = [
        q
        for q in filtrar(
            carregar_perguntas(settings.caminho("data/eval/perguntas.jsonl")), "dev", ["oficial"]
        )
        if q.fonte is not None and q.acao_esperada in ("responder", "manter_fontes", "explicar_conflito")
    ]
    acertos = 0
    for q in perguntas:
        ids = [t.trecho_id for t in retriever.recuperar(q.pergunta, q.data_referencia, q.cenario, 6).trechos]
        acertos += q.fonte.trecho_id in ids
    return acertos, len(perguntas)


def test_recall_minimo_com_hash(settings, retriever_sessao):
    acertos, total = _recall(settings, retriever_sessao)
    assert total > 0
    assert acertos / total >= 0.6, f"recall@6 = {acertos}/{total}"


@pytest.mark.xfail(reason="TODO(rag): meta de recall com embeddings reais e calibração", strict=False)
def test_recall_meta_com_embeddings_reais(settings, retriever_sessao):
    acertos, total = _recall(settings, retriever_sessao)
    assert acertos / total >= 0.95, f"recall@6 = {acertos}/{total}"
