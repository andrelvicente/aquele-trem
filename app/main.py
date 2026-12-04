"""Streamlit entry-point for the Aquele Trem dashboard."""

from __future__ import annotations

import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st

from etl.constants import YEAR_MAX, YEAR_MIN

st.set_page_config(page_title="Aquele Trem", page_icon="🚂", layout="wide")

st.title("Aquele Trem")
st.caption("Análise agrícola municipal de Minas Gerais — clustering, predição e RAG.")

st.markdown(
    """
    Bem-vindo ao dashboard da plataforma **Aquele Trem**. Use o menu lateral para navegar
    entre as telas:

    - **Dashboard** — mapa de MG colorido por cluster agrícola
    - **Análise Municipal** — série histórica e previsões por município
    - **Clusters** — tabela detalhada de agrupamentos e features
    - **Chat RAG** — perguntas em linguagem natural sobre os dados
    - **Mapa de Calor** — cultura predominante de cada município, ou uma cultura e medida
    """
)

st.info(
    "Requisitos: PostgreSQL em execução (`docker compose up -d`) e pipelines CP1–CP6 "
    "executados previamente."
)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Região analítica", "Minas Gerais")
with col2:
    st.metric("Período", f"{YEAR_MIN}–{YEAR_MAX}")
with col3:
    st.metric("Culturas", "6")
