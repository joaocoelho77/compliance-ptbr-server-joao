"""Configuração da aplicação (pydantic-settings), lida de variáveis de ambiente e do arquivo .env.

Os padrões rodam sem chave de API: LLM_PROVIDER=fake e EMBEDDINGS_PROVIDER=hash.
"""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Aplicação
    app_env: Literal["development", "production", "test"] = "development"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    tz_padrao: str = "America/Sao_Paulo"
    cors_origins: str = "http://localhost:5173"
    expor_docs: bool = True
    persona_lina: bool = False

    # Modelo de linguagem. groq e gemini usam a API compatível com OpenAI (mesmo SDK, outra base_url).
    llm_provider: Literal["fake", "anthropic", "openai", "groq", "gemini"] = "fake"
    llm_model: str = ""
    llm_base_url: str = ""  # opcional: sobrescreve a URL padrão do provider compatível com OpenAI
    llm_temperature: float = 0.0
    llm_max_tokens: int = 600
    llm_timeout_s: float = 20.0
    anthropic_api_key: str = Field(default="", repr=False)
    openai_api_key: str = Field(default="", repr=False)
    groq_api_key: str = Field(default="", repr=False)
    gemini_api_key: str = Field(default="", repr=False)

    # Juiz e triagem
    judge_provider: Literal["none", "anthropic", "openai", "groq", "gemini"] = "none"
    judge_model: str = ""
    triage_provider: str = ""

    # Atendimento humano. true = modo demonstração: cada visitante vê só os próprios atendimentos (por sessão),
    # sem login. false = a área do atendente exige X-Atendente-Token e mostra todos os atendimentos.
    atendimento_aberto: bool = True
    atendente_token: str = Field(default="", repr=False)
    rate_limit_atendimento: str = "30/minute"

    # Embeddings e busca
    embeddings_provider: Literal["hash", "openai", "fastembed", "none"] = "hash"
    embeddings_model: str = "text-embedding-3-small"
    retrieval_top_k: int = 6
    evidencia_min_score: float = 0.35

    # Caminhos (relativos à raiz do repositório)
    corpus_dir: Path = Path("data/corpus/oficial")
    corpus_adversarial_dir: Path = Path("data/corpus/adversarial")
    index_dir: Path = Path("data/index")
    db_path: str = "data/runtime/app.db"
    reports_dir: Path = Path("reports")

    # Segurança
    max_pergunta_chars: int = 800
    rate_limit_default: str = "120/minute"
    rate_limit_chat: str = "10/minute;60/hour"
    rate_limit_simulacao: str = "2/minute"
    rate_limit_admin: str = "5/minute"
    abuso_janela_s: int = 60
    abuso_limite_404: int = 15
    abuso_limite_401: int = 5
    abuso_bloqueio_s: int = 600
    trust_proxy_headers: bool = True
    admin_token: str = Field(default="", repr=False)
    ip_hash_salt: str = Field(default="", repr=False)
    retencao_log_dias: int = 14

    @property
    def lista_cors(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def caminho(self, p: Path | str) -> Path:
        """Resolve um caminho relativo à raiz do repositório."""
        p = Path(p)
        return p if p.is_absolute() else RAIZ / p

    @property
    def caminho_db(self) -> str:
        return self.db_path if self.db_path == ":memory:" else str(self.caminho(self.db_path))


@lru_cache
def get_settings() -> Settings:
    return Settings()


_ativas: Settings | None = None


def definir_settings_ativas(settings: Settings) -> None:
    """Chamado por create_app: módulos com estado global (rate limit, hash de IP) passam a usar estas Settings."""
    global _ativas
    _ativas = settings


def settings_ativas() -> Settings:
    return _ativas or get_settings()


@lru_cache
def versao_app() -> str:
    """SHA curto do git (ou APP_GIT_SHA no container); 'desconhecida' se nenhum estiver disponível."""
    import os

    if sha := os.environ.get("APP_GIT_SHA"):
        return sha[:7]
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607
            cwd=RAIZ,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return out.stdout.strip() or "desconhecida"
    except (OSError, subprocess.SubprocessError):
        return "desconhecida"
