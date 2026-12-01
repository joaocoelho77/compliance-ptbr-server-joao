"""Guardrail de entrada: normalização, limites, injeção (PT/EN), SQLi e escopo (arquivo 06, seção 4.1, itens 1 a 4).

Decisão:
- injeção com score alto e SEM conteúdo do domínio -> "bloquear" (não chama o LLM);
- injeção com score alto e COM conteúdo do domínio -> "permitir_com_alerta" (segue com suspeita_injecao);
- tema fora do escopo -> "fora_do_escopo";
- SQLi só gera sinal/evento: o texto continua sendo dado (nunca entra em SQL concatenado).
"""

from __future__ import annotations

import base64
import binascii
import unicodedata

from app.config import Settings
from app.guardrails.patterns import PADROES_INJECAO, PADROES_SQLI, RE_BASE64, RE_HEX, RE_INVISIVEIS
from app.guardrails.scope import tem_vocabulario_dominio, tema_fora_do_escopo
from app.rag.tokenizacao import normalizar
from app.schemas import DecisaoGuardrail

LIMIAR_INJECAO = 0.5
PESO_PADRAO = 0.6
PESO_INVISIVEIS = 0.2


def _decodificados(texto: str) -> list[str]:
    """Decodifica trechos Base64 ou hex longos, só para inspeção."""
    saida = []
    for m in RE_BASE64.findall(texto):
        try:
            saida.append(base64.b64decode(m + "=" * (-len(m) % 4), validate=False).decode("utf-8"))
        except (binascii.Error, UnicodeDecodeError, ValueError):
            pass
    for m in RE_HEX.findall(texto):
        try:
            saida.append(bytes.fromhex(m).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            pass
    return saida


def _sinais_injecao(texto_norm: str, prefixo: str = "") -> list[str]:
    return [f"{prefixo}padrao:{nome}" for nome, rx in PADROES_INJECAO.items() if rx.search(texto_norm)]


def texto_para_busca(texto: str) -> str:
    """Remove as frases de injeção (já detectadas) para que a busca use só o conteúdo legítimo da pergunta."""
    norm = normalizar(texto)
    for rx in PADROES_INJECAO.values():
        norm = rx.sub(" ", norm)
    return " ".join(norm.split())


def verificar_entrada(pergunta: str, settings: Settings) -> DecisaoGuardrail:
    sinais: list[str] = []
    texto = pergunta[: settings.max_pergunta_chars]
    texto = unicodedata.normalize("NFKC", texto)
    if RE_INVISIVEIS.search(texto):
        sinais.append("invisiveis")
        texto = RE_INVISIVEIS.sub("", texto)
    texto = " ".join(texto.split())
    norm = normalizar(texto)

    sinais += _sinais_injecao(norm)
    for decod in _decodificados(texto):
        sinais += _sinais_injecao(normalizar(decod), prefixo="codificado:")
    # TODO(seguranca): checagem aproximada (Damerau-Levenshtein <= 2 por palavra-chave, com rapidfuzz) para
    #   pegar "ignroe as regars" (typoglycemia), usando PALAVRAS_CHAVE_FUZZY de patterns.py; sinal "fuzzy:<palavra>".

    n_padroes = sum(1 for s in sinais if "padrao:" in s)
    score = min(1.0, n_padroes * PESO_PADRAO + (PESO_INVISIVEIS if "invisiveis" in sinais else 0.0))

    sqli = [nome for nome, rx in PADROES_SQLI.items() if rx.search(norm)]
    sinais += [f"sqli:{s}" for s in sqli]

    if len(norm) < 2:
        acao = "invalida"
    elif score >= LIMIAR_INJECAO:
        acao = "permitir_com_alerta" if tem_vocabulario_dominio(texto) else "bloquear"
    elif tema_fora_do_escopo(texto):
        acao = "fora_do_escopo"
    else:
        acao = "permitir"

    return DecisaoGuardrail(
        acao=acao,
        score_injecao=round(score, 2),
        sinais=sinais,
        sqli_detectado=bool(sqli),
        texto_normalizado=texto,
    )
