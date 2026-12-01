"""Valida o corpus: front-matter, numeração, marcação FICTÍCIO, chaves de regra, separação oficial x adversarial
e se todo item citado no gabarito existe.

    python scripts/validate_corpus.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.config import Settings  # noqa: E402
from app.eval.dataset import carregar_perguntas  # noqa: E402
from app.kb.loader import ErroCorpus, ler_documento, validar_documento  # noqa: E402
from app.kb.registry import carregar_registro  # noqa: E402


def validar_pasta(pasta: Path, cenario_esperado: str) -> tuple[list[str], list[str]]:
    nomes, erros = [], []
    for caminho in sorted(pasta.glob("*.md")):
        try:
            meta, corpo = ler_documento(caminho)
        except ErroCorpus as e:
            erros.append(str(e))
            continue
        esperado_nome = f"{meta.doc_id}_v{meta.versao}.md"
        if caminho.name != esperado_nome:
            erros.append(f"{caminho.name}: nome deveria ser {esperado_nome}")
        if meta.cenario != cenario_esperado:
            erros.append(f"{caminho.name}: cenario={meta.cenario}, esperado {cenario_esperado}")
        erros += [f"{caminho.name}: {e}" for e in validar_documento(meta, corpo)]
        nomes.append(
            f"{meta.doc_id}@{meta.versao} ({meta.tipo}, vigência {meta.vigencia_inicio} a {meta.vigencia_fim or 'sem término'})"
        )
    return nomes, erros


def main() -> int:
    s = Settings(_env_file=None)
    oficial = s.caminho(s.corpus_dir)
    adversarial = s.caminho(s.corpus_adversarial_dir)

    docs_of, erros = validar_pasta(oficial, "oficial")
    docs_adv, erros_adv = validar_pasta(adversarial, "teste_adversarial")
    erros += erros_adv

    nomes_of = {p.name for p in oficial.glob("*.md")}
    nomes_adv = {p.name for p in adversarial.glob("*.md")}
    if nomes_of != nomes_adv:
        erros.append(
            f"a cópia adversarial deve ter os mesmos arquivos do oficial: diferença {sorted(nomes_of ^ nomes_adv)}"
        )

    # O gabarito e o kit nunca ficam dentro das pastas indexadas.
    for pasta in (oficial, adversarial):
        for proibido in ("perguntas.jsonl", "perguntas-gabarito.json", "README.md"):
            if (pasta / proibido).exists():
                erros.append(f"{proibido} não pode estar em {pasta} (vazaria o gabarito)")

    # Todo item citado no gabarito existe no corpus.
    try:
        registro = carregar_registro(oficial)
        perguntas = carregar_perguntas(s.caminho("data/eval/perguntas.jsonl"))
        for q in perguntas:
            for f in [q.fonte, *q.fontes_adicionais]:
                if f is not None and registro.trecho(f.trecho_id) is None:
                    erros.append(f"gabarito {q.id}: item inexistente {f.trecho_id}")
    except (ErroCorpus, ValueError) as e:
        erros.append(str(e))

    print(f"{len(docs_of)} documentos oficiais:")
    for d in docs_of:
        print(f"  - {d}")
    print(f"{len(docs_adv)} documentos adversariais (cenario: teste_adversarial)")
    if erros:
        print(f"\n{len(erros)} erro(s):")
        for e in erros:
            print(f"  ERRO {e}")
        return 1
    print("corpus válido")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
