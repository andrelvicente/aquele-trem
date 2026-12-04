"""Parameterized read-only tools. The LLM never writes SQL."""

from rag.tools.clusters import cluster_of, cluster_peers, cluster_profile
from rag.tools.cobertura import coverage
from rag.tools.predicoes import forecast_vs_actual
from rag.tools.producao import (
    compare_culturas,
    compare_municipios,
    get_series,
    get_value,
    growth_between,
    rank_municipios,
    share_of_state,
    state_total,
)
from rag.tools.result import ToolResult

__all__ = [
    "ToolResult",
    "cluster_of",
    "cluster_peers",
    "cluster_profile",
    "compare_culturas",
    "compare_municipios",
    "coverage",
    "forecast_vs_actual",
    "get_series",
    "get_value",
    "growth_between",
    "rank_municipios",
    "share_of_state",
    "state_total",
]
