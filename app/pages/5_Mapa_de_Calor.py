"""Heat map page: MG municipalities colored by a production measure."""

from __future__ import annotations

import logging
from typing import Any

import branca.colormap as cm
import folium
import pandas as pd
import path_setup  # noqa: F401 — repo root on sys.path (Streamlit Cloud)
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from streamlit_folium import st_folium

from app.constants import FRAME_CACHE_TTL, PRODUCAO_VARIABLES
from app.database import get_cached_engine
from app.geo import (
    cached_predominante_geojson,
    cached_valor_geojson,
    choropleth_breaks,
    format_valor_mapa,
    load_mg_geojson,
    load_mg_localidades,
)
from app.queries.clusters import get_culturas
from app.queries.producao import (
    get_anos_disponiveis,
    get_anos_predominante,
    get_cultura_predominante,
    get_producao_mapa,
)
from db.session import get_session
from etl.constants import YEAR_MAX, YEAR_MIN

logger = logging.getLogger(__name__)

st.set_page_config(page_title="Mapa de Calor — Aquele Trem", layout="wide")
st.title("Mapa de Calor")

_PERIODO_TODOS = "todos"
_VISAO_PREDOMINANTE = "predominante"
_VISAO_UMA = "uma"
_VISAO_LABELS = {
    _VISAO_PREDOMINANTE: "Cultura predominante",
    _VISAO_UMA: "Uma cultura",
}
_CORES_CULTURA = {
    "soja": "#2ca02c",
    "milho": "#ffbf00",
    "cana_de_acucar": "#ff7f0e",
    "cafe_arabica": "#8c564b",
    "cafe_canephora": "#9467bd",
}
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
@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_anos_predominante() -> list[int]:
    with get_session(get_cached_engine()) as session:
        return get_anos_predominante(session)


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def _load_predominante(variavel: str, ano: int | None) -> pd.DataFrame:
    with get_session(get_cached_engine()) as session:
        return get_cultura_predominante(session, variavel=variavel, ano=ano)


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


def _build_predominante_map(enriched_geojson: dict[str, Any]) -> folium.Map:
    """Color each municipality by its leading crop."""
    mg_map = folium.Map(location=[-18.5, -44.5], zoom_start=6, tiles="OpenStreetMap")

    def style_function(feature: dict[str, Any]) -> dict[str, Any]:
        properties = feature.get("properties") or {}
        slug = properties.get("cultura_slug")
        if not slug:
            return {
                "fillColor": "#cccccc",
                "color": "#666666",
                "weight": 0.5,
                "fillOpacity": 0.35,
            }
        fill = _CORES_CULTURA.get(str(slug), "#7f7f7f")
        return {"fillColor": fill, "color": "#444444", "weight": 0.4, "fillOpacity": 0.75}

    folium.GeoJson(
        enriched_geojson,
        style_function=style_function,
        tooltip=folium.GeoJsonTooltip(
            fields=["municipio", "cultura_exibicao", "valor_exibicao"],
            aliases=["Município", "Cultura", "Valor"],
            localize=True,
        ),
    ).add_to(mg_map)
    return mg_map


def _contagem_predominante(
    predominante: pd.DataFrame,
    cultura_labels: dict[str, str],
) -> list[tuple[str, str, int]]:
    """Return (slug, label, municipality count) for every competing crop."""
    counts = (
        predominante["cultura_slug"].value_counts()
        if not predominante.empty
        else pd.Series(dtype="int64")
    )
    entries = [
        (slug, cultura_labels.get(slug, slug), int(counts.get(slug, 0))) for slug in _CORES_CULTURA
    ]
    return sorted(entries, key=lambda item: item[1])


try:
    culturas = _load_culturas()
except SQLAlchemyError:
    _falha(_FALHA_MAPA)

if not culturas:
    st.warning("Nenhuma cultura encontrada. Execute os pipelines CP1–CP4 antes de usar o mapa.")
    st.stop()

cultura_labels = {slug: display for _, slug, display in culturas}
cultura_slugs = [slug for _, slug, _ in culturas]
medida_uma = list(PRODUCAO_VARIABLES).index("quantidade_produzida")
medida_predominante = list(PRODUCAO_VARIABLES).index("valor_producao")

