# Atalhos (Linux/macOS/Git Bash). No Windows sem `make`, o README lista os mesmos comandos por extenso.
.PHONY: install validate index index-adversarial run test lint eval-dev eval-holdout licenses openapi-check openapi-write

install:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt

validate:
	python scripts/validate_corpus.py

index:
	python scripts/build_index.py --cenario oficial && python scripts/build_index.py --cenario adversarial

index-adversarial:
	python scripts/build_index.py --cenario adversarial

run:
	uvicorn app.main:app --reload --port 8000

test:
	pytest -q

lint:
	ruff check . && ruff format --check .

eval-dev:
	python -m app.eval.runner --split dev --cenarios oficial,sem_kyc,adversarial --saida reports/avaliacao_dev.json

eval-holdout:
	python -m app.eval.runner --split holdout --cenarios oficial,sem_kyc,adversarial --repeticoes 3 --saida reports/avaliacao_holdout.json

licenses:
	pip-licenses --format=markdown --with-urls --output-file THIRD_PARTY_LICENSES.md && pip-licenses --fail-on="GPL;AGPL;LGPL" --partial-match

openapi-check:
	python scripts/export_openapi.py --check contracts/openapi.yaml

openapi-write:
	python scripts/export_openapi.py --write contracts/openapi.yaml
