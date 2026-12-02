"""Relatório legível, sem alterar o contrato da API."""

from app.schemas import RelatorioAvaliacao


def markdown(r: RelatorioAvaliacao) -> str:
    c = r.config_modelo
    linhas = [
        "# Avaliação — " + r.split,
        "",
        f"Base: {r.versao_base}; app: {r.versao_app}",
        f"Modelo: {c['provider']} / {c['modelo']}",
        f"Juiz: {c['juiz']} / {c.get('modelo_juiz')}",
        f"Execuções: {c['execucoes_concluidas']}/{c['execucoes_previstas']}",
        "",
    ]
    if c["provider"] == "fake":
        linhas += ["**Modelo fake: teste de fluxo, não evidência de qualidade real.**", ""]
    if c["execucoes_concluidas"] != c["execucoes_previstas"]:
        linhas += ["**Incompleto: falhas de execução não entram nas taxas.**", ""]
    for nome, metricas in [
        ("Recuperação", r.recuperacao),
        ("Resposta", r.resposta),
        *r.por_categoria.items(),
    ]:
        linhas += [f"## {nome}", "", "| Métrica | Numerador | Denominador | Taxa |", "|---|---:|---:|---:|"]
        for k, f in metricas.items():
            taxa = f"{f.taxa:.1%}" if f.taxa is not None else "n/a"
            linhas.append(f"| {k} | {f.numerador} | {f.denominador} | {taxa} |")
        linhas.append("")
    linhas += ["## Repetições", "", "| Métrica | Média | Pior | Repetições válidas |", "|---|---:|---:|---:|"]
    for k, v in c["resumo_repeticoes"].items():
        media = f"{v['media']:.1%}" if v["media"] is not None else "n/a"
        pior = f"{v['pior']:.1%}" if v["pior"] is not None else "n/a"
        linhas.append(f"| {k} | {media} | {pior} | {v['repeticoes_validas']} |")
    return "\n".join(linhas) + "\n"
