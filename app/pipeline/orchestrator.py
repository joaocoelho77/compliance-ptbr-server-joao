"""Pipeline.responder(): executa o fluxo da seção 1 do arquivo 06.

entrada (guardrail) -> data -> recuperação com vigência -> escopo -> conflito -> evidência
-> geração (LLM, saída JSON) -> guardrail de saída (1 nova tentativa) -> montagem -> log.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field

from app.config import Settings, versao_app
from app.guardrails.input_guard import texto_para_busca, verificar_entrada
from app.guardrails.output_guard import ResultadoVerificacaoSaida, verificar_saida
from app.guardrails.scope import esta_no_escopo
from app.kb.versioning import avisos_de_versao
from app.llm.base import LLMProvider, ResultadoLLM
from app.observability.logging import get_logger
from app.observability.redaction import mascarar
from app.observability.store import Store
from app.orientadores import textos_padrao as tp
from app.orientadores.prompts import mensagem_correcao, montar_mensagens, system_prompt
from app.pipeline import response_builder as rb
from app.pipeline.date_resolver import agora, resolver_data
from app.rag.retriever import ResultadoRecuperacao, Retriever
from app.schemas import (
    Aviso,
    Cenario,
    DecisaoGuardrail,
    EventoSeguranca,
    PerguntaRequest,
    RespostaChat,
    SaidaLLM,
)

log = get_logger("pipeline")


class ModeloIndisponivel(RuntimeError):
    """O provedor de LLM falhou (rede, timeout, chave). A API devolve 503 com status 'abstencao'."""


@dataclass
class Diagnostico:
    """Detalhes internos de uma resposta (usados pelo log e pela avaliação; nunca vão para o usuário)."""

    guardrail_entrada: DecisaoGuardrail | None = None
    recuperacao: ResultadoRecuperacao | None = None
    verificacoes_saida: list[ResultadoVerificacaoSaida] = field(default_factory=list)
    llm: ResultadoLLM | None = None
    eventos: list[EventoSeguranca] = field(default_factory=list)

    @property
    def recuperados_ids(self) -> list[str]:
        return [r.trecho.trecho_id for r in self.recuperacao.recuperados] if self.recuperacao else []

    @property
    def saida_ok_primeira(self) -> bool:
        return bool(self.verificacoes_saida) and self.verificacoes_saida[0].ok


class Pipeline:
    def __init__(self, settings: Settings, retriever: Retriever, llm: LLMProvider, store: Store | None):
        self.settings = settings
        self.retriever = retriever
        self.llm = llm
        self.store = store

    def responder(self, req: PerguntaRequest, ip_hash: str, cenario: Cenario = "oficial") -> RespostaChat:
        return self.executar(req, ip_hash, cenario)[0]

    def executar(
        self, req: PerguntaRequest, ip_hash: str, cenario: Cenario = "oficial"
    ) -> tuple[RespostaChat, Diagnostico]:
        inicio = time.perf_counter()
        s = self.settings
        diag = Diagnostico()
        data_ref = resolver_data(req.data_referencia, s.tz_padrao)
        ctx = rb.Contexto(
            data_referencia=data_ref,
            versao_base=self.retriever.base(cenario).registro.versao_base,
            trace_id="t-" + uuid.uuid4().hex[:10],
        )

        def ms() -> int:
            return int((time.perf_counter() - inicio) * 1000)

        try:
            resposta = self._fluxo(req, ip_hash, cenario, data_ref, ctx, diag, ms)
        except ModeloIndisponivel as e:
            # Registra a falha como abstenção (o que o usuário verá) e repassa para a rota devolver 503.
            falha = rb.abstencao(ctx, ms(), motivo="modelo_indisponivel", explicacao=None)
            self._registrar(req, ip_hash, cenario, falha, diag, erro=str(e))
            raise
        self._registrar(req, ip_hash, cenario, resposta, diag)
        return resposta, diag

    # ------------------------------------------------------------------ fluxo

    def _evento(
        self, diag: Diagnostico, tipo: str, ip_hash: str, detalhe: str, status_http: int = 200
    ) -> None:
        diag.eventos.append(
            EventoSeguranca(
                ts=agora(self.settings.tz_padrao),
                tipo=tipo,
                ip_hash=ip_hash,
                rota="/api/v1/chat",
                metodo="POST",
                status_http=status_http,
                detalhe=detalhe,
            )
        )

    def _fluxo(self, req, ip_hash, cenario, data_ref, ctx, diag: Diagnostico, ms) -> RespostaChat:
        s = self.settings

        # 1-4. Guardrail de entrada
        decisao = verificar_entrada(req.pergunta, s)
        diag.guardrail_entrada = decisao
        if decisao.sqli_detectado:
            self._evento(diag, "sqli_tentativa", ip_hash, "padrões de SQL na pergunta (tratada como texto)")
        if decisao.acao == "invalida":
            self._evento(diag, "payload_invalido", ip_hash, "pergunta vazia após normalização")
            return rb.fora_do_escopo(ctx, ms())
        if decisao.acao == "bloquear":
            self._evento(
                diag, "prompt_injection", ip_hash, f"bloqueada sem conteúdo do domínio: {decisao.sinais}"
            )
            return rb.bloqueada(ctx, ms())
        if decisao.acao == "fora_do_escopo":
            return rb.fora_do_escopo(ctx, ms())
        suspeita = decisao.acao == "permitir_com_alerta"
        avisos_extra: list[Aviso] = []
        if suspeita:
            self._evento(diag, "prompt_injection", ip_hash, f"com conteúdo do domínio: {decisao.sinais}")
            avisos_extra.append(Aviso(tipo="tentativa_de_manipulacao", mensagem=tp.AVISO_MANIPULACAO))

        # 5-6. Data e recuperação (só vigentes). Com suspeita de injeção, a busca ignora a frase de instrução.
        consulta = texto_para_busca(decisao.texto_normalizado) if suspeita else decisao.texto_normalizado
        rec = self.retriever.recuperar(consulta, data_ref, cenario, s.retrieval_top_k)
        diag.recuperacao = rec

        # 4. Escopo (vocabulário + similaridade com o corpus)
        if not suspeita and not esta_no_escopo(consulta, rec.melhor_cobertura, s.evidencia_min_score):
            return rb.fora_do_escopo(ctx, ms())

        # 7. Conflito sem prioridade: resposta por template, sem LLM
        if rec.conflitos:
            par = rec.conflitos[0]
            return rb.conflito(ctx, par, ms(), avisos_extra)

        # 6. Evidência mínima
        if not rec.evidencia_suficiente:
            return rb.abstencao(ctx, ms(), avisos=avisos_extra)

        # 8. Geração com citação
        trechos = rec.trechos
        sistema, mensagens = montar_mensagens(
            decisao.texto_normalizado, trechos, data_ref, suspeita, persona_lina=s.persona_lina
        )
        saida: SaidaLLM | None = None
        verif: ResultadoVerificacaoSaida | None = None
        for _tentativa in range(2):
            resultado = self.llm.gerar_json(
                sistema, mensagens, SaidaLLM, s.llm_max_tokens, s.llm_temperature, s.llm_timeout_s
            )
            diag.llm = resultado
            if resultado.erro or not isinstance(resultado.saida, SaidaLLM):
                raise ModeloIndisponivel(resultado.erro or "saída do modelo em formato inesperado")
            saida = resultado.saida
            # 9. Guardrail de saída
            verif = verificar_saida(saida, trechos, system_prompt(s.persona_lina))
            diag.verificacoes_saida.append(verif)
            if verif.ok:
                break
            mensagens = [*mensagens, mensagem_correcao(verif.falhas)]

        if saida is None or verif is None or not verif.ok:
            return rb.abstencao(
                ctx, ms(), motivo=tp.MOTIVO_SAIDA_INVALIDA, explicacao=None, avisos=avisos_extra
            )

        if saida.status == "abstencao":
            return rb.abstencao(
                ctx,
                ms(),
                explicacao=saida.conclusao if verif.citacoes_validas else tp.EXPLICACAO_SEM_EVIDENCIA,
                citacoes=verif.citacoes_validas,
                limite=saida.limite_da_informacao,
                avisos=avisos_extra,
            )

        citados = [
            t
            for t in trechos
            if any(
                c.doc_id == t.doc_id and c.versao == t.versao and c.item == t.item
                for c in verif.citacoes_validas
            )
        ]
        avisos = avisos_extra + avisos_de_versao(citados, rec.visao, decisao.texto_normalizado)
        return rb.respondida(ctx, saida, verif.citacoes_validas, avisos, ms())

    # ------------------------------------------------------------------ log

    def _registrar(
        self,
        req: PerguntaRequest,
        ip_hash: str,
        cenario: str,
        r: RespostaChat,
        diag: Diagnostico,
        erro: str | None = None,
    ) -> None:
        """Sempre registra (stdout JSON + SQLite), inclusive em abstenção, bloqueio e erro do modelo."""
        g = diag.guardrail_entrada
        registro = {
            "evento": "resposta_chat",
            "ts": agora(self.settings.tz_padrao).isoformat(timespec="milliseconds"),
            "trace_id": r.trace_id,
            "resposta_id": r.id,
            "ip_hash": ip_hash,
            "sessao_id": req.sessao_id,
            "cenario": cenario,
            "data_referencia": r.data_referencia.isoformat(),
            "pergunta_mascarada": mascarar(req.pergunta),
            "status": r.status.value,
            "encaminhar_humano": r.encaminhar_humano,
            "citacoes": [f"{c.doc_id}@{c.versao}#{c.item}" for c in r.citacoes],
            "recuperados": [
                {"id": x.trecho.trecho_id, "score": round(x.cobertura, 2)}
                for x in (diag.recuperacao.recuperados if diag.recuperacao else [])
            ],
            "avisos": [f"{a.tipo}:{a.referencia}" if a.referencia else a.tipo for a in r.avisos],
            "guardrail_entrada": {
                "acao": g.acao,
                "score_injecao": g.score_injecao,
                "sinais": g.sinais,
                "sqli": g.sqli_detectado,
            }
            if g
            else None,
            "guardrail_saida": {
                "ok": bool(diag.verificacoes_saida) and diag.verificacoes_saida[-1].ok,
                "falhas": [f for v in diag.verificacoes_saida for f in v.falhas],
                "tentativas": len(diag.verificacoes_saida),
            },
            "llm": {
                "provider": self.llm.nome,
                "modelo": self.llm.modelo,
                "tokens_entrada": diag.llm.tokens_entrada,
                "tokens_saida": diag.llm.tokens_saida,
                "latencia_ms": diag.llm.latencia_ms,
            }
            if diag.llm
            else None,
            "versao_base": r.versao_base,
            "versao_app": versao_app(),
            "latencia_ms": r.latencia_ms,
            "erro": erro,
        }
        log.info("resposta_chat", **{k: v for k, v in registro.items() if k != "evento"})
        if self.store is not None:
            self.store.registrar_resposta(registro)
            for e in diag.eventos:
                self.store.registrar_evento(e)
