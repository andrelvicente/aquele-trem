"""Plotly visualizations for CP5 prediction results."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ml.prediction.model import FitResult

logger = logging.getLogger(__name__)

_TOP_MUNICIPIOS = 3


def save_scatter_plot(
    result: FitResult,
    *,
    cultura_slug: str,
    output_path: Path,
) -> Path | None:
    """Save y_true vs y_pred scatter for one model/cultura."""
    if len(result.y_true) == 0:
        return None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(
        {
            "y_true": result.y_true,
            "y_pred": result.y_pred,
        }
    )
    max_val = float(max(frame["y_true"].max(), frame["y_pred"].max()))
    fig = px.scatter(
        frame,
        x="y_true",
        y="y_pred",
        opacity=0.4,
        title=f"{cultura_slug} — {result.modelo}: real vs previsto",
        labels={"y_true": "Produção real", "y_pred": "Produção prevista"},
    )
    fig.add_trace(
        go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode="lines",
            line={"dash": "dash", "color": "gray"},
            name="y = x",
            showlegend=True,
        )
    )
    fig.write_html(str(output_path), include_plotlyjs="cdn")
    return output_path


def save_timeseries_plot(
    result: FitResult,
    *,
    cultura_slug: str,
    output_path: Path,
    top_n: int = _TOP_MUNICIPIOS,
) -> Path | None:
    """Save time series of y_true vs y_pred for top municipalities by mean production."""
    if len(result.y_true) == 0:
        return None

    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame(
        {
            "municipio_id": result.municipio_ids,
            "ano": result.anos,
            "y_true": result.y_true,
            "y_pred": result.y_pred,
        }
    )
    mun_means = frame.groupby("municipio_id")["y_true"].mean().sort_values(ascending=False)
    top_muns = mun_means.head(top_n).index.tolist()
    subset = frame.loc[frame["municipio_id"].isin(top_muns)].copy()
    subset["municipio_id"] = subset["municipio_id"].astype(str)

    fig = make_subplots(
        rows=len(top_muns),
        cols=1,
        shared_xaxes=True,
        subplot_titles=[f"Município {mid}" for mid in top_muns],
        vertical_spacing=0.06,
    )

    for row_idx, municipio_id in enumerate(top_muns, start=1):
        series = subset.loc[subset["municipio_id"] == str(municipio_id)].sort_values("ano")
        fig.add_trace(
            go.Scatter(
                x=series["ano"],
                y=series["y_true"],
                mode="lines+markers",
                name="Real",
                legendgroup="real",
                showlegend=row_idx == 1,
                line={"color": "#1f77b4"},
            ),
            row=row_idx,
            col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=series["ano"],
                y=series["y_pred"],
                mode="lines+markers",
                name="Previsto",
                legendgroup="pred",
                showlegend=row_idx == 1,
                line={"color": "#ff7f0e", "dash": "dash"},
            ),
            row=row_idx,
            col=1,
        )

    fig.update_layout(
        title=f"{cultura_slug} — {result.modelo}: séries temporais (top {top_n} municípios)",
        height=280 * len(top_muns),
    )
    fig.update_xaxes(title_text="Ano", row=len(top_muns), col=1)
    fig.write_html(str(output_path), include_plotlyjs="cdn")
    return output_path


def save_cultura_plots(
    result: FitResult,
    *,
    cultura_slug: str,
    output_dir: Path,
) -> list[str]:
    """Save scatter and timeseries HTML plots for one cultura/model."""
    if len(result.y_true) == 0:
        return []

    paths: list[str] = []
    scatter_path = save_scatter_plot(
        result,
        cultura_slug=cultura_slug,
        output_path=output_dir / f"{cultura_slug}_{result.modelo}_scatter.html",
    )
    if scatter_path is not None:
        paths.append(str(scatter_path))

    series_path = save_timeseries_plot(
        result,
        cultura_slug=cultura_slug,
        output_path=output_dir / f"{cultura_slug}_{result.modelo}_timeseries.html",
    )
    if series_path is not None:
        paths.append(str(series_path))

    logger.info("Saved %d plots for cultura=%s model=%s", len(paths), cultura_slug, result.modelo)
    return paths
