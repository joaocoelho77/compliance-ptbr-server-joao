def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["status"] == "ok"
    assert corpo["versao_base"].startswith("base-")


def test_health_tem_cabecalhos_de_seguranca(client):
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'none'" in r.headers["content-security-policy"]


def test_meta_traz_perguntas_de_exemplo_e_modelo(client):
    r = client.get("/api/v1/meta")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["llm"]["provider"] == "fake"
    grupos = {p["grupo"] for p in corpo["perguntas_exemplo"]}
    assert grupos == {"regras", "nao_sei", "pegadinhas"}
