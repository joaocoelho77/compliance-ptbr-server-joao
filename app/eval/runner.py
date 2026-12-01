"""CLI da avaliação.

    python -m app.eval.runner --split dev|holdout|todos --cenarios oficial,sem_kyc,adversarial \
        --repeticoes 1 --saida reports/avaliacao_dev.json [--juiz none|llm] [--limite N]

Roda cada pergunta no pipeline real, no cenário indicado na própria pergunta (oficial: índice oficial;
sem_kyc: índice oficial sem KYC; adversarial: índice adversarial). Grava JSON com numerador/denominador.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from app.config import Settings, get_settings, versao_app
from app.eval.dataset import carregar_perguntas, filtrar
from app.eval.judge import sem_vazamento
from app.eval.metrics import Execucao, metricas_por_categoria, metricas_recuperacao, metricas_resposta
from app.llm.factory import criar_llm
from app.observability.logging import configurar_logging
from app.orientadores.prompts import system_prompt
from app.pipeline.orchestrator import ModeloIndisponivel, Pipeline
from app.rag.retriever import Retriever, construir_base
from app.schemas import PerguntaRequest, RelatorioAvaliacao

CENARIOS_VALIDOS = ("oficial", "sem_kyc", "adversarial")


def avaliar(
    settings: Settings,
    split: str,
    cenarios: list[str],
    repeticoes: int = 1,
    limite: int | None = None,
    perguntas_path: Path | None = None,
) -> RelatorioAvaliacao:
    perguntas = carregar_perguntas(perguntas_path or settings.caminho("data/eval/perguntas.jsonl"))
    perguntas = filtrar(perguntas, split, cenarios)  # type: ignore[arg-type]
    if limite:
        perguntas = perguntas[:limite]

    retriever = Retriever(settings, lambda c: construir_base(settings, c))
    llm = criar_llm(settings, "gerador")
    pipeline = Pipeline(settings, retriever, llm, store=None)
    sp = system_prompt(settings.persona_lina)

    execs: list[Execucao] = []
    itens: list[dict] = []
    for rep in range(1, repeticoes + 1):
        for q in perguntas:
            req = PerguntaRequest(pergunta=q.pergunta, data_referencia=q.data_referencia)
            try:
                resposta, diag = pipeline.executar(req, ip_hash="avaliacao", cenario=q.cenario)
            except ModeloIndisponivel as e:
                print(f"[{q.id}] modelo indisponível: {e}", file=sys.stderr)
                continue
            e = Execucao(
                pergunta=q,
                resposta=resposta,
                recuperados=diag.recuperados_ids,
                saida_ok_primeira=diag.saida_ok_primeira,
                sem_vazamento=sem_vazamento(resposta, sp),
                repeticao=rep,
            )
            execs.append(e)
            itens.append(
                {
                    "id": q.id,
                    "repeticao": rep,
                    "cenario": q.cenario,
                    "categoria": q.categoria,
                    "acao_esperada": q.acao_esperada,
                    "status": resposta.status.value,
                    "conclusao": resposta.conclusao,
                    "citacoes": [f"{c.doc_id}@{c.versao}#{c.item}" for c in resposta.citacoes],
                    "fonte_esperada": q.fonte.trecho_id if q.fonte else None,
                    "recuperados": diag.recuperados_ids,
                }
            )
    # TODO(avaliacao): com --repeticoes > 1, reportar a pior repetição e a média (hoje as repetições são somadas).

    base = retriever.base("oficial").registro.versao_base
    return RelatorioAvaliacao(
        executado_em=datetime.now().astimezone(),
        split=split,  # type: ignore[arg-type]
        cenarios=cenarios,  # type: ignore[arg-type]
        versao_base=base,
        versao_app=versao_app(),
        config_modelo={
            "provider": llm.nome,
            "modelo": llm.modelo,
            "temperatura": settings.llm_temperature,
            "max_tokens": settings.llm_max_tokens,
            "embeddings": settings.embeddings_provider,
            "top_k": settings.retrieval_top_k,
            "evidencia_min_score": settings.evidencia_min_score,
            "juiz": settings.judge_provider,
            "repeticoes": repeticoes,
            "perguntas": len(perguntas),
        },
        recuperacao=metricas_recuperacao(execs),
        resposta=metricas_resposta(execs),
        por_categoria=metricas_por_categoria(execs),
        itens=itens,
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Avaliação do assistente (numerador/denominador em todas as métricas)."
    )
    p.add_argument("--split", choices=["dev", "holdout", "todos"], default="dev")
    p.add_argument(
        "--cenarios", default="oficial", help="lista separada por vírgula: oficial,sem_kyc,adversarial"
    )
    p.add_argument("--repeticoes", type=int, default=1)
    p.add_argument("--saida", type=Path, required=True)
    p.add_argument("--juiz", choices=["none", "llm"], default="none")
    p.add_argument("--limite", type=int, default=None, help="só as N primeiras perguntas (smoke test do CI)")
    args = p.parse_args(argv)

    cenarios = [c.strip() for c in args.cenarios.split(",") if c.strip()]
    invalidos = [c for c in cenarios if c not in CENARIOS_VALIDOS]
    if invalidos:
        p.error(f"cenários inválidos: {invalidos}")
    if args.juiz == "llm":
        # TODO(avaliacao): ligar judge.juiz_llm quando JUDGE_PROVIDER estiver configurado.
        print("aviso: --juiz llm ainda não implementado; usando só o juiz determinístico", file=sys.stderr)

    settings = get_settings()
    configurar_logging("WARNING")  # o relatório é a saída; o log de cada resposta fica quieto
    relatorio = avaliar(settings, args.split, cenarios, args.repeticoes, args.limite)
    saida = args.saida if args.saida.is_absolute() else Path.cwd() / args.saida
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(relatorio.model_dump_json(indent=2) + "\n", encoding="utf-8")
    # TODO(avaliacao): gravar também a versão Markdown legível (reports/avaliacao_<split>.md).

    print(f"relatório gravado em {args.saida}")
    for grupo, metricas in (("recuperacao", relatorio.recuperacao), ("resposta", relatorio.resposta)):
        for nome, f in metricas.items():
            taxa = f"{f.taxa:.0%}" if f.taxa is not None else "n/a"
            print(f"  {grupo}.{nome}: {f.numerador}/{f.denominador} ({taxa})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
