"""Data de referência efetiva: a do request ou hoje no fuso TZ_PADRAO (America/Sao_Paulo).

Limitação declarada: datas citadas no TEXTO da pergunta ("em agosto") não mudam a data de referência.
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo


def hoje(tz: str = "America/Sao_Paulo") -> date:
    return datetime.now(ZoneInfo(tz)).date()


def agora(tz: str = "America/Sao_Paulo") -> datetime:
    return datetime.now(ZoneInfo(tz))


def resolver_data(data_referencia: date | None, tz: str = "America/Sao_Paulo") -> date:
    return data_referencia or hoje(tz)
