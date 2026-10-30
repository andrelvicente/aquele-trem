"""GeoJSON helpers for MG municipality boundaries."""

from __future__ import annotations

import gzip
import json
import logging
import math
import unicodedata
from pathlib import Path
from typing import Any, cast
from urllib.error import URLError
from urllib.request import Request, urlopen

import pandas as pd
import streamlit as st

from app.constants import (
    FRAME_CACHE_TTL,
    MG_GEOJSON_PATH,
    MG_GEOJSON_URL,
    MG_LOCALIDADES_PATH,
    MG_LOCALIDADES_URL,
)

logger = logging.getLogger(__name__)


def normalize_municipio_name(name: str) -> str:
    """Normalize municipality names for joining DB rows with IBGE GeoJSON."""
    normalized = unicodedata.normalize("NFKD", name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii")
    return ascii_name.strip().upper()


def _fetch_json_url(url: str) -> Any:
    """Download and parse JSON from a URL, handling gzip responses."""
    request = Request(
        url,
        headers={"Accept": "application/json", "Accept-Encoding": "identity"},
    )
    with urlopen(request, timeout=60) as response:
        raw = response.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def _load_json_from_disk(path: Path) -> Any:
    """Load JSON payload from a local file."""
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _save_json(path: Path, payload: Any) -> None:
    """Persist JSON payload to disk for offline reuse."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle)


def _fetch_geojson_from_api() -> dict[str, Any]:
    """Download MG municipality boundaries from the IBGE API."""
    payload = _fetch_json_url(MG_GEOJSON_URL)
    if not isinstance(payload, dict):
        msg = "Unexpected GeoJSON payload from IBGE."
        raise TypeError(msg)
    return payload


def _fetch_localidades_from_api() -> list[dict[str, Any]]:
    """Download MG municipality names and IBGE codes."""
    payload = _fetch_json_url(MG_LOCALIDADES_URL)
    if not isinstance(payload, list):
        msg = "Unexpected localidades payload from IBGE."
        raise TypeError(msg)
    return payload


@st.cache_data(show_spinner="Carregando malha municipal de MG...", ttl=FRAME_CACHE_TTL)
def load_mg_geojson() -> dict[str, Any]:
    """Return MG GeoJSON, using local cache when available."""
    if MG_GEOJSON_PATH.exists():
        try:
            cached = _load_json_from_disk(MG_GEOJSON_PATH)
            if isinstance(cached, dict) and cached.get("features"):
                return cached
        except (OSError, json.JSONDecodeError):
            logger.warning("Invalid local GeoJSON cache at %s; refetching.", MG_GEOJSON_PATH)

    try:
        payload = _fetch_geojson_from_api()
        _save_json(MG_GEOJSON_PATH, payload)
        return payload
    except (URLError, TimeoutError, json.JSONDecodeError, OSError, TypeError) as exc:
        logger.exception("Failed to download MG GeoJSON")
        if MG_GEOJSON_PATH.exists():
            cached = _load_json_from_disk(MG_GEOJSON_PATH)
            if isinstance(cached, dict):
                return cached
        msg = "Não foi possível carregar a malha municipal de MG."
        raise RuntimeError(msg) from exc


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def load_mg_localidades() -> dict[str, str]:
    """Return IBGE code to municipality name mapping for MG."""
    if MG_LOCALIDADES_PATH.exists():
        try:
            cached = _load_json_from_disk(MG_LOCALIDADES_PATH)
            if isinstance(cached, dict) and cached:
                return {str(key): str(value) for key, value in cached.items()}
        except (OSError, json.JSONDecodeError):
            logger.warning("Invalid localidades cache at %s; refetching.", MG_LOCALIDADES_PATH)

    try:
        rows = _fetch_localidades_from_api()
        mapping = {str(row["id"]): str(row["nome"]) for row in rows}
        _save_json(MG_LOCALIDADES_PATH, mapping)
        return mapping
    except (URLError, TimeoutError, json.JSONDecodeError, OSError, TypeError, KeyError) as exc:
        logger.exception("Failed to download MG localidades")
        if MG_LOCALIDADES_PATH.exists():
            cached = _load_json_from_disk(MG_LOCALIDADES_PATH)
            return {str(key): str(value) for key, value in cached.items()}
        msg = "Não foi possível carregar os nomes dos municípios de MG."
        raise RuntimeError(msg) from exc


def _feature_codarea(feature: dict[str, Any]) -> str:
    """Extract IBGE municipality code from a GeoJSON feature."""
    properties = feature.get("properties") or {}
    codarea = properties.get("codarea")
    return str(codarea) if codarea is not None else ""


def join_clusters_to_geojson(
    geojson: dict[str, Any],
    clusters: pd.DataFrame,
    *,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Attach cluster metadata to GeoJSON features by municipality name."""
    if clusters.empty:
        return geojson

    lookup = {
        normalize_municipio_name(str(row.municipio)): row
        for row in clusters.itertuples(index=False)
    }
    enriched_features: list[dict[str, Any]] = []

    for feature in geojson.get("features", []):
        codarea = _feature_codarea(feature)
        name = codarea_to_name.get(codarea, "")
        normalized = normalize_municipio_name(name) if name else ""
        match = lookup.get(normalized)
        properties = dict(feature.get("properties") or {})
        properties["nome"] = name or properties.get("nome", "")
        if match is not None:
            properties.update(
                {
                    "municipio": match.municipio,
                    "cluster_id": int(cast(int, match.cluster_id)),
                    "cluster_nome": match.cluster_nome or f"Cluster {match.cluster_id}",
                    "algoritmo": match.algoritmo,
                }
            )
        else:
            properties.update(
                {
                    "municipio": name or codarea,
                    "cluster_id": None,
                    "cluster_nome": "Sem cluster",
                    "algoritmo": None,
                }
            )
        enriched_features.append({**feature, "properties": properties})

    return {**geojson, "features": enriched_features}


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def cached_cluster_geojson(
    cultura_slug: str,
    algoritmo: str,
    run_id: str,
    geojson: dict[str, Any],
    clusters: pd.DataFrame,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Cache the enriched mesh for one crop, algorithm and clustering run."""
    del cultura_slug, algoritmo, run_id
    return join_clusters_to_geojson(geojson, clusters, codarea_to_name=codarea_to_name)


def _valor_ou_nulo(value: object) -> float | None:
    """Return a finite float, or None when the measure is missing."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    numeric = float(value)
    if math.isnan(numeric):
        return None
    return numeric


def format_valor_mapa(value: float | None) -> str:
    """Format a map value in Brazilian notation, or the missing-data label."""
    if value is None:
        return "Sem dado"
    formatted = f"{value:,.2f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def join_valores_to_geojson(
    geojson: dict[str, Any],
    valores: pd.DataFrame,
    *,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Attach one production value to each municipality polygon."""
    lookup: dict[str, object] = {}
    if not valores.empty:
        lookup = {
            normalize_municipio_name(str(row.municipio)): row.valor
            for row in valores.itertuples(index=False)
        }

    enriched_features: list[dict[str, Any]] = []
    for feature in geojson.get("features", []):
        codarea = _feature_codarea(feature)
        name = codarea_to_name.get(codarea, "")
        normalized = normalize_municipio_name(name) if name else ""
        valor = _valor_ou_nulo(lookup.get(normalized)) if normalized in lookup else None
        properties = dict(feature.get("properties") or {})
        properties["nome"] = name or properties.get("nome", "")
        properties["municipio"] = name or codarea
        properties["valor"] = valor
        properties["valor_exibicao"] = format_valor_mapa(valor)
        enriched_features.append({**feature, "properties": properties})

    return {**geojson, "features": enriched_features}


def choropleth_breaks(values: pd.Series) -> list[float]:
    """Return color thresholds, using quantiles when a few municipalities dominate."""
    clean = pd.to_numeric(values, errors="coerce").dropna()
    if clean.empty:
        return [0.0, 1.0]
    minimum = float(clean.min())
    maximum = float(clean.max())
    if minimum == maximum:
        return [minimum, maximum]
    median = float(clean.median())
    skewed = median <= 0 or maximum / median >= 10
    if not skewed:
        return [minimum, maximum]
    quantiles = [float(item) for item in clean.quantile([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])]
    breaks = sorted(set(quantiles))
    if len(breaks) < 2:
        return [minimum, maximum]
    return breaks


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def cached_valor_geojson(
    cultura_slug: str,
    variavel: str,
    ano: str,
    geojson: dict[str, Any],
    valores: pd.DataFrame,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Cache the enriched mesh for one crop, measure and period."""
    del cultura_slug, variavel, ano
    return join_valores_to_geojson(geojson, valores, codarea_to_name=codarea_to_name)


def join_predominante_to_geojson(
    geojson: dict[str, Any],
    predominante: pd.DataFrame,
    *,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Attach the leading crop of each municipality to the MG mesh."""
    lookup: dict[str, Any] = {}
    if not predominante.empty:
        lookup = {
            normalize_municipio_name(str(row.municipio)): row
            for row in predominante.itertuples(index=False)
        }

    enriched_features: list[dict[str, Any]] = []
    for feature in geojson.get("features", []):
        codarea = _feature_codarea(feature)
        name = codarea_to_name.get(codarea, "")
        normalized = normalize_municipio_name(name) if name else ""
        match = lookup.get(normalized)
        valor = _valor_ou_nulo(match.valor) if match is not None else None
        cultura = str(match.cultura) if match is not None and valor is not None else None
        cultura_slug = str(match.cultura_slug) if match is not None and valor is not None else None
        properties = dict(feature.get("properties") or {})
        properties["nome"] = name or properties.get("nome", "")
        properties["municipio"] = name or codarea
        properties["cultura"] = cultura
        properties["cultura_slug"] = cultura_slug
        properties["cultura_exibicao"] = cultura or "Sem dado"
        properties["valor"] = valor
        properties["valor_exibicao"] = format_valor_mapa(valor)
        enriched_features.append({**feature, "properties": properties})

    return {**geojson, "features": enriched_features}


@st.cache_data(show_spinner=False, ttl=FRAME_CACHE_TTL)
def cached_predominante_geojson(
    variavel: str,
    ano: str,
    geojson: dict[str, Any],
    predominante: pd.DataFrame,
    codarea_to_name: dict[str, str],
) -> dict[str, Any]:
    """Cache the enriched mesh for one measure and period of the predominant map."""
    del variavel, ano
    return join_predominante_to_geojson(
        geojson,
        predominante,
        codarea_to_name=codarea_to_name,
    )
