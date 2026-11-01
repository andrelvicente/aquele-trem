"""Deterministic Portuguese rendering. This text is the minimum guaranteed answer."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from rag.answer.format import format_number, format_pct
from rag.query.intent import QueryIntent
from rag.tools.result import ToolResult


def _ratio(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def _valor(row: Mapping[str, Any], key: str = "valor", *, decimals: int = 0) -> str:
    raw = row.get(key)
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return "n/d"
    return format_number(float(raw), decimals=decimals)


def _ranking_lead(result: ToolResult) -> str:
    """Name the crop and the window, so a narrative cannot claim the year is missing."""
    raw_cultura = result.linhas[0].get("cultura") if result.linhas else None
    cultura = "" if raw_cultura is None else str(raw_cultura)
    subject = f"Ranking de {cultura}" if cultura else "Ranking"
    inicio = result.proveniencia.get("ano_inicio")
    fim = result.proveniencia.get("ano_fim")
    if isinstance(inicio, int) and isinstance(fim, int):
        if inicio == fim:
            return f"{subject} em {inicio}."
        return f"{subject} pela média anual de {inicio} a {fim}."
    return f"{subject}."


def render_answer(intent: QueryIntent, result: ToolResult) -> str:
    """Turn a ToolResult into a sentence, list or markdown table."""
    if result.vazio or not result.linhas:
        nota = f" {result.nota}" if result.nota else ""
        return f"Não há número para essa consulta.{nota}".strip()

    unidade = f" {result.unidade}" if result.unidade else ""
    nota = f"\n\n_{result.nota}_" if result.nota else ""
    ferramenta = result.ferramenta

    if ferramenta == "get_value":
        row = result.linhas[0]
        return (
            f"{row['municipio']} produziu {_valor(row)}{unidade} de {row['cultura']} "
            f"em {row['ano']}.{nota}"
            if intent.variavel == "quantidade_produzida"
            else (
                f"{row['municipio']}, {row['cultura']}, {row['ano']}: {_valor(row)}{unidade}.{nota}"
            )
        )

    if ferramenta in {"get_series", "compare_municipios", "compare_culturas", "rank_municipios"}:
        header = "| " + " | ".join(result.colunas) + " |"
        sep = "| " + " | ".join("---" for _ in result.colunas) + " |"
        body = []
        for row in result.linhas:
            cells = []
            for column in result.colunas:
                value = row.get(column)
                if (
                    column == "valor"
                    and isinstance(value, int | float)
                    and not isinstance(value, bool)
                ):
                    cells.append(f"{format_number(float(value))}{unidade}")
                else:
                    cells.append("" if value is None else str(value))
            body.append("| " + " | ".join(cells) + " |")
        table = "\n".join([header, sep, *body])
        if ferramenta == "rank_municipios":
            table = _ranking_lead(result) + "\n\n" + table
        return table + nota

    if ferramenta == "growth_between":
        row = result.linhas[0]
        return (
            f"{row['municipio']}, {row['cultura']}, {row['ano_inicio']}–{row['ano_fim']}: "
            f"de {_valor(row, 'valor_inicio')} para {_valor(row, 'valor_fim')}{unidade}. "
            f"Diferença absoluta {_valor(row, 'variacao_absoluta')}{unidade}. "
            f"Variação {format_pct(_ratio(row.get('variacao_percentual')))}. "
            f"CAGR {format_pct(_ratio(row.get('cagr')))}."
            f"{nota}"
        )

    if ferramenta == "state_total":
        row = result.linhas[0]
        return (
            f"Total de {row['cultura']} em Minas Gerais "
            f"({row['ano_inicio']}–{row['ano_fim']}): {_valor(row)}{unidade}.{nota}"
        )

    if ferramenta == "share_of_state":
        row = result.linhas[0]
        parte = row.get("participacao_percentual")
        texto = format_number(float(parte), decimals=1) if isinstance(parte, int | float) else "n/d"
        return (
            f"{row['municipio']} respondeu por {texto}% de {row['cultura']} "
            f"em Minas Gerais em {row['ano']}.{nota}"
        )

    if ferramenta == "forecast_vs_actual":
        frases = []
        for row in result.linhas:
            erro = row.get("erro_percentual")
            erro_txt = (
                format_number(float(erro), decimals=1) + "%"
                if isinstance(erro, int | float)
                else "n/d"
            )
            frases.append(
                f"{row['modelo']}: previsto {_valor(row, 'valor_previsto')}{unidade}, "
                f"observado {_valor(row, 'valor_real')}{unidade}, erro {erro_txt}."
            )
        return " ".join(frases) + nota

    if ferramenta == "coverage":
        row = result.linhas[0]
        return (
            f"{row['municipio']}, {row['cultura']}: "
            f"{row['anos_com_producao']} anos com produção "
            f"({row['primeiro_ano']}–{row['ultimo_ano']}), "
            f"{row['anos_zero']} anos com zero e {row['anos_nulos']} anos sem dado.{nota}"
        )

    if ferramenta == "cluster_of":
        row = result.linhas[0]
        return (
            f"{row['municipio']}, {row['cultura']}: cluster {row['cluster_id']} "
            f"({row['cluster_nome']})."
        )

    if ferramenta == "compare_cv":
        partes = [f"{row['municipio']} CV {_valor(row, decimals=3)}" for row in result.linhas]
        return f"{'; '.join(partes)}.{nota}"

    if ferramenta == "cluster_peers":
        nomes = ", ".join(str(row["municipio"]) for row in result.linhas)
        grupo = result.linhas[0].get("cluster_nome")
        leitura = f" O grupo é {grupo}." if grupo else ""
        return f"Municípios no mesmo cluster: {nomes}.{leitura}"

    if ferramenta == "cluster_profile":
        row = result.linhas[0]
        return (
            f"Cluster {row['cluster_id']} ({row['cluster_nome']}): "
            f"{row['tamanho']} municípios, produtividade média "
            f"{_valor(row, 'produtividade_media_kg_ha', decimals=1)} kg/ha.{nota}"
        )

    return nota.strip() or "Consulta concluída."