with st.sidebar:
    st.header("Filtros")
    visao = st.selectbox(
        "Visão",
        options=[_VISAO_PREDOMINANTE, _VISAO_UMA],
        format_func=lambda item: _VISAO_LABELS[item],
    )
    cultura_slug = ""
    if visao == _VISAO_UMA:
        cultura_slug = st.selectbox(
            "Cultura",
            options=cultura_slugs,
            format_func=lambda slug: cultura_labels[slug],
        )
    variavel = st.selectbox(
        "Medida",
        options=list(PRODUCAO_VARIABLES),
        index=medida_predominante if visao == _VISAO_PREDOMINANTE else medida_uma,
        format_func=lambda key: PRODUCAO_VARIABLES[key],
        key=f"medida-{visao}",
    )
    try:
        if visao == _VISAO_PREDOMINANTE:
            anos = _load_anos_predominante()
        else:
            anos = _load_anos(cultura_slug)
    except SQLAlchemyError:
        _falha(_FALHA_MAPA)
    periodo = st.selectbox(
        "Período",
        options=[_PERIODO_TODOS, *[str(ano) for ano in anos]],
        format_func=_rotulo_periodo,
        key=f"periodo-{visao}",
    )

ano: int | None = None if periodo == _PERIODO_TODOS else int(periodo)
rotulo_medida = PRODUCAO_VARIABLES[variavel]
periodo_chave = _PERIODO_TODOS if ano is None else str(ano)
if visao == _VISAO_PREDOMINANTE:
    st.caption("Municípios de Minas Gerais coloridos pela cultura de maior valor.")
else:
    st.caption("Municípios de Minas Gerais coloridos por uma medida da produção agrícola.")

try:
    geojson = load_mg_geojson()
    codarea_to_name = load_mg_localidades()
except RuntimeError:
    _falha(_FALHA_MALHA)

if visao == _VISAO_PREDOMINANTE:
    try:
        predominante = _load_predominante(variavel, ano)
    except SQLAlchemyError:
        _falha(_FALHA_MAPA)
    com_dado = int(predominante["cultura_slug"].notna().sum()) if not predominante.empty else 0
    enriched = cached_predominante_geojson(
        variavel,
        periodo_chave,
        geojson,
        predominante,
        codarea_to_name,
    )
    st.metric("Municípios com cultura predominante", com_dado)
    if variavel == "rendimento_medio" and ano is None:
        st.caption("Rendimento do período, em kg/ha: produção total dividida pela área colhida.")
    if com_dado == 0:
        st.warning("Nenhum município com dado para os filtros selecionados.")
    st_folium(
        _build_predominante_map(enriched),
        use_container_width=True,
        returned_objects=[],
    )
    legenda = _contagem_predominante(predominante, cultura_labels)
    colunas = st.columns(len(legenda))
    for index, (slug, label, total) in enumerate(legenda):
        cor = _CORES_CULTURA[slug]
        with colunas[index]:
            st.markdown(
                f"<span style='color:{cor};font-size:1.2em;'>&#9632;</span> {label} — {total}",
                unsafe_allow_html=True,
            )
    with st.expander("Dados do mapa"):
        tabela = predominante.rename(
            columns={"municipio": "Município", "cultura": "Cultura", "valor": rotulo_medida}
        ).drop(columns=["cultura_slug"])
        st.dataframe(tabela, width="stretch", hide_index=True)
else:
    try:
        valores = _load_mapa(cultura_slug, variavel, ano)
    except SQLAlchemyError:
        _falha(_FALHA_MAPA)
    com_dado = int(valores["valor"].notna().sum()) if not valores.empty else 0
    breaks = choropleth_breaks(valores["valor"]) if com_dado else [0.0, 0.0]
    enriched = cached_valor_geojson(
        cultura_slug,
        variavel,
        periodo_chave,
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
        st.caption(
            "Rendimento do período, em kg/ha: produção total dividida pela área colhida total."
        )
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
