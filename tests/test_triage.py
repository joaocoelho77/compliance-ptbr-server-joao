"""Alerta de incidente a partir de eventos sintéticos (provider fake)."""

import random

import pytest

from app.api.routes_seguranca import eventos_sinteticos
from app.llm.base import resultado_de_texto
from app.llm.fake_provider import FakeLLM
from app.observability.triage import triar
from app.schemas import AlertaIncidente


def test_eventos_sinteticos_geram_alerta_valido(settings):
    eventos = eventos_sinteticos(settings, random.Random(7))
    alerta = triar(eventos, FakeLLM(), simulado=True)
    AlertaIncidente.model_validate(alerta.model_dump())
    assert alerta.simulado
    assert alerta.severidade in ("media", "alta", "critica")
    assert alerta.o_que_aconteceu and alerta.acao_imediata and alerta.evidencias


def test_llm_falhando_usa_regras(settings):
    alerta = triar(eventos_sinteticos(settings, random.Random(1)), FakeLLM(falhar=True), simulado=True)
    assert alerta.gerado_por == "regras"


def test_simulacao_pela_api(client):
    r = client.post("/api/v1/seguranca/simulacao")
    assert r.status_code == 200
    alerta = r.json()["alerta"]
    assert alerta["simulado"] is True
    assert client.get("/api/v1/seguranca/alertas").json()["alertas"][0]["id"] == alerta["id"]


@pytest.mark.parametrize("modo", ["valido", "invalido", "timeout"])
def test_provedor_recebe_so_contagens_e_janela(settings, modo):
    enviados = []

    class ProvedorTeste:
        nome = "teste"

        def gerar_json(self, sistema, mensagens, schema, **kwargs):
            enviados.append(mensagens[0].conteudo)
            if modo == "timeout":
                raise TimeoutError()
            bruto = (
                '{"titulo":"Limite atingido","resumo":"Houve eventos na janela."}'
                if modo == "valido"
                else "{}"
            )
            return resultado_de_texto(bruto, schema, 10, 10, 1)

    evento = eventos_sinteticos(settings, random.Random(3))[0]
    evento.rota = evento.ip_hash = evento.detalhe = "dado-privado"
    alerta = triar([evento], ProvedorTeste(), simulado=True)
    assert len(enviados) == 1 and "dado-privado" not in enviados[0]
    assert "dado-privado" not in alerta.model_dump_json()
    assert alerta.gerado_por == ("llm" if modo == "valido" else "regras")
    assert alerta.simulado and alerta.periodo_inicio == alerta.periodo_fim == evento.ts
    assert alerta.evidencias == [f"{evento.tipo}: 1"]


@pytest.mark.parametrize("cenario", ["rate_limit", "varredura", "forca_bruta", "todos"])
def test_simulador_local(cenario):
    from scripts.simulate_attack import simular

    alerta = simular(cenario)
    esperado = (
        {"rate_limit": 1, "varredura": 1, "forca_bruta": 1, "bloqueio_ip": 2}
        if cenario == "todos"
        else {cenario: 1}
    )
    if cenario in ("varredura", "forca_bruta"):
        esperado["bloqueio_ip"] = 1
    assert set(alerta.evidencias) == {f"{tipo}: {n}" for tipo, n in esperado.items()}
    assert alerta.simulado and alerta.gerado_por == "regras"
