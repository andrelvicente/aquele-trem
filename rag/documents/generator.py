"""Generate analytical RAG documents from database facts."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cluster, Cultura, FeaturesMl, Municipio, Predicao, ProducaoAgricola
from ml.prediction.constants import TARGET_ESTADO
from rag.constants import (
    CLUSTER_ALGORITHM,
    CV_MODERATE_THRESHOLD,
    CV_STABLE_THRESHOLD,
    FORECAST_MODEL,
    FORECAST_VARIABLE,
    FORECAST_YEAR,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class GeneratedDocument:
    """Analytical document ready for embedding and persistence."""

    municipio_id: int
    cultura_id: int
    conteudo: str
    metadata: dict[str, Any]


def _to_float(value: object) -> float | None:
    """Convert numeric DB values to float, preserving None."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def _format_number(value: float | None, *, decimals: int = 0) -> str:
    """Format numeric values for Portuguese narrative text."""
    if value is None:
        return "n/d"
    if decimals == 0:
        return f"{value:,.0f}".replace(",", ".")
    return f"{value:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_pct(value: float | None) -> str:
    """Format a ratio as percentage text."""
    if value is None:
        return "n/d"
    return f"{value * 100:+.1f}%".replace(".", ",")


def _stability_label(cv: float | None) -> str:
    """Map coefficient of variation to a qualitative stability label."""
    if cv is None:
        return "indeterminada"
    if cv < CV_STABLE_THRESHOLD:
        return "estável"
    if cv < CV_MODERATE_THRESHOLD:
        return "moderada"
    return "volátil"


