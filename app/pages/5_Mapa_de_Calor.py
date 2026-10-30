"""Heat map page: MG municipalities colored by a production measure."""

from __future__ import annotations

import logging
from typing import Any

import branca.colormap as cm
import folium
import pandas as pd
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from streamlit_folium import st_folium

from app.constants import FRAME_CACHE_TTL, PRODUCAO_VARIABLES
from app.database import get_cached_engine
from app.geo import (
    cached_valor_geojson,
    choropleth_breaks,
    format_valor_mapa,
    load_mg_geojson,
    load_mg_localidades,
)
from app.queries.clusters import get_culturas
from app.queries.producao import get_anos_disponiveis, get_producao_mapa
from db.session import get_session
from etl.constants import YEAR_MAX, YEAR_MIN

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Mapa de Calor — Aquele Trem", layout="wide")
st.title("Mapa de Calor")
st.caption("Municípios de Minas Gerais coloridos por uma medida da produção agrícola.")

_PERIODO_TODOS = "todos"
_FALHA_MAPA = "Não foi possível carregar o mapa de calor."
_FALHA_MALHA = "Não foi possível carregar a malha municipal de MG."
_MEDIDAS_SOMADAS = frozenset(
    {
        "quantidade_produzida",
        "area_plantada",
        "area_colhida",
        "valor_producao",
    }
)
_HEAT_COLORS = ("#ffffb2", "#fecc5c", "#fd8d3c", "#f03b20", "#bd0026")


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_culturas() -> list[tuple[int, str, str]]:
    with get_session(get_cached_engine()) as session:
        return get_culturas(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_anos(cultura_slug: str) -> list[int]:
    with get_session(get_cached_engine()) as session:
        return get_anos_disponiveis(session, cultura_slug=cultura_slug)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_mapa(cultura_slug: str, variavel: str, ano: int | None) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_producao_mapa(
            session,
            cultura_slug=cultura_slug,
            variavel=variavel,
            ano=ano,
        )


def _rotulo_periodo(periodo: str) -> str:
    """Label the full series or a single year in the period dropdown."""
    if periodo == _PERIODO_TODOS:
        return f"Toda a base histórica ({YEAR_MIN}–{YEAR_MAX})"
    return periodo


def _heat_colors(n_bins: int) -> list[str]:
    """Pick evenly spaced colors from the yellow-red ramp."""
    if n_bins <= 1:
        return [_HEAT_COLORS[-1]]
    last = len(_HEAT_COLORS) - 1
    indexes = [round(i * last / (n_bins - 1)) for i in range(n_bins)]
    return [_HEAT_COLORS[index] for index in indexes]


def _falha(mensagem: str) -> None:
    """Log the active exception and stop the page on a fixed sentence."""
    logger.exception("Heat map failed")
    st.error(mensagem)
    st.stop()


def _build_valor_map(
    enriched_geojson: dict[str, Any],
    *,
    caption: str,
    breaks: list[float],
) -> folium.Map:
    """Build a choropleth of municipality values, with missing areas in gray."""
    mg_map = folium.Map(location=[-18.5, -44.5], zoom_start=6, tiles="OpenStreetMap")
    span = len(breaks) >= 2 and breaks[0] < breaks[-1]
    colormap: cm.LinearColormap | cm.StepColormap | None
    if not span:
        colormap = None
    elif len(breaks) == 2:
        colormap = cm.LinearColormap(
            list(_HEAT_COLORS),
            vmin=breaks[0],
            vmax=breaks[-1],
            caption=caption,
        )
    else:
        colormap = cm.StepColormap(
            _heat_colors(len(breaks) - 1),
            index=breaks,
            vmin=breaks[0],
            vmax=breaks[-1],
            caption=caption,
        )

    def style_function(feature: dict[str, Any]) -> dict[str, Any]:
        properties = feature.get("properties") or {}
        valor = properties.get("valor")
        if valor is None:
            return {
                "fillColor": "#cccccc",
                "color": "#666666",
                "weight": 0.5,
                "fillOpacity": 0.35,
            }
        fill = _HEAT_COLORS[-1] if colormap is None else colormap(float(valor))
        return {"fillColor": fill, "color": "#444444", "weight": 0.4, "fillOpacity": 0.75}

    folium.GeoJson(
        enriched_geojson,
        style_function=style_function,
        tooltip=folium.GeoJsonTooltip(
            fields=["municipio", "valor_exibicao"],
            aliases=["Município", caption],
            localize=True,
        ),
    ).add_to(mg_map)
    if colormap is not None:
        colormap.add_to(mg_map)
    return mg_map


try:
    culturas = _load_culturas()
except SQLAlchemyError:
    _falha(_FALHA_MAPA)

if not culturas:
    st.warning("Nenhuma cultura encontrada. Execute os pipelines CP1–CP4 antes de usar o mapa.")
    st.stop()

cultura_labels = {slug: display for _, slug, display in culturas}
cultura_slugs = [slug for _, slug, _ in culturas]
medida_padrao = list(PRODUCAO_VARIABLES).index("quantidade_produzida")

with st.sidebar:
    st.header("Filtros")
    cultura_slug = st.selectbox(
        "Cultura",
        options=cultura_slugs,
        format_func=lambda slug: cultura_labels[slug],
    )
    variavel = st.selectbox(
        "Medida",
        options=list(PRODUCAO_VARIABLES),
        index=medida_padrao,
        format_func=lambda key: PRODUCAO_VARIABLES[key],
    )
    try:
        anos = _load_anos(cultura_slug)
    except SQLAlchemyError:
        _falha(_FALHA_MAPA)
    periodo = st.selectbox(
        "Período",
        options=[_PERIODO_TODOS, *[str(ano) for ano in anos]],
        format_func=_rotulo_periodo,
    )

ano: int | None = None if periodo == _PERIODO_TODOS else int(periodo)
rotulo_medida = PRODUCAO_VARIABLES[variavel]

try:
    valores = _load_mapa(cultura_slug, variavel, ano)
except SQLAlchemyError:
    _falha(_FALHA_MAPA)

try:
    geojson = load_mg_geojson()
    codarea_to_name = load_mg_localidades()
except RuntimeError:
    _falha(_FALHA_MALHA)

com_dado = int(valores["valor"].notna().sum()) if not valores.empty else 0
breaks = choropleth_breaks(valores["valor"]) if com_dado else [0.0, 0.0]
enriched = cached_valor_geojson(
    cultura_slug,
    variavel,
    _PERIODO_TODOS if ano is None else str(ano),
    geojson,
    valores,
    codarea_to_name,
)

metricas = st.columns(2)
with metricas[0]:
    st.metric("Municípios com dado", com_dado)
if variavel in _MEDIDAS_SOMADAS and com_dado:
    with metricas[1]:
        st.metric("Total em Minas Gerais", format_valor_mapa(float(valores["valor"].sum())))

if variavel == "rendimento_medio" and ano is None:
    st.caption("Rendimento do período, em kg/ha: produção total dividida pela área colhida total.")

if com_dado == 0:
    st.warning("Nenhum município com dado para os filtros selecionados.")

st_folium(
    _build_valor_map(enriched, caption=rotulo_medida, breaks=breaks),
    use_container_width=True,
    returned_objects=[],
)

with st.expander("Dados do mapa"):
    tabela = valores.rename(columns={"municipio": "Município", "valor": rotulo_medida})
    st.dataframe(tabela, width="stretch", hide_index=True)
