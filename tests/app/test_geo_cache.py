"""Enriched GeoJSON cache expires and is keyed by the clustering run."""

from __future__ import annotations

import inspect

import pandas as pd

from app.constants import FRAME_CACHE_TTL
from app.geo import (
    cached_cluster_geojson,
    cached_predominante_geojson,
    cached_valor_geojson,
    choropleth_breaks,
    join_predominante_to_geojson,
    join_valores_to_geojson,
    load_mg_geojson,
)


def test_cluster_geojson_cache_expires_and_names_the_run() -> None:
    assert getattr(cached_cluster_geojson._info, "ttl") == FRAME_CACHE_TTL
    assert getattr(load_mg_geojson._info, "ttl") == FRAME_CACHE_TTL
    parameters = list(inspect.signature(cached_cluster_geojson).parameters)
    assert parameters[:3] == ["cultura_slug", "algoritmo", "run_id"]

    geojson = {"type": "FeatureCollection", "features": []}
    clusters = pd.DataFrame(columns=["municipio", "cluster_id", "cluster_nome", "algoritmo"])
    enriched = cached_cluster_geojson("soja", "kmeans", "run-a", geojson, clusters, {})
    assert enriched["features"] == []


def test_valor_geojson_cache_expires_and_names_the_period() -> None:
    assert getattr(cached_valor_geojson._info, "ttl") == FRAME_CACHE_TTL
    parameters = list(inspect.signature(cached_valor_geojson).parameters)
    assert parameters[:3] == ["cultura_slug", "variavel", "ano"]


def test_join_leaves_missing_municipality_null() -> None:
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"codarea": "3100104"}, "geometry": None},
            {"type": "Feature", "properties": {"codarea": "3100203"}, "geometry": None},
        ],
    }
    valores = pd.DataFrame(
        {"municipio": ["Abadia dos Dourados", "Abaeté"], "valor": [10.5, float("nan")]}
    )
    codarea_to_name = {"3100104": "Abadia dos Dourados", "3100203": "Abaeté"}

    enriched = join_valores_to_geojson(geojson, valores, codarea_to_name=codarea_to_name)
    by_code = {
        feature["properties"]["codarea"]: feature["properties"] for feature in enriched["features"]
    }

    assert by_code["3100104"]["valor"] == 10.5
    assert by_code["3100104"]["valor_exibicao"] == "10,50"
    assert by_code["3100203"]["valor"] is None
    assert by_code["3100203"]["valor_exibicao"] == "Sem dado"

    cached = cached_valor_geojson(
        "soja",
        "quantidade_produzida",
        "todos",
        geojson,
        valores,
        codarea_to_name,
    )
    assert cached["features"][1]["properties"]["valor"] is None


def test_choropleth_uses_quantiles_when_a_few_municipalities_dominate() -> None:
    even = choropleth_breaks(pd.Series([1, 2, 3, 4, 5]))
    skewed = choropleth_breaks(pd.Series([1, 1, 1, 1, 100]))

    assert even == [1.0, 5.0]
    assert skewed[0] == 1.0
    assert skewed[-1] == 100.0
    assert len(skewed) > 2


def test_predominant_geojson_cache_names_the_period_and_leaves_a_gap_null() -> None:
    assert getattr(cached_predominante_geojson._info, "ttl") == FRAME_CACHE_TTL
    parameters = list(inspect.signature(cached_predominante_geojson).parameters)
    assert parameters[:2] == ["variavel", "ano"]

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"codarea": "3100104"}, "geometry": None},
            {"type": "Feature", "properties": {"codarea": "3100203"}, "geometry": None},
        ],
    }
    predominante = pd.DataFrame(
        {
            "municipio": ["Abadia dos Dourados"],
            "cultura_slug": ["soja"],
            "cultura": ["Soja (em grão)"],
            "valor": [10.5],
        }
    )
    codarea_to_name = {"3100104": "Abadia dos Dourados", "3100203": "Abaeté"}

    enriched = join_predominante_to_geojson(
        geojson,
        predominante,
        codarea_to_name=codarea_to_name,
    )
    by_code = {
        feature["properties"]["codarea"]: feature["properties"] for feature in enriched["features"]
    }
    assert by_code["3100104"]["cultura_slug"] == "soja"
    assert by_code["3100104"]["cultura"] == "Soja (em grão)"
    assert by_code["3100104"]["valor"] == 10.5
    assert by_code["3100203"]["cultura"] is None
    assert by_code["3100203"]["cultura_slug"] is None
    assert by_code["3100203"]["valor_exibicao"] == "Sem dado"

    cached = cached_predominante_geojson(
        "valor_producao",
        "todos",
        geojson,
        predominante,
        codarea_to_name,
    )
    assert cached["features"][1]["properties"]["cultura"] is None
