"""Coverage of a municipality/crop series: positive years, zeros and nulls."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, ProducaoAgricola
from rag.tools.result import ToolResult


def coverage(session: Session, *, municipio_id: int, cultura_id: int) -> ToolResult:
    """Count years with production, explicit zeros and missing values."""
    rows = session.execute(
        select(ProducaoAgricola.ano, ProducaoAgricola.quantidade_produzida)
        .where(
            ProducaoAgricola.municipio_id == municipio_id,
            ProducaoAgricola.cultura_id == cultura_id,
        )
        .order_by(ProducaoAgricola.ano)
    ).all()
    positivos: list[int] = []
    zeros: list[int] = []
    nulos: list[int] = []
    for row in rows:
        if row.quantidade_produzida is None:
            nulos.append(int(row.ano))
        elif float(row.quantidade_produzida) > 0:
            positivos.append(int(row.ano))
        else:
            zeros.append(int(row.ano))
    municipio = session.scalar(select(Municipio.nome).where(Municipio.id == municipio_id))
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    linha = {
        "municipio": municipio,
        "cultura": cultura,
        "anos_com_producao": len(positivos),
        "anos_zero": len(zeros),
        "anos_nulos": len(nulos),
        "primeiro_ano": positivos[0] if positivos else None,
        "ultimo_ano": positivos[-1] if positivos else None,
    }
    return ToolResult(
        ferramenta="coverage",
        colunas=tuple(linha.keys()),
        linhas=(linha,),
        unidade="anos",
        proveniencia={
            "tabela": "producao_agricola",
            "municipio_id": municipio_id,
            "cultura_id": cultura_id,
            "n_linhas": len(rows),
        },
        vazio=not rows,
        nota="zero é produção registrada como ausente; nulo é dado não disponível no PAM",
    )
