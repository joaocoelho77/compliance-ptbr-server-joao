"""As rotas e os schemas de app.openapi() batem com contracts/openapi.yaml."""

import yaml


def test_openapi_do_app_igual_ao_contrato(app, settings):
    spec = app.openapi()
    spec["info"]["version"] = "1"
    contrato = yaml.safe_load(settings.caminho("contracts/openapi.yaml").read_text(encoding="utf-8"))
    assert set(spec["paths"]) == set(contrato["paths"])
    assert set(spec["components"]["schemas"]) == set(contrato["components"]["schemas"])
    assert spec == contrato, "rode: python scripts/export_openapi.py --write contracts/openapi.yaml"


def test_contrato_tem_os_modelos_usados_pelo_web(settings):
    contrato = yaml.safe_load(settings.caminho("contracts/openapi.yaml").read_text(encoding="utf-8"))
    esperados = {
        "RespostaChat",
        "PerguntaRequest",
        "Citacao",
        "Aviso",
        "ListaDocumentos",
        "DocumentoCompleto",
        "RelatorioAvaliacao",
        "Fracao",
        "ListaAlertas",
        "AlertaIncidente",
        "RespostaSimulacao",
        "Health",
        "Meta",
    }
    assert esperados <= set(contrato["components"]["schemas"])
