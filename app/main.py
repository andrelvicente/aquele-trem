"""Streamlit entry-point for the Aquele Trem dashboard."""

from __future__ import annotations

import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st

from app.home_content import defense_home

st.set_page_config(page_title="Aquele Trem", page_icon="🚂", layout="wide")

home = defense_home()

st.title(home.title)
st.caption(home.subtitle)
st.markdown(home.pitch)

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric("Municípios (MG)", f"{home.mg_municipios}")
with m2:
    st.metric("Período", home.period)
with m3:
    st.metric("Culturas", f"{home.culturas}")
with m4:
    st.metric("Registros (Sudeste)", f"{home.sudeste_registros:,}".replace(",", "."))

st.markdown(
    f"**Fonte:** {home.source_label}  \n"
    f"**Unidade do painel:** {home.unit_of_analysis}  \n"
    f"**Extrato processado:** {home.sudeste_municipios} municípios "
    f"identificados no Sudeste (MG, SP, RJ, ES); análises de agrupamento "
    f"e predição no recorte mineiro."
)

st.subheader("Telas")
demo = set(home.demo_pages)
for page in home.pages:
    badge = " · *roteiro de demo*" if page.name in demo else ""
    st.markdown(f"- **{page.name}** — {page.summary}{badge}")

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Características e resultados")
    st.markdown("**Hipóteses avaliadas**")
    for hyp in home.hypotheses:
        st.markdown(f"- {hyp}")
    st.markdown("**Arquitetura (o que importa na banca)**")
    for note in home.architecture_notes:
        st.markdown(f"- {note}")
    st.markdown("**Culturas**")
    st.markdown(", ".join(home.crop_names))

with col_right:
    st.subheader("Stack")
    for item in home.stack:
        st.markdown(f"- **{item.layer}:** {item.technologies}")

    st.subheader("Reprodução local")
    st.caption(
        "Ordem do README. Na defesa, não rode pipelines — só "
        "`docker compose up -d` e `streamlit run app/main.py` se o banco "
        "já estiver carregado."
    )
    st.code("\n".join(home.reproduction_steps), language="bash")

st.info(
    "Pré-requisitos locais: Python 3.12, Docker, PostgreSQL via "
    "`docker compose up -d`, pipelines CP1–CP6 já executados e chave LLM "
    "no `.env` apenas para o ramo documental do chat."
)
