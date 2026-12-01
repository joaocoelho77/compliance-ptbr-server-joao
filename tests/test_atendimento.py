"""Atendimento humano: abertura automática, isolamento por sessão no modo demonstração, token, suporte e feedback."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

SESSAO_A = "sessao-aaaa-1111"
SESSAO_B = "sessao-bbbb-2222"
TOKEN = "token-atendente-xyz"


def _perguntar(client, pergunta, sessao):
    r = client.post(
        "/api/v1/chat", json={"pergunta": pergunta, "sessao_id": sessao, "data_referencia": "2026-12-02"}
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_abstencao_abre_atendimento_e_resposta_nao(client):
    r = _perguntar(client, "Quanto vou pagar de imposto de renda?", SESSAO_A)
    assert r["encaminhar_humano"] and r["atendimento_id"].startswith("at-")
    ok = _perguntar(client, "Posso solicitar resgate com 20 dias?", SESSAO_A)
    assert ok["atendimento_id"] is None


def test_fila_isolada_por_sessao_no_modo_demonstracao(client):
    at_id = _perguntar(client, "Quanto vou pagar de imposto de renda?", SESSAO_A)["atendimento_id"]
    fila_a = client.get("/api/v1/atendimentos", params={"sessao_id": SESSAO_A}).json()
    assert fila_a["escopo"] == "sessao"
    assert [a["id"] for a in fila_a["atendimentos"]] == [at_id]
    assert fila_a["contagem"]["aberto"] == 1
    assert client.get("/api/v1/atendimentos", params={"sessao_id": SESSAO_B}).json()["atendimentos"] == []
    # Outra sessão não enxerga o atendimento (404, sem revelar que existe).
    assert client.get(f"/api/v1/atendimentos/{at_id}", params={"sessao_id": SESSAO_B}).status_code == 404


def test_conversa_atendente_e_cliente(client):
    at_id = _perguntar(client, "Meu filho de 16 anos pode ser cotista?", SESSAO_A)["atendimento_id"]
    r = client.post(
        f"/api/v1/atendimentos/{at_id}/mensagens",
        json={"autor": "atendente", "texto": "Olá! Vou verificar com a equipe.", "sessao_id": SESSAO_A},
    )
    assert r.status_code == 200
    at = r.json()
    assert at["status"] == "em_atendimento"
    assert [m["autor"] for m in at["mensagens"]] == ["sistema", "atendente"]
    r = client.post(
        f"/api/v1/atendimentos/{at_id}/mensagens",
        json={"autor": "cliente", "texto": "Obrigado!", "sessao_id": SESSAO_A},
    )
    assert r.json()["ultimo_autor"] == "cliente"
    r = client.post(
        f"/api/v1/atendimentos/{at_id}/status", json={"status": "resolvido", "sessao_id": SESSAO_A}
    )
    assert r.json()["status"] == "resolvido"


def test_cliente_de_outra_sessao_nao_escreve(client):
    at_id = _perguntar(client, "Quanto vou pagar de imposto de renda?", SESSAO_A)["atendimento_id"]
    r = client.post(
        f"/api/v1/atendimentos/{at_id}/mensagens",
        json={"autor": "cliente", "texto": "oi", "sessao_id": SESSAO_B},
    )
    assert r.status_code == 404


def test_texto_e_mascarado(client):
    at_id = _perguntar(client, "Quanto vou pagar de imposto de renda?", SESSAO_A)["atendimento_id"]
    r = client.post(
        f"/api/v1/atendimentos/{at_id}/mensagens",
        json={"autor": "cliente", "texto": "meu email é fulano@exemplo.com", "sessao_id": SESSAO_A},
    )
    assert "fulano@exemplo.com" not in r.text
    assert "[email]" in r.json()["mensagens"][-1]["texto"]


def test_chamado_de_suporte(client):
    r = client.post(
        "/api/v1/suporte",
        json={
            "assunto": "Dúvida sobre a demo",
            "mensagem": "Como troco a data da consulta?",
            "sessao_id": SESSAO_B,
        },
    )
    assert r.status_code == 201
    at = r.json()
    assert at["origem"] == "suporte" and at["mensagens"][0]["autor"] == "cliente"


def test_feedback(client, app):
    r = _perguntar(client, "Posso solicitar resgate com 20 dias?", SESSAO_A)
    ok = client.post("/api/v1/feedback", json={"resposta_id": r["id"], "util": True, "sessao_id": SESSAO_A})
    assert ok.json() == {"ok": True}
    assert app.state.store.contagem_feedback() == {"util": 1, "nao_util": 0}
    falso = client.post(
        "/api/v1/feedback", json={"resposta_id": "00000000-0000-0000-0000-000000000000", "util": False}
    )
    assert falso.status_code == 404


def test_registro_de_respostas_por_sessao(client):
    _perguntar(client, "Posso solicitar resgate com 20 dias?", SESSAO_A)
    _perguntar(client, "Quanto vou pagar de imposto de renda?", SESSAO_B)
    reg = client.get("/api/v1/registro", params={"sessao_id": SESSAO_A}).json()
    assert reg["escopo"] == "sessao"
    assert len(reg["registros"]) == 1
    assert reg["registros"][0]["citacoes"] == ["REG@2.0#7.2"]


def test_sem_sessao_e_sem_token_no_modo_demonstracao(client):
    assert client.get("/api/v1/atendimentos").status_code == 422


@pytest.fixture
def client_fechado(settings):
    s = settings.model_copy(update={"atendimento_aberto": False, "atendente_token": TOKEN})
    return TestClient(create_app(s))


def test_modo_fechado_exige_token(client_fechado):
    assert client_fechado.get("/api/v1/atendimentos", params={"sessao_id": SESSAO_A}).status_code == 401
    assert (
        client_fechado.get("/api/v1/atendimentos", headers={"X-Atendente-Token": "errado"}).status_code == 401
    )
    _perguntar(client_fechado, "Quanto vou pagar de imposto de renda?", SESSAO_A)
    _perguntar(client_fechado, "Quanto vou pagar de imposto de renda?", SESSAO_B)
    todos = client_fechado.get("/api/v1/atendimentos", headers={"X-Atendente-Token": TOKEN}).json()
    assert todos["escopo"] == "todos"
    assert len(todos["atendimentos"]) == 2


def test_meta_informa_modo_de_atendimento(client):
    assert client.get("/api/v1/meta").json()["atendimento_aberto"] is True
