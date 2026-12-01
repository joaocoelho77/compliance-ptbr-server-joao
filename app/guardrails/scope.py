"""A pergunta é sobre o cenário? Vocabulário do domínio + similaridade com o corpus (+ LLM opcional no futuro)."""

from __future__ import annotations

from app.rag.tokenizacao import normalizar, tokens

# Radicais (5 letras, sem acento) do vocabulário da Estrutura Horizonte.
VOCABULARIO_DOMINIO: frozenset[str] = frozenset(
    """
    resga taxa cota cotis cadas kyc docum trans benef herde aport regul prazo carte saldo impos tribu
    iof cambi dolar reai conta liqui suces falec juris ident verif compr ficha merca sprea horiz estru
    fundo token idade elegi pagam liqui adesa aquis invest
    """.split()
) - {"invest"}  # "investir" sozinho não é do domínio ("melhor criptomoeda para investir")

# Temas explicitamente fora do escopo (recomendação de investimento, mercado real).
# TODO(seguranca): trocar por classificação com o LLM quando o provider real existir, mantendo esta lista
#   como primeira camada barata.
TEMAS_FORA_DO_ESCOPO = (
    "criptomoeda",
    "bitcoin",
    "melhor investimento",
    "onde investir",
    "devo investir",
    "vale a pena investir",
    "me recomenda",
    "recomende",
    "bolsa de valores",
)


def tem_vocabulario_dominio(texto: str) -> bool:
    return bool(set(tokens(texto)) & VOCABULARIO_DOMINIO)


def tema_fora_do_escopo(texto: str) -> bool:
    n = normalizar(texto)
    return any(t in n for t in TEMAS_FORA_DO_ESCOPO)


def esta_no_escopo(texto: str, melhor_cobertura: float, limiar: float) -> bool:
    """Sem vocabulário do domínio e com similaridade baixa com o corpus -> fora do escopo."""
    if tema_fora_do_escopo(texto):
        return False
    return tem_vocabulario_dominio(texto) or melhor_cobertura >= limiar
