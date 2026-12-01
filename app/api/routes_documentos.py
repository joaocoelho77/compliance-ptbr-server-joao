"""GET /api/v1/documentos (lista com vigência na data) e GET /api/v1/documentos/{doc_id}/versoes/{versao}."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.api.deps import get_retriever, get_settings_app
from app.config import Settings
from app.kb.versioning import situacao
from app.pipeline.date_resolver import resolver_data
from app.rag.retriever import Retriever
from app.schemas import DocumentoCompleto, Erro, ItemDocumento, ListaDocumentos, ResumoDocumento

router = APIRouter(prefix="/api/v1/documentos", tags=["documentos"])


@router.get("", response_model=ListaDocumentos, summary="Documentos do cenário com vigência na data")
def listar_documentos(
    data_referencia: Annotated[date | None, Query(description="Padrão: hoje em America/Sao_Paulo")] = None,
    settings: Settings = Depends(get_settings_app),
    retriever: Retriever = Depends(get_retriever),
) -> ListaDocumentos:
    data_ref = resolver_data(data_referencia, settings.tz_padrao)
    registro = retriever.base("oficial").registro
    docs = sorted(registro.documentos.values(), key=lambda d: (d.meta.doc_id, d.meta.vigencia_inicio))
    return ListaDocumentos(
        data_referencia=data_ref,
        versao_base=registro.versao_base,
        documentos=[
            ResumoDocumento(
                doc_id=d.meta.doc_id,
                titulo=d.meta.titulo,
                tipo=d.meta.tipo,
                versao=d.meta.versao,
                vigencia_inicio=d.meta.vigencia_inicio,
                vigencia_fim=d.meta.vigencia_fim,
                substitui=d.meta.substitui,
                prioridade=d.meta.prioridade,
                publicado_em=d.meta.publicado_em,
                ficticio=d.meta.ficticio,
                situacao=situacao(d.meta, data_ref),
                quantidade_itens=len(d.trechos),
            )
            for d in docs
        ],
    )


@router.get(
    "/{doc_id}/versoes/{versao}",
    response_model=DocumentoCompleto,
    summary="Documento completo, com itens",
    responses={404: {"model": Erro, "description": "Documento ou versão inexistente"}},
)
def obter_documento(
    doc_id: Annotated[str, Path(pattern=r"^[A-Z]{2,5}$", examples=["REG"])],
    versao: Annotated[str, Path(pattern=r"^\d+(\.\d+)+$", examples=["2.0"])],
    retriever: Retriever = Depends(get_retriever),
) -> DocumentoCompleto:
    doc = retriever.base("oficial").registro.documento(doc_id, versao)
    if doc is None:
        raise HTTPException(status_code=404, detail="documento não encontrado")
    m = doc.meta
    return DocumentoCompleto(
        doc_id=m.doc_id,
        titulo=m.titulo,
        tipo=m.tipo,
        versao=m.versao,
        vigencia_inicio=m.vigencia_inicio,
        vigencia_fim=m.vigencia_fim,
        substitui=m.substitui,
        prioridade=m.prioridade,
        publicado_em=m.publicado_em,
        ficticio=m.ficticio,
        linha_vigencia=doc.linha_vigencia,
        itens=[
            ItemDocumento(item=t.item, titulo_item=t.titulo_item, texto=t.texto, chave_regra=t.chave_regra)
            for t in doc.trechos
        ],
    )
