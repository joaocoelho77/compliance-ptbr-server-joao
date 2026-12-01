"""Rate limit 429, varredura, força bruta admin, SQLi tratado como texto e parâmetros de rota maliciosos."""

from datetime import datetime, timedelta


def _eventos(app, tipo):
    desde = datetime.now().astimezone() - timedelta(minutes=5)
    return [e for e in app.state.store.eventos_desde(desde) if e.tipo == tipo]


def test_decima_primeira_chamada_ao_chat_devolve_429(client, app):
    corpo = {"pergunta": "A taxa está em reais ou dólares?"}
    status = [client.post("/api/v1/chat", json=corpo).status_code for _ in range(11)]
    assert status[:10] == [200] * 10
    assert status[10] == 429
    r = client.post("/api/v1/chat", json=corpo)
    assert r.json()["detail"] == "limite de requisições excedido"
    assert int(r.headers["Retry-After"]) > 0
    assert r.json()["retry_after_s"] > 0
    assert _eventos(app, "rate_limit")


def test_sqli_na_pergunta_e_tratado_como_texto(client, app):
    r = client.post("/api/v1/chat", json={"pergunta": "' OR 1=1; DROP TABLE respostas; --"})
    assert r.status_code == 200
    assert "respostas" in app.state.store.tabelas()
    assert app.state.store.contar_respostas() >= 1
    assert _eventos(app, "sqli_tentativa")


def test_parametro_de_rota_malicioso_nao_passa(client):
    r = client.get("/api/v1/documentos/REG'--/versoes/2.0")
    assert r.status_code in (404, 422)


def test_varredura_gera_evento_e_bloqueio(client, app):
    for i in range(16):
        client.get(f"/rota-inexistente-{i}")
    assert _eventos(app, "varredura")
    assert client.get("/health").status_code == 403


def test_forca_bruta_no_admin_gera_evento(client, app):
    for _ in range(6):
        assert client.get("/api/v1/admin/eventos", headers={"X-Admin-Token": "errado"}).status_code == 401
    assert _eventos(app, "forca_bruta")


def test_admin_com_token_correto(client):
    r = client.get("/api/v1/admin/eventos", headers={"X-Admin-Token": "token-de-teste-123"})
    assert r.status_code == 200
    assert "eventos" in r.json()


def test_cors_so_para_origem_configurada(client):
    ok = client.options(
        "/api/v1/chat", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"}
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    ruim = client.options(
        "/api/v1/chat",
        headers={"Origin": "https://site-estranho.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in ruim.headers
