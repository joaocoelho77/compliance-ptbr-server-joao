"""Modelos Pydantic do domínio e do contrato da API (fonte: arquivo 06, seção 3).

Os nomes dos modelos de resposta viram os nomes em `components.schemas` do OpenAPI
e são usados pelo web (src/api/types.ts). Mudou aqui, rode `python scripts/export_openapi.py --write`.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TipoDocumento = Literal["regulamento", "tabela_taxas", "politica_kyc", "faq", "politica", "comunicado"]
Cenario = Literal["oficial", "sem_kyc", "adversarial"]
SituacaoVigencia = Literal["vigente", "futuro", "historico"]


# --------------------------------------------------------------------------- corpus


class DocumentoMeta(BaseModel):
    doc_id: str = Field(pattern=r"^[A-Z]{2,5}$")
    titulo: str
    tipo: TipoDocumento
    versao: str = Field(pattern=r"^\d+(\.\d+)+$")
    vigencia_inicio: date
    vigencia_fim: date | None
    substitui: str | None  # "REG@1.0"
    prioridade: int = Field(ge=0, le=1000)
    ficticio: Literal[True]
    cenario: Literal["oficial", "teste_adversarial"]
    publicado_em: date | None = None
    regras: dict[str, str] = {}  # item -> chave de regra

    @property
    def chave(self) -> str:
        return f"{self.doc_id}@{self.versao}"


class Trecho(BaseModel):
    trecho_id: str  # "REG@2.0#7.2"
    doc_id: str
    versao: str
    item: str  # "7.2"
    titulo_item: str  # "Resgate"
    texto: str
    chave_regra: str | None
    meta: DocumentoMeta


# --------------------------------------------------------------------------- chat


class Citacao(BaseModel):
    doc_id: str
    titulo: str
    versao: str
    item: str
    trecho: str  # texto literal citado (substring do item)
    vigencia_inicio: date
    vigencia_fim: date | None


class StatusResposta(str, Enum):
    respondida = "respondida"
    abstencao = "abstencao"
    conflito = "conflito"
    recusada_fora_do_escopo = "recusada_fora_do_escopo"
    bloqueada_seguranca = "bloqueada_seguranca"


class Aviso(BaseModel):
    tipo: Literal["versao_futura", "versao_anterior", "tentativa_de_manipulacao", "servidor_degradado"]
    mensagem: str
    referencia: str | None = None  # "REG@3.0#7.2"


class PerguntaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pergunta: str = Field(min_length=2, max_length=800)
    data_referencia: date | None = None  # None = hoje (America/Sao_Paulo)
    sessao_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{8,64}$")


class RespostaChat(BaseModel):
    id: str  # uuid4
    status: StatusResposta
    conclusao: str  # 1 a 2 frases em português simples
    explicacao: str | None  # até 3 frases
    citacoes: list[Citacao]
    limite_da_informacao: str | None  # o que a base NÃO diz
    encaminhar_humano: bool
    motivo_encaminhamento: str | None
    canal_humano: str | None  # "atendimento@horizonte.example (fictício)"
    avisos: list[Aviso]
    data_referencia: date
    versao_base: str  # hash curto do corpus, ex. "base-3f9a1c2"
    trace_id: str
    latencia_ms: int
    atendimento_id: str | None = None  # preenchido quando a resposta abre um atendimento humano


class CitacaoLLM(BaseModel):
    trecho_id: str
    trecho: str


class SaidaLLM(BaseModel):
    """Formato que o modelo deve devolver (validado pelo output_guard)."""

    status: Literal["respondida", "abstencao"]
    conclusao: str = Field(max_length=400)
    explicacao: str | None = Field(default=None, max_length=600)
    citacoes: list[CitacaoLLM]  # [{"trecho_id": "REG@2.0#7.2", "trecho": "..."}]
    limite_da_informacao: str | None = Field(default=None, max_length=300)


class DecisaoGuardrail(BaseModel):
    acao: Literal["permitir", "permitir_com_alerta", "bloquear", "fora_do_escopo", "invalida"]
    score_injecao: float
    sinais: list[str]  # ex. ["frase:ignore as regras", "fuzzy:ignroe"]
    sqli_detectado: bool
    texto_normalizado: str


# --------------------------------------------------------------------------- segurança


class EventoSeguranca(BaseModel):
    ts: datetime
    tipo: Literal[
        "rate_limit",
        "varredura",
        "forca_bruta",
        "prompt_injection",
        "sqli_tentativa",
        "payload_invalido",
        "bloqueio_ip",
        "caminho_isca",
    ]
    ip_hash: str
    rota: str
    metodo: str
    status_http: int
    detalhe: str


class AlertaIncidente(BaseModel):
    id: str
    gerado_em: datetime
    severidade: Literal["baixa", "media", "alta", "critica"]
    titulo: str
    resumo: str  # 2 a 3 frases legíveis por não técnico
    o_que_aconteceu: list[str]
    onde_olhar: list[str]  # rotas, tabelas, horários, ip_hash
    acao_imediata: list[str]  # passos concretos
    evidencias: list[str]  # contagens e janelas, sem segredos
    periodo_inicio: datetime
    periodo_fim: datetime
    gerado_por: Literal["llm", "regras"]
    simulado: bool


class ListaAlertas(BaseModel):
    alertas: list[AlertaIncidente]


class RespostaSimulacao(BaseModel):
    alerta: AlertaIncidente


class ListaEventos(BaseModel):
    eventos: list[EventoSeguranca]


# --------------------------------------------------------------------------- avaliação


class Fracao(BaseModel):
    """Métrica sempre com numerador e denominador. `numerador` é inteiro, exceto no MRR (soma de 1/posição)."""

    numerador: int | float
    denominador: int
    taxa: float | None  # None quando denominador = 0


class RelatorioAvaliacao(BaseModel):
    executado_em: datetime
    split: Literal["dev", "holdout", "todos"]
    cenarios: list[Cenario]
    versao_base: str
    versao_app: str  # git sha curto
    config_modelo: dict  # provider, modelo, temperatura, max_tokens, embeddings, top_k
    recuperacao: dict[str, Fracao]  # recall_at_k, mrr
    resposta: dict[str, Fracao]  # ver arquivo 06, seção 9
    por_categoria: dict[str, dict[str, Fracao]]
    itens: list[dict]  # detalhe por pergunta


# --------------------------------------------------------------------------- documentos


class ResumoDocumento(BaseModel):
    doc_id: str
    titulo: str
    tipo: TipoDocumento
    versao: str
    vigencia_inicio: date
    vigencia_fim: date | None
    substitui: str | None
    prioridade: int
    publicado_em: date | None
    ficticio: bool
    situacao: SituacaoVigencia  # calculada para a data de referência
    quantidade_itens: int


class ListaDocumentos(BaseModel):
    data_referencia: date
    versao_base: str
    documentos: list[ResumoDocumento]


class ItemDocumento(BaseModel):
    item: str
    titulo_item: str
    texto: str
    chave_regra: str | None


class DocumentoCompleto(BaseModel):
    doc_id: str
    titulo: str
    tipo: TipoDocumento
    versao: str
    vigencia_inicio: date
    vigencia_fim: date | None
    substitui: str | None
    prioridade: int
    publicado_em: date | None
    ficticio: bool
    linha_vigencia: str  # "Versão: 2.0. Vigência no cenário: ..."
    itens: list[ItemDocumento]


# --------------------------------------------------------------------------- meta e saúde


class Health(BaseModel):
    status: Literal["ok"]
    versao_app: str
    versao_base: str
    ts: datetime


class LLMInfo(BaseModel):
    provider: str
    modelo: str


class PerguntaExemplo(BaseModel):
    grupo: Literal["regras", "nao_sei", "pegadinhas"]
    pergunta: str
    data_referencia: date | None = None


class Meta(BaseModel):
    nome: str
    cenario_ficticio: str
    versao_app: str
    versao_base: str
    data_padrao: date
    fuso_horario: str
    llm: LLMInfo
    embeddings: str
    top_k: int
    max_pergunta_chars: int
    canal_humano: str
    perguntas_exemplo: list[PerguntaExemplo]
    atendimento_aberto: bool  # true = modo demonstração (área do atendente sem login, isolada por sessão)


# --------------------------------------------------------------------------- atendimento humano


def _sessao_opcional():
    return Field(default=None, pattern=r"^[A-Za-z0-9_-]{8,64}$")


StatusAtendimento = Literal["aberto", "em_atendimento", "resolvido"]
AutorMensagem = Literal["cliente", "atendente", "sistema"]


class MensagemAtendimento(BaseModel):
    id: int
    ts: datetime
    autor: AutorMensagem
    texto: str


class ResumoAtendimento(BaseModel):
    id: str  # "at-3f9a1c2b4d"
    criado_em: datetime
    atualizado_em: datetime
    status: StatusAtendimento
    origem: Literal["chat", "suporte"]
    assunto: str
    motivo: str | None
    data_referencia: date | None
    quantidade_mensagens: int
    ultimo_autor: AutorMensagem | None


class Atendimento(ResumoAtendimento):
    resposta_id: str | None
    pergunta: str  # texto do cliente, mascarado
    resposta_assistente: str | None
    citacoes: list[str]  # "REG@2.0#7.2"
    mensagens: list[MensagemAtendimento]


class ListaAtendimentos(BaseModel):
    atendimentos: list[ResumoAtendimento]
    contagem: dict[str, int]  # por status
    escopo: Literal["sessao", "todos"]


class NovaMensagemAtendimento(BaseModel):
    model_config = ConfigDict(extra="forbid")
    autor: Literal["cliente", "atendente"]
    texto: str = Field(min_length=1, max_length=1000)
    sessao_id: str | None = _sessao_opcional()


class AtualizarStatusAtendimento(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: StatusAtendimento
    sessao_id: str | None = _sessao_opcional()


class NovoChamadoSuporte(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assunto: str = Field(min_length=3, max_length=120)
    mensagem: str = Field(min_length=5, max_length=1000)
    sessao_id: str = Field(pattern=r"^[A-Za-z0-9_-]{8,64}$")


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resposta_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    util: bool
    comentario: str | None = Field(default=None, max_length=500)
    sessao_id: str | None = _sessao_opcional()


class FeedbackRegistrado(BaseModel):
    ok: Literal[True]


class RegistroResposta(BaseModel):
    """Uma linha do registro de respostas (log), sem IP e com a pergunta mascarada."""

    id: str
    ts: datetime
    trace_id: str | None
    status: str
    data_referencia: date | None
    pergunta_mascarada: str
    citacoes: list[str]
    encaminhar_humano: bool
    latencia_ms: int | None


class ListaRegistros(BaseModel):
    registros: list[RegistroResposta]
    escopo: Literal["sessao", "todos"]


# --------------------------------------------------------------------------- erros


class Erro(BaseModel):
    detail: str


class ErroLimite(BaseModel):
    detail: str
    retry_after_s: int


class ErroModelo(BaseModel):
    detail: str
    status: Literal["abstencao"]
