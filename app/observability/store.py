"""SQLite: respostas, eventos de segurança, alertas, atendimentos humanos e feedback. Todas as consultas usam placeholders `?`.

Nunca grava chaves, o prompt de sistema ou o token admin. Retenção: apaga registros antigos no startup.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from app.schemas import (
    AlertaIncidente,
    Atendimento,
    EventoSeguranca,
    MensagemAtendimento,
    RegistroResposta,
    ResumoAtendimento,
)

SQL_CRIAR = """
CREATE TABLE IF NOT EXISTS respostas (id TEXT PRIMARY KEY, ts TEXT NOT NULL, trace_id TEXT, ip_hash TEXT, cenario TEXT,
  data_referencia TEXT, pergunta_mascarada TEXT, status TEXT, encaminhar_humano INTEGER, citacoes TEXT, registro_json TEXT,
  sessao_id TEXT);
CREATE TABLE IF NOT EXISTS eventos_seguranca (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, tipo TEXT, ip_hash TEXT,
  rota TEXT, metodo TEXT, status_http INTEGER, detalhe TEXT);
CREATE TABLE IF NOT EXISTS alertas (id TEXT PRIMARY KEY, gerado_em TEXT, severidade TEXT, simulado INTEGER, alerta_json TEXT);
CREATE INDEX IF NOT EXISTS idx_eventos_ts ON eventos_seguranca(ts);
CREATE INDEX IF NOT EXISTS idx_respostas_sessao ON respostas(sessao_id);
CREATE TABLE IF NOT EXISTS atendimentos (id TEXT PRIMARY KEY, criado_em TEXT NOT NULL, atualizado_em TEXT NOT NULL,
  status TEXT, origem TEXT, sessao_id TEXT, resposta_id TEXT, assunto TEXT, pergunta TEXT, resposta_assistente TEXT,
  motivo TEXT, data_referencia TEXT, citacoes TEXT);
CREATE INDEX IF NOT EXISTS idx_atendimentos_sessao ON atendimentos(sessao_id);
CREATE TABLE IF NOT EXISTS mensagens_atendimento (id INTEGER PRIMARY KEY AUTOINCREMENT, atendimento_id TEXT NOT NULL,
  ts TEXT NOT NULL, autor TEXT, texto TEXT);
