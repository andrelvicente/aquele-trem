"""Enriched GeoJSON cache expires and is keyed by the clustering run."""

from __future__ import annotations

import inspect

import pandas as pd

from app.constants import FRAME_CACHE_TTL
from app.geo import cached_cluster_geojson, load_mg_geojson


def test_cluster_geojson_cache_expires_and_names_the_run() -> None:
    assert getattr(cached_cluster_geojson._info, "ttl") == FRAME_CACHE_TTL
    assert getattr(load_mg_geojson._info, "ttl") == FRAME_CACHE_TTL
    parameters = list(inspect.signature(cached_cluster_geojson).parameters)
    assert parameters[:3] == ["cultura_slug", "algoritmo", "run_id"]

    geojson = {"type": "FeatureCollection", "features": []}
    clusters = pd.DataFrame(columns=["municipio", "cluster_id", "cluster_nome", "algoritmo"])
    enriched = cached_cluster_geojson("soja", "kmeans", "run-a", geojson, clusters, {})
    assert enriched["features"] == []
