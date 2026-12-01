"""SQLite: respostas, eventos de segurança e alertas. Todas as consultas usam placeholders `?`.

Nunca grava chaves, o prompt de sistema ou o token admin. Retenção: apaga registros antigos no startup.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

from app.schemas import AlertaIncidente, EventoSeguranca

SQL_CRIAR = """
CREATE TABLE IF NOT EXISTS respostas (id TEXT PRIMARY KEY, ts TEXT NOT NULL, trace_id TEXT, ip_hash TEXT, cenario TEXT,
  data_referencia TEXT, pergunta_mascarada TEXT, status TEXT, encaminhar_humano INTEGER, citacoes TEXT, registro_json TEXT);
CREATE TABLE IF NOT EXISTS eventos_seguranca (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, tipo TEXT, ip_hash TEXT,
  rota TEXT, metodo TEXT, status_http INTEGER, detalhe TEXT);
CREATE TABLE IF NOT EXISTS alertas (id TEXT PRIMARY KEY, gerado_em TEXT, severidade TEXT, simulado INTEGER, alerta_json TEXT);
CREATE INDEX IF NOT EXISTS idx_eventos_ts ON eventos_seguranca(ts);
"""


class Store:
    def __init__(self, db_path: Path | str):  # cria tabelas se não existirem
        db = str(db_path)
        if db != ":memory:":
            Path(db).parent.mkdir(parents=True, exist_ok=True)
        self._con = sqlite3.connect(db, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._con.executescript(SQL_CRIAR)
            self._con.commit()

    def tabelas(self) -> set[str]:
        with self._lock:
            linhas = self._con.execute("SELECT name FROM sqlite_master WHERE type = ?", ("table",)).fetchall()
        return {n for (n,) in linhas}

    def registrar_resposta(self, registro: dict) -> None:
        with self._lock:
            self._con.execute(
                "INSERT OR REPLACE INTO respostas (id, ts, trace_id, ip_hash, cenario, data_referencia, "
                "pergunta_mascarada, status, encaminhar_humano, citacoes, registro_json) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    registro["resposta_id"],
                    registro["ts"],
                    registro.get("trace_id"),
                    registro.get("ip_hash"),
                    registro.get("cenario"),
                    registro.get("data_referencia"),
                    registro.get("pergunta_mascarada"),
                    registro.get("status"),
                    int(bool(registro.get("encaminhar_humano"))),
                    json.dumps(registro.get("citacoes", []), ensure_ascii=False),
                    json.dumps(registro, ensure_ascii=False, default=str),
                ),
            )
            self._con.commit()

    def contar_respostas(self) -> int:
        with self._lock:
            return self._con.execute("SELECT COUNT(*) FROM respostas").fetchone()[0]

    def registrar_evento(self, evento: EventoSeguranca) -> None:
        with self._lock:
            self._con.execute(
                "INSERT INTO eventos_seguranca (ts, tipo, ip_hash, rota, metodo, status_http, detalhe) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    evento.ts.isoformat(),
                    evento.tipo,
                    evento.ip_hash,
                    evento.rota,
                    evento.metodo,
                    evento.status_http,
                    evento.detalhe,
                ),
            )
            self._con.commit()

    def eventos_desde(self, desde: datetime, limite: int = 1000) -> list[EventoSeguranca]:
        with self._lock:
            linhas = self._con.execute(
                "SELECT ts, tipo, ip_hash, rota, metodo, status_http, detalhe FROM eventos_seguranca "
                "WHERE ts >= ? ORDER BY ts DESC LIMIT ?",
                (desde.isoformat(), limite),
            ).fetchall()
        return [
            EventoSeguranca(ts=ts, tipo=tipo, ip_hash=ip, rota=rota, metodo=met, status_http=st, detalhe=det)
            for ts, tipo, ip, rota, met, st, det in linhas
        ]

    def salvar_alerta(self, alerta: AlertaIncidente) -> None:
        with self._lock:
            self._con.execute(
                "INSERT OR REPLACE INTO alertas (id, gerado_em, severidade, simulado, alerta_json) VALUES (?, ?, ?, ?, ?)",
                (
                    alerta.id,
                    alerta.gerado_em.isoformat(),
                    alerta.severidade,
                    int(alerta.simulado),
                    alerta.model_dump_json(),
                ),
            )
            self._con.commit()

    def ultimos_alertas(self, n: int, incluir_simulados: bool) -> list[AlertaIncidente]:
        sql = "SELECT alerta_json FROM alertas"
        params: tuple = ()
        if not incluir_simulados:
            sql += " WHERE simulado = ?"
            params = (0,)
        sql += " ORDER BY gerado_em DESC LIMIT ?"
        with self._lock:
            linhas = self._con.execute(sql, (*params, n)).fetchall()
        return [AlertaIncidente.model_validate_json(j) for (j,) in linhas]

    def aplicar_retencao(self, dias: int, agora: datetime) -> None:
        limite = (agora - timedelta(days=dias)).isoformat()
        with self._lock:
            self._con.execute("DELETE FROM respostas WHERE ts < ?", (limite,))
            self._con.execute("DELETE FROM eventos_seguranca WHERE ts < ?", (limite,))
            self._con.execute("DELETE FROM alertas WHERE gerado_em < ?", (limite,))
            self._con.commit()
