"""RAG constants."""

from __future__ import annotations

from typing import Final

from ml.clustering.constants import ALGO_KMEANS
from ml.prediction.constants import MODEL_XGBOOST, TARGET_VARIABLE

CLUSTER_ALGORITHM: Final[str] = ALGO_KMEANS
FORECAST_MODEL: Final[str] = MODEL_XGBOOST
FORECAST_VARIABLE: Final[str] = TARGET_VARIABLE
FORECAST_YEAR: Final[int] = 2025

# Stability labels derived from coefficient of variation (CV).
CV_STABLE_THRESHOLD: Final[float] = 0.30
CV_MODERATE_THRESHOLD: Final[float] = 0.60

DOCUMENTOS_RAG_TABLE: Final[str] = "documentos_rag"

QA_PROMPT_TEMPLATE: Final[str] = (
    "Você é um assistente analítico especializado em produção agrícola municipal "
    "de Minas Gerais (dados IBGE PAM).\n"
    "Responda em português com base exclusivamente no contexto abaixo.\n"
    "Cite explicitamente município, cultura e período quando disponíveis.\n"
    "Se o contexto não for suficiente, diga que não há dados suficientes.\n\n"
    "Contexto:\n"
    "---------------------\n"
    "{context_str}\n"
    "---------------------\n"
    "Pergunta: {query_str}\n"
    "Resposta:"
)
