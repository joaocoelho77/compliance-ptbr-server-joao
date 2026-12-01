"""Providers reais com clientes falsos (sem rede): JSON válido, JSON com cercas, formato errado e erro de rede."""

from types import SimpleNamespace

import pytest

from app.config import Settings
from app.llm.anthropic_provider import AnthropicLLM
from app.llm.base import Mensagem, extrair_json
from app.llm.factory import criar_llm
from app.llm.openai_provider import URLS_PADRAO, OpenAICompativelLLM
from app.schemas import SaidaLLM

SAIDA_OK = (
    '{"status": "respondida", "conclusao": "A partir de 30 dias.", "explicacao": null, '
    '"citacoes": [{"trecho_id": "REG@2.0#7.2", "trecho": "a partir de 30 dias"}], "limite_da_informacao": null}'
)
MSGS = [Mensagem(papel="user", conteudo="pergunta")]


class ClienteOpenAI:
    def __init__(self, texto=None, erro=None):
        self.chamadas = []
        self._texto, self._erro = texto, erro
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        if self._erro:
            raise self._erro
        msg = SimpleNamespace(content=self._texto)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=msg)],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20),
        )


class ClienteAnthropic:
    def __init__(self, texto=None, erro=None):
        self.chamadas = []
        self._texto, self._erro = texto, erro
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.chamadas.append(kwargs)
        if self._erro:
            raise self._erro
        return SimpleNamespace(
            content=[SimpleNamespace(text=self._texto)],
            usage=SimpleNamespace(input_tokens=90, output_tokens=15),
        )


def _gerar(llm):
    return llm.gerar_json("sistema", MSGS, SaidaLLM, 600, 0.0, 20)


@pytest.mark.parametrize("nome", ["openai", "groq", "gemini"])
def test_openai_compativel_valida_json(nome):
    cliente = ClienteOpenAI(SAIDA_OK)
    r = _gerar(OpenAICompativelLLM(nome, "modelo-x", "", cliente=cliente))
    assert r.erro is None
    assert r.saida.citacoes[0].trecho_id == "REG@2.0#7.2"
    assert (r.tokens_entrada, r.tokens_saida) == (100, 20)
    chamada = cliente.chamadas[0]
    assert chamada["response_format"] == {"type": "json_object"}
    assert chamada["messages"][0]["role"] == "system" and "JSON Schema" in chamada["messages"][0]["content"]


def test_aceita_json_com_cercas_de_codigo():
    r = _gerar(OpenAICompativelLLM("groq", "m", "", cliente=ClienteOpenAI(f"```json\n{SAIDA_OK}\n```")))
    assert r.erro is None


def test_formato_errado_vira_erro_controlado():
    r = _gerar(OpenAICompativelLLM("gemini", "m", "", cliente=ClienteOpenAI('{"status": "talvez"}')))
    assert r.saida is None
    assert r.erro.startswith("saída fora do formato")


def test_falha_de_rede_vira_erro_controlado():
    r = _gerar(OpenAICompativelLLM("groq", "m", "", cliente=ClienteOpenAI(erro=TimeoutError("lento"))))
    assert r.saida is None
    assert r.erro == "groq: TimeoutError"


def test_anthropic_sem_temperatura_e_com_sistema():
    cliente = ClienteAnthropic(SAIDA_OK)
    r = _gerar(AnthropicLLM("claude-x", "", cliente=cliente))
    assert r.erro is None
    assert "temperature" not in cliente.chamadas[0]
    assert "JSON Schema" in cliente.chamadas[0]["system"]


def test_anthropic_erro_de_rede():
    r = _gerar(AnthropicLLM("claude-x", "", cliente=ClienteAnthropic(erro=ConnectionError())))
    assert r.erro == "anthropic: ConnectionError"


def test_fabrica_exige_chave_e_modelo():
    with pytest.raises(ValueError, match="chave"):
        criar_llm(Settings(_env_file=None, llm_provider="groq", llm_model="m", groq_api_key=""))
    with pytest.raises(ValueError, match="LLM_MODEL"):
        criar_llm(Settings(_env_file=None, llm_provider="gemini", llm_model="", gemini_api_key="k"))


def test_fabrica_usa_url_do_provider():
    llm = criar_llm(Settings(_env_file=None, llm_provider="groq", llm_model="m", groq_api_key="k"))
    assert llm.nome == "groq"
    assert str(llm._cliente.base_url).rstrip("/") == URLS_PADRAO["groq"].rstrip("/")


def test_extrair_json_ignora_texto_em_volta():
    assert extrair_json('Claro! {"a": 1} Espero ter ajudado.') == '{"a": 1}'
