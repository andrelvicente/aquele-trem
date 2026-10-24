"""Glossary documents. They have no municipality or crop foreign key."""

from __future__ import annotations

from rag.documents.generator import GeneratedDocument
from rag.documents.glossario_pt import GLOSSARIO


def glossary_documents() -> list[GeneratedDocument]:
    """Return one document per static glossary term."""
    documents: list[GeneratedDocument] = []
    for termo, texto in GLOSSARIO:
        documents.append(
            GeneratedDocument(
                municipio_id=None,
                cultura_id=None,
                conteudo=f"Glossário — {termo}. {texto}",
                metadata={"doc_tipo": "glossario", "termo": termo},
                doc_tipo="glossario",
                chave=f"glossario:{termo}",
            )
        )
    return documents
