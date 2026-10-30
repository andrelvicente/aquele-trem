"""Deterministic answers name the period the tool actually queried."""

from __future__ import annotations

from rag.answer.render import render_answer
from rag.query.intent import QueryIntent
from rag.tools.result import ToolResult


def _ranking(ano_inicio: int, ano_fim: int) -> ToolResult:
    return ToolResult(
        ferramenta="rank_municipios",
        colunas=("posicao", "municipio", "cultura", "valor"),
        linhas=(
            {
                "posicao": 1,
                "municipio": "Patrocínio",
                "municipio_id": 1,
                "cultura": "Café (em grão) Arábica",
                "valor": 40869.0,
            },
        ),
        unidade="t",
        proveniencia={"ano_inicio": ano_inicio, "ano_fim": ano_fim},
        vazio=False,
    )


def test_ranking_render_names_the_year() -> None:
    intent = QueryIntent(intent="ranking", confianca=1.0, ano=2025)
    text = render_answer(intent, _ranking(2025, 2025))

    assert "em 2025" in text
    assert "Patrocínio" in text
    assert "40.869" in text


def test_ranking_render_names_a_span_as_a_mean() -> None:
    text = render_answer(QueryIntent(intent="ranking", confianca=1.0), _ranking(2000, 2025))

    assert "média anual de 2000 a 2025" in text
