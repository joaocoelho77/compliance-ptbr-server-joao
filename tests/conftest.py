"""Fixtures: settings de teste, app, client e corpus. Tudo sem rede e sem chave (fake + hash)."""

from __future__ import annotations

import os

# Antes de importar o app: nada de .env local, banco em memória, provider fake.
os.environ.update(
    {
        "APP_ENV": "test",
        "LLM_PROVIDER": "fake",
        "EMBEDDINGS_PROVIDER": "hash",
        "DB_PATH": ":memory:",
        "ADMIN_TOKEN": "token-de-teste-123",
        "IP_HASH_SALT": "sal-de-teste",
        "TRUST_PROXY_HEADERS": "false",
        "LOG_LEVEL": "WARNING",
    }
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.rag.retriever import Retriever, construir_base  # noqa: E402
from app.security.rate_limit import limiter  # noqa: E402


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def limpar_rate_limit():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(scope="session")
def retriever_sessao() -> Retriever:
    s = Settings(_env_file=None)
    return Retriever(s, lambda c: construir_base(s, c))
