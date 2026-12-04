"""Municipal analysis page: historical series and predictions."""

from __future__ import annotations

import pandas as pd
import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import plotly.graph_objects as go
import streamlit as st

from app.constants import (
    FRAME_CACHE_TTL,
    MODEL_LABELS,
    PRODUCAO_VARIABLES,
    TARGET_VARIABLE,
    TRAIN_CUTOFF_YEAR,
)
from app.database import get_cached_engine
from app.queries.clusters import get_culturas
from app.queries.municipios import get_municipios_mg
from app.queries.predicoes import get_modelos_disponiveis, get_predicoes
from app.queries.producao import get_serie_historica
from db.session import get_session

st.set_page_config(page_title="Análise Municipal — Aquele Trem", layout="wide")
st.title("Análise Municipal")
st.caption("Série histórica de produção e comparação com previsões dos modelos.")


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_municipios() -> list[tuple[int, str]]:
    with get_session(get_cached_engine()) as session:
        return get_municipios_mg(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_culturas() -> list[tuple[int, str, str]]:
    with get_session(get_cached_engine()) as session:
        return get_culturas(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_historico(municipio_id: int, cultura_id: int, variavel: str) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_serie_historica(
            session,
            municipio_id=municipio_id,
            cultura_id=cultura_id,
            variavel=variavel,
        )


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_modelos(municipio_id: int, cultura_id: int, variavel: str) -> list[str]:
    with get_session(get_cached_engine()) as session:
        return get_modelos_disponiveis(
            session,
            municipio_id=municipio_id,
            cultura_id=cultura_id,
            variavel=variavel,
        )


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_predicoes(
    municipio_id: int,
    cultura_id: int,
    modelo: str,
    variavel: str,
) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_predicoes(
            session,
            municipio_id=municipio_id,
            cultura_id=cultura_id,
            modelo=modelo,
            variavel=variavel,
        )


def _build_timeseries_figure(
    historico: pd.DataFrame,
    predicoes: pd.DataFrame,
    *,
    variavel_label: str,
    modelo_label: str,
) -> go.Figure:
    """Build Plotly figure with historical and predicted traces."""
    figure = go.Figure()

    historico_plot = historico.dropna(subset=["valor"])
    if not historico_plot.empty:
        figure.add_trace(
            go.Scatter(
                x=historico_plot["ano"],
                y=historico_plot["valor"],
                mode="lines+markers",
                name="Histórico (PAM)",
                line={"color": "#1f77b4", "width": 2},
            )
        )

    if not predicoes.empty:
        real_plot = predicoes.dropna(subset=["valor_real"])
        if not real_plot.empty:
            figure.add_trace(
                go.Scatter(
                    x=real_plot["ano"],
                    y=real_plot["valor_real"],
                    mode="lines+markers",
                    name="Real (teste)",
                    line={"color": "#2ca02c", "width": 2, "dash": "dot"},
                )
            )
        previsto_plot = predicoes.dropna(subset=["valor_previsto"])
        if not previsto_plot.empty:
            figure.add_trace(
                go.Scatter(
                    x=previsto_plot["ano"],
                    y=previsto_plot["valor_previsto"],
                    mode="lines+markers",
                    name=f"Previsto ({modelo_label})",
                    line={"color": "#d62728", "width": 2, "dash": "dash"},
                )
            )

    figure.add_vline(
        x=TRAIN_CUTOFF_YEAR + 0.5,
        line_dash="dash",
        line_color="#888888",
        annotation_text=f"Início do teste ({TRAIN_CUTOFF_YEAR + 1})",
        annotation_position="top",
    )
    figure.update_layout(
        title=f"{variavel_label}",
        xaxis_title="Ano",
        yaxis_title=variavel_label,
        hovermode="x unified",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        height=520,
    )
    return figure


municipios = _load_municipios()
culturas = _load_culturas()
if not municipios or not culturas:
    st.warning("Dados insuficientes. Execute os pipelines CP1–CP5 antes de usar esta tela.")
    st.stop()

municipio_labels = {municipio_id: nome for municipio_id, nome in municipios}
cultura_labels = {cultura_id: display for cultura_id, _, display in culturas}

with st.sidebar:
    st.header("Filtros")
    municipio_id = st.selectbox(
        "Município",
        options=[item[0] for item in municipios],
        format_func=lambda value: municipio_labels[value],
    )
    cultura_id = st.selectbox(
        "Cultura",
        options=[item[0] for item in culturas],
        format_func=lambda value: cultura_labels[value],
    )
    variavel = st.selectbox(
        "Variável",
        options=list(PRODUCAO_VARIABLES),
        index=list(PRODUCAO_VARIABLES).index(TARGET_VARIABLE),
        format_func=lambda value: PRODUCAO_VARIABLES[value],
    )
    modelos = _load_modelos(municipio_id, cultura_id, variavel)
    if not modelos:
        st.warning("Nenhuma previsão disponível para a combinação selecionada.")
        st.stop()
    modelo = st.selectbox(
        "Modelo de predição",
        options=modelos,
        format_func=lambda value: MODEL_LABELS.get(value, value),
    )

historico = _load_historico(municipio_id, cultura_id, variavel)
predicoes = _load_predicoes(municipio_id, cultura_id, modelo, variavel)

if historico.empty and predicoes.empty:
    st.warning("Não há dados históricos ou previsões para os filtros selecionados.")
    st.stop()

st.subheader(f"{municipio_labels[municipio_id]} — {cultura_labels[cultura_id]}")
figure = _build_timeseries_figure(
    historico,
    predicoes,
    variavel_label=PRODUCAO_VARIABLES[variavel],
    modelo_label=MODEL_LABELS.get(modelo, modelo),
)
st.plotly_chart(figure, use_container_width=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Anos históricos", int(historico["ano"].nunique()) if not historico.empty else 0)
with col2:
    st.metric("Anos previstos", int(predicoes["ano"].nunique()) if not predicoes.empty else 0)
with col3:
    st.metric("Treino até", TRAIN_CUTOFF_YEAR)

with st.expander("Dados brutos"):
    tab_hist, tab_pred = st.tabs(["Histórico", "Previsões"])
    with tab_hist:
        st.dataframe(historico, use_container_width=True, hide_index=True)
    with tab_pred:
        st.dataframe(predicoes, use_container_width=True, hide_index=True)
