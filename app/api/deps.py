"""Dependências comuns das rotas: settings, store, pipeline, retriever, LLM de triagem e autenticação admin."""

from __future__ import annotations

from fastapi import Request

from app.config import Settings
from app.llm.base import LLMProvider
from app.observability.store import Store
from app.pipeline.orchestrator import Pipeline
from app.rag.retriever import Retriever
from app.security.admin_auth import exigir_admin  # noqa: F401  (reexportado para as rotas)


def get_settings_app(request: Request) -> Settings:
    return request.app.state.settings


def get_store(request: Request) -> Store:
    return request.app.state.store


def get_pipeline(request: Request) -> Pipeline:
    return request.app.state.pipeline


def get_retriever(request: Request) -> Retriever:
    return request.app.state.retriever


def get_llm_triagem(request: Request) -> LLMProvider | None:
    return request.app.state.llm_triagem
