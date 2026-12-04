"""Pure copy and facts for the Streamlit home page (defense-oriented)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from db.constants import (
    CULTURA_SEED,
    EXPECTED_CULTURA_COUNT,
    EXPECTED_MUNICIPIO_COUNT,
    EXPECTED_PRODUCAO_COUNT,
)
from etl.constants import YEAR_MAX, YEAR_MIN

MG_MUNICIPIOS: Final = 853


@dataclass(frozen=True, slots=True)
class StackItem:
    layer: str
    technologies: str


@dataclass(frozen=True, slots=True)
class PageGuide:
    name: str
    summary: str


@dataclass(frozen=True, slots=True)
class DefenseHome:
    title: str
    subtitle: str
    pitch: str
    source_label: str
    period: str
    mg_municipios: int
    sudeste_municipios: int
    sudeste_registros: int
    culturas: int
    crop_names: tuple[str, ...]
    unit_of_analysis: str
    stack: tuple[StackItem, ...]
    architecture_notes: tuple[str, ...]
    reproduction_steps: tuple[str, ...]
    pages: tuple[PageGuide, ...]
    demo_pages: tuple[str, ...]
    hypotheses: tuple[str, ...]


def defense_home() -> DefenseHome:
    """Facts and navigation copy for the landing page. No Streamlit / I/O."""
    return DefenseHome(
        title="Aquele Trem",
        subtitle=(
            "Análise agrícola municipal de Minas Gerais — "
            "clustering, predição e RAG sobre a PAM do IBGE."
        ),
        pitch=(
            "Plataforma de TCC que parte de uma única fonte oficial (SIDRA 5457) "
            "para comparar municípios, avaliar previsão do próximo ano frente à "
            "persistência e consultar a base em linguagem natural com números "
            "vindos de SQL parametrizado — não gerados pelo LLM."
        ),
        source_label="IBGE PAM · SIDRA 5457 (única fonte analítica)",
        period=f"{YEAR_MIN}–{YEAR_MAX}",
        mg_municipios=MG_MUNICIPIOS,
        sudeste_municipios=EXPECTED_MUNICIPIO_COUNT,
        sudeste_registros=EXPECTED_PRODUCAO_COUNT,
        culturas=EXPECTED_CULTURA_COUNT,
        crop_names=tuple(nome for _, nome in CULTURA_SEED),
        unit_of_analysis="município × cultura × ano",
        stack=(
            StackItem("Linguagem", "Python 3.12"),
            StackItem("Dados", "Pandas, Polars, PostgreSQL 16"),
            StackItem("ML", "Scikit-learn, XGBoost"),
            StackItem("RAG", "LlamaIndex, pgvector"),
            StackItem("Backend", "SQLAlchemy, Alembic, Pydantic"),
            StackItem("Interface", "Streamlit, Plotly, Folium"),
        ),
        architecture_notes=(
            "Painel ETL → PostgreSQL; agrupamento e predição gravam resultados "
            "com run_id. O Streamlit só lê — não retreina ao mudar o filtro.",
            "No chat, números vêm de ferramentas SQL com parâmetros vinculados. "
            "O LLM não escreve SQL nem calcula produção.",
            "Agrupamento e predição usam o recorte de Minas Gerais (853 municípios). "
            "A cobertura por cultura varia: nem todo município entra em todo modelo.",
            "H1 (perfis além da escala) e H2 (MAE melhor que persistência) não "
            "foram confirmadas; H3 (consultas numéricas fundamentadas no catálogo) "
            "foi sustentada nos testes de gabarito.",
        ),
        reproduction_steps=(
            "python3.12 -m venv .venv && source .venv/bin/activate",
            "pip install -r requirements.txt && pip install -e . --no-deps",
            "cp .env.example .env",
            "docker compose up -d && alembic upgrade head",
            "python -m etl.pipeline && python -m db.loaders",
            "python -m ml.features && python -m ml.clustering && python -m ml.prediction",
            "python -m rag.pipeline",
            "streamlit run app/main.py",
        ),
        pages=(
            PageGuide(
                "Dashboard",
                "Mapa de MG colorido por cluster (K-Means / DBSCAN) por cultura",
            ),
            PageGuide(
                "Análise Municipal",
                "Série histórica e previsões por município, cultura e medida",
            ),
            PageGuide(
                "Clusters",
                "Tabela de agrupamentos, features e métricas por execução",
            ),
            PageGuide(
                "Chat RAG",
                "Perguntas em linguagem natural; SQL para números, documentos para narrativa",
            ),
            PageGuide(
                "Mapa de Calor",
                "Cultura predominante ou uma cultura/medida no período escolhido",
            ),
        ),
        demo_pages=("Dashboard", "Análise Municipal", "Chat RAG"),
        hypotheses=(
            "H1 — Perfis agrícolas multivariados além da escala de produção",
            "H2 — Modelo supervisionado com MAE menor que a persistência (t−1)",
            "H3 — Respostas numéricas do chat fundamentadas em ferramentas SQL",
        ),
    )