CREATE INDEX IF NOT EXISTS idx_mensagens_atendimento ON mensagens_atendimento(atendimento_id);
CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, resposta_id TEXT,
  util INTEGER, comentario TEXT, sessao_id TEXT);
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
                "pergunta_mascarada, status, encaminhar_humano, citacoes, registro_json, sessao_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
                    registro.get("sessao_id"),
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
                "WHERE julianday(ts) >= julianday(?) ORDER BY julianday(ts) DESC LIMIT ?",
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
            self._con.execute(
                "DELETE FROM mensagens_atendimento WHERE atendimento_id IN "
                "(SELECT id FROM atendimentos WHERE atualizado_em < ?)",
                (limite,),
            )
            self._con.execute("DELETE FROM atendimentos WHERE atualizado_em < ?", (limite,))
            self._con.execute("DELETE FROM feedback WHERE ts < ?", (limite,))
            self._con.commit()

    # ------------------------------------------------------------------ registro de respostas

    def ultimas_respostas(self, n: int, sessao_id: str | None) -> list[RegistroResposta]:
        """sessao_id=None devolve todas (só com token de atendente)."""
        sql = "SELECT registro_json FROM respostas"
        params: tuple = ()
        if sessao_id is not None:
            sql += " WHERE sessao_id = ?"
            params = (sessao_id,)
        sql += " ORDER BY ts DESC LIMIT ?"
        with self._lock:
            linhas = self._con.execute(sql, (*params, n)).fetchall()
        saida = []
        for (j,) in linhas:
            r = json.loads(j)
            saida.append(
                RegistroResposta(
                    id=r["resposta_id"],
                    ts=r["ts"],
                    trace_id=r.get("trace_id"),
                    status=r.get("status", ""),
                    data_referencia=r.get("data_referencia"),
                    pergunta_mascarada=r.get("pergunta_mascarada", ""),
                    citacoes=r.get("citacoes", []),
                    encaminhar_humano=bool(r.get("encaminhar_humano")),
                    latencia_ms=r.get("latencia_ms"),
                )
            )
        return saida

    def resposta_existe(self, resposta_id: str) -> bool:
        with self._lock:
            return (
                self._con.execute("SELECT 1 FROM respostas WHERE id = ?", (resposta_id,)).fetchone()
                is not None
            )

    # ------------------------------------------------------------------ atendimento humano

    def criar_atendimento(
        self,
        *,
        agora: datetime,
        origem: str,
        sessao_id: str | None,
        assunto: str,
        pergunta: str,
        resposta_id: str | None = None,
        resposta_assistente: str | None = None,
        motivo: str | None = None,
        data_referencia: str | None = None,
        citacoes: list[str] | None = None,
        mensagem_inicial: tuple[str, str] | None = None,
    ) -> str:
        at_id = "at-" + uuid.uuid4().hex[:10]
        ts = agora.isoformat()
        with self._lock:
            self._con.execute(
                "INSERT INTO atendimentos (id, criado_em, atualizado_em, status, origem, sessao_id, resposta_id, assunto, "
                "pergunta, resposta_assistente, motivo, data_referencia, citacoes) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    at_id,
                    ts,
                    ts,
                    "aberto",
                    origem,
                    sessao_id,
                    resposta_id,
                    assunto,
                    pergunta,
                    resposta_assistente,
                    motivo,
                    data_referencia,
                    json.dumps(citacoes or [], ensure_ascii=False),
                ),
            )
            if mensagem_inicial:
                autor, texto = mensagem_inicial
                self._con.execute(
                    "INSERT INTO mensagens_atendimento (atendimento_id, ts, autor, texto) VALUES (?, ?, ?, ?)",
                    (at_id, ts, autor, texto),
                )
            self._con.commit()
        return at_id

    def _resumo(self, linha: tuple) -> ResumoAtendimento:
        at_id, criado, atualizado, status, origem, assunto, motivo, data_ref, qtd, ultimo = linha
        return ResumoAtendimento(
            id=at_id,
            criado_em=criado,
            atualizado_em=atualizado,
            status=status,
            origem=origem,
            assunto=assunto,
            motivo=motivo,
            data_referencia=data_ref,
            quantidade_mensagens=qtd,
            ultimo_autor=ultimo,
        )

    _SQL_RESUMO = (
        "SELECT a.id, a.criado_em, a.atualizado_em, a.status, a.origem, a.assunto, a.motivo, a.data_referencia, "
        "(SELECT COUNT(*) FROM mensagens_atendimento m WHERE m.atendimento_id = a.id), "
        "(SELECT m.autor FROM mensagens_atendimento m WHERE m.atendimento_id = a.id ORDER BY m.id DESC LIMIT 1) "
        "FROM atendimentos a"
    )

    def listar_atendimentos(
        self, sessao_id: str | None, status: str | None = None, limite: int = 100
    ) -> list[ResumoAtendimento]:
        """sessao_id=None devolve todos (só com token de atendente)."""
        filtros, params = [], []
        if sessao_id is not None:
            filtros.append("a.sessao_id = ?")
            params.append(sessao_id)
        if status is not None:
            filtros.append("a.status = ?")
            params.append(status)
        sql = self._SQL_RESUMO + (" WHERE " + " AND ".join(filtros) if filtros else "")
        sql += " ORDER BY a.atualizado_em DESC LIMIT ?"
        with self._lock:
            linhas = self._con.execute(sql, (*params, limite)).fetchall()
        return [self._resumo(linha) for linha in linhas]

    def contagem_atendimentos(self, sessao_id: str | None) -> dict[str, int]:
        sql = "SELECT status, COUNT(*) FROM atendimentos"
        params: tuple = ()
        if sessao_id is not None:
            sql += " WHERE sessao_id = ?"
            params = (sessao_id,)
        sql += " GROUP BY status"
        with self._lock:
            linhas = self._con.execute(sql, params).fetchall()
        contagem = {"aberto": 0, "em_atendimento": 0, "resolvido": 0}
        contagem.update({s: n for s, n in linhas})
        return contagem

    def sessao_do_atendimento(self, at_id: str) -> tuple[bool, str | None]:
        """(existe, sessao_id)."""
        with self._lock:
            linha = self._con.execute("SELECT sessao_id FROM atendimentos WHERE id = ?", (at_id,)).fetchone()
        return (linha is not None, linha[0] if linha else None)

    def obter_atendimento(self, at_id: str) -> Atendimento | None:
        with self._lock:
            base = self._con.execute(self._SQL_RESUMO + " WHERE a.id = ?", (at_id,)).fetchone()
            if base is None:
                return None
            extra = self._con.execute(
                "SELECT resposta_id, pergunta, resposta_assistente, citacoes FROM atendimentos WHERE id = ?",
                (at_id,),
            ).fetchone()
            msgs = self._con.execute(
                "SELECT id, ts, autor, texto FROM mensagens_atendimento WHERE atendimento_id = ? ORDER BY id",
                (at_id,),
            ).fetchall()
        resumo = self._resumo(base)
        resposta_id, pergunta, resposta_assistente, citacoes = extra
        return Atendimento(
            **resumo.model_dump(),
            resposta_id=resposta_id,
            pergunta=pergunta,
            resposta_assistente=resposta_assistente,
            citacoes=json.loads(citacoes or "[]"),
            mensagens=[MensagemAtendimento(id=i, ts=ts, autor=a, texto=tx) for i, ts, a, tx in msgs],
        )

    def adicionar_mensagem(self, at_id: str, autor: str, texto: str, agora: datetime) -> None:
        """Mensagem do atendente move um atendimento "aberto" para "em_atendimento"."""
        ts = agora.isoformat()
        with self._lock:
            self._con.execute(
                "INSERT INTO mensagens_atendimento (atendimento_id, ts, autor, texto) VALUES (?, ?, ?, ?)",
                (at_id, ts, autor, texto),
            )
            if autor == "atendente":
                self._con.execute(
                    "UPDATE atendimentos SET status = ? WHERE id = ? AND status = ?",
                    ("em_atendimento", at_id, "aberto"),
                )
            self._con.execute("UPDATE atendimentos SET atualizado_em = ? WHERE id = ?", (ts, at_id))
            self._con.commit()

    def atualizar_status(self, at_id: str, status: str, agora: datetime) -> None:
        with self._lock:
            self._con.execute(
                "UPDATE atendimentos SET status = ?, atualizado_em = ? WHERE id = ?",
                (status, agora.isoformat(), at_id),
            )
            self._con.commit()

    # ------------------------------------------------------------------ feedback

    def registrar_feedback(
        self, resposta_id: str, util: bool, comentario: str | None, sessao_id: str | None, agora: datetime
    ) -> None:
        with self._lock:
            self._con.execute(
                "INSERT INTO feedback (ts, resposta_id, util, comentario, sessao_id) VALUES (?, ?, ?, ?, ?)",
                (agora.isoformat(), resposta_id, int(util), comentario, sessao_id),
            )
            self._con.commit()

    def contagem_feedback(self) -> dict[str, int]:
        with self._lock:
            linhas = self._con.execute("SELECT util, COUNT(*) FROM feedback GROUP BY util").fetchall()
        d = {"util": 0, "nao_util": 0}
        for util, n in linhas:
            d["util" if util else "nao_util"] = n
        return d
