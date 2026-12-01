"""Log estruturado em JSON (structlog) no stdout, com trace_id em cada linha de resposta."""

from __future__ import annotations

import logging
import sys

import structlog


def configurar_logging(nivel: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s", stream=sys.stdout, level=getattr(logging, nivel.upper(), logging.INFO)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=False, key="ts_log"),
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, nivel.upper(), logging.INFO)),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )


def get_logger(nome: str = "app") -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(nome)