def _production_summary(producao_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate production statistics per municipio/cultura pair."""
    if producao_df.empty:
        empty = producao_df.copy()
        empty.attrs["pares_total"] = 0
        return empty

    frame = producao_df.copy()
    frame["quantidade_produzida"] = pd.to_numeric(frame["quantidade_produzida"], errors="coerce")
    frame["has_production"] = frame["quantidade_produzida"].fillna(0) > 0

    grouped = frame.groupby(["municipio_id", "cultura_id"], as_index=False)
    pares_total = int(grouped.ngroups)
    summary = grouped.agg(
        anos_com_dados=("has_production", "sum"),
        producao_media=("quantidade_produzida", "mean"),
        ano_min=("ano", "min"),
        ano_max=("ano", "max"),
    )
    summary = summary.loc[summary["anos_com_dados"] > 0].copy()
    summary.attrs["pares_total"] = pares_total
    return summary


def read_producao_summary(session: Session, *, estado: str = TARGET_ESTADO) -> pd.DataFrame:
    """Read production rows and return per-pair summary statistics."""
    rows = session.execute(
        select(
            ProducaoAgricola.municipio_id,
            ProducaoAgricola.cultura_id,
            ProducaoAgricola.ano,
            ProducaoAgricola.quantidade_produzida,
            Municipio.nome.label("municipio"),
            Municipio.estado,
            Cultura.slug.label("cultura_slug"),
            Cultura.nome_display.label("cultura_nome"),
        )
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .where(Municipio.estado == estado)
    ).all()
    if not rows:
        empty = pd.DataFrame()
        empty.attrs["pares_total"] = 0
        return empty

    frame = pd.DataFrame(rows)
    summary = _production_summary(frame)
    pares_total = int(summary.attrs.get("pares_total", len(summary)))
    if summary.empty:
        summary.attrs["pares_total"] = pares_total
        return summary

    context_cols = frame[
        ["municipio_id", "cultura_id", "municipio", "estado", "cultura_slug", "cultura_nome"]
    ].drop_duplicates()
    merged = summary.merge(context_cols, on=["municipio_id", "cultura_id"], how="left")
    merged.attrs["pares_total"] = pares_total
    return merged


def read_features(session: Session, *, estado: str = TARGET_ESTADO) -> pd.DataFrame:
    """Read engineered features for municipalities in the target state."""
    rows = session.execute(
        select(
            FeaturesMl.municipio_id,
            FeaturesMl.cultura_id,
            FeaturesMl.produtividade_media,
            FeaturesMl.cagr,
            FeaturesMl.volatilidade,
            FeaturesMl.cv,
            FeaturesMl.area_media,
            FeaturesMl.valor_medio,
        )
        .join(Municipio, FeaturesMl.municipio_id == Municipio.id)
        .where(Municipio.estado == estado)
    ).all()
    return pd.DataFrame(
        rows,
        columns=[
            "municipio_id",
            "cultura_id",
            "produtividade_media",
            "cagr",
            "volatilidade",
            "cv",
            "area_media",
            "valor_medio",
        ],
    )


def _latest_run_id(session: Session, table: type[Cluster] | type[Predicao]) -> uuid.UUID | None:
    """Return the run_id from the most recently inserted row."""
    run_id = session.scalar(select(table.run_id).order_by(table.id.desc()).limit(1))
    return run_id if isinstance(run_id, uuid.UUID) else None


def read_cluster_assignments(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
    run_id: Any | None = None,
) -> pd.DataFrame:
    """Read K-Means cluster names for the latest clustering run."""
    resolved_run_id = run_id or _latest_run_id(session, Cluster)
    columns = ["municipio_id", "cultura_id", "cluster_id", "cluster_nome"]
    if resolved_run_id is None:
        return pd.DataFrame(columns=columns)

    rows = session.execute(
        select(
            Cluster.municipio_id,
            Cluster.cultura_id,
            Cluster.cluster_id,
            Cluster.cluster_nome,
        )
        .join(Municipio, Cluster.municipio_id == Municipio.id)
        .where(
            Municipio.estado == estado,
            Cluster.algoritmo == CLUSTER_ALGORITHM,
            Cluster.run_id == resolved_run_id,
        )
    ).all()
    return pd.DataFrame(rows, columns=columns)


def read_forecasts(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
    ano: int = FORECAST_YEAR,
    run_id: Any | None = None,
) -> pd.DataFrame:
    """Read XGBoost production forecasts for the latest prediction run."""
    resolved_run_id = run_id or _latest_run_id(session, Predicao)
    columns = ["municipio_id", "cultura_id", "valor_previsto"]
    if resolved_run_id is None:
        return pd.DataFrame(columns=columns)

    rows = session.execute(
        select(
            Predicao.municipio_id,
            Predicao.cultura_id,
            Predicao.valor_previsto,
        )
        .join(Municipio, Predicao.municipio_id == Municipio.id)
        .where(
            Municipio.estado == estado,
            Predicao.ano == ano,
            Predicao.modelo == FORECAST_MODEL,
            Predicao.variavel == FORECAST_VARIABLE,
            Predicao.run_id == resolved_run_id,
        )
    ).all()
    return pd.DataFrame(rows, columns=columns)


def build_document_text(row: pd.Series) -> str:
    """Render one analytical paragraph in Portuguese from merged facts."""
    municipio = str(row["municipio"])
    estado = str(row["estado"])
    cultura = str(row["cultura_nome"])
    ano_inicio = int(row["ano_min"])
    ano_fim = int(row["ano_max"])
    anos_com_dados = int(row["anos_com_dados"])

    cagr = _to_float(row.get("cagr"))
    cv = _to_float(row.get("cv"))
    cluster_nome = row.get("cluster_nome")
    valor_previsto = _to_float(row.get("valor_previsto"))

    cluster_text = str(cluster_nome) if pd.notna(cluster_nome) else "não classificado"
    forecast_text = (
        f"Previsão ({FORECAST_MODEL}) para {FORECAST_YEAR}: "
        f"{_format_number(valor_previsto)} toneladas."
        if valor_previsto is not None
        else f"Previsão ({FORECAST_MODEL}) para {FORECAST_YEAR}: n/d."
    )

    produtividade = _format_number(_to_float(row.get("produtividade_media")), decimals=1)
    valor_medio = _format_number(_to_float(row.get("valor_medio")))
    return (
        f"Análise agrícola municipal — {municipio} ({estado}), cultura {cultura}. "
        f"Período analisado: {ano_inicio}–{ano_fim} ({anos_com_dados} anos com produção). "
        f"Produção média: {_format_number(_to_float(row.get('producao_media')))} toneladas. "
        f"Tendência (CAGR): {_format_pct(cagr)}. "
        f"Estabilidade: coeficiente de variação {_format_number(cv, decimals=2)} — "
        f"perfil {_stability_label(cv)}. "
        f'Agrupamento (K-Means): cluster "{cluster_text}". '
        f"{forecast_text} "
        f"Produtividade média: {produtividade} kg/ha. "
        f"Área média plantada: {_format_number(_to_float(row.get('area_media')))} ha. "
        f"Valor médio anual da produção: R$ {valor_medio} mil."
    )


def build_document_metadata(row: pd.Series) -> dict[str, Any]:
    """Build structured metadata for citations and filtering."""
    return {
        "municipio": str(row["municipio"]),
        "estado": str(row["estado"]),
        "cultura": str(row["cultura_nome"]),
        "cultura_slug": str(row["cultura_slug"]),
        "cagr": _to_float(row.get("cagr")),
        "cluster_nome": None if pd.isna(row.get("cluster_nome")) else str(row["cluster_nome"]),
        "cv": _to_float(row.get("cv")),
        "anos_com_dados": int(row["anos_com_dados"]),
        "periodo": f"{int(row['ano_min'])}-{int(row['ano_max'])}",
    }


def generate_documents(
    session: Session,
    *,
    estado: str = TARGET_ESTADO,
) -> tuple[list[GeneratedDocument], dict[str, int]]:
    """Generate analytical documents for all valid municipio/cultura pairs."""
    summary = read_producao_summary(session, estado=estado)
    pares_total = int(summary.attrs.get("pares_total", len(summary)))
    skipped = pares_total - len(summary)
    if summary.empty:
        logger.warning("No production summary rows for estado=%s", estado)
        return [], {"generated": 0, "skipped": skipped}

    features = read_features(session, estado=estado)
    clusters = read_cluster_assignments(session, estado=estado)
    forecasts = read_forecasts(session, estado=estado)

    merged = summary.merge(features, on=["municipio_id", "cultura_id"], how="left")
    merged = merged.merge(clusters, on=["municipio_id", "cultura_id"], how="left")
    merged = merged.merge(forecasts, on=["municipio_id", "cultura_id"], how="left")

    documents: list[GeneratedDocument] = []
    for _, row in merged.iterrows():
        documents.append(
            GeneratedDocument(
                municipio_id=int(row["municipio_id"]),
                cultura_id=int(row["cultura_id"]),
                conteudo=build_document_text(row),
                metadata=build_document_metadata(row),
            )
        )

    stats = {
        "generated": len(documents),
        "skipped": skipped,
    }
    logger.info(
        "Generated %d documents for estado=%s (skipped %d pairs without production)",
        stats["generated"],
        estado,
        stats["skipped"],
    )
    return documents, stats
