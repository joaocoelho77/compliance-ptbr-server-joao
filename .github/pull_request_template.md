## O que muda

<!-- 1 a 3 frases. Qual TODO(<frente>) este PR resolve? -->

## Como testar

<!-- Comandos ou perguntas para colar na demo. -->

## Checklist

- [ ] `pytest -q` e `ruff check .` passam
- [ ] `python scripts/validate_corpus.py` passa (se mexeu em `data/`)
- [ ] Mudou schema ou rota? Rodei `python scripts/export_openapi.py --write contracts/openapi.yaml` e avisei o web (`npm run sync:contract`)
- [ ] Mudou prompt, recuperação ou regras? Rodei `make eval-dev` **sem olhar o holdout** e anexei os números (numerador/denominador)
- [ ] Nenhum segredo, dado pessoal real ou linguagem imprópria (edital 9.2-A (e))
- [ ] Dependência nova? Licença conferida (nada de GPL/AGPL/LGPL) e anotada em `docs/decisoes-estrutura.md`
