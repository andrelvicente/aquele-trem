"""Read-only PAM tools: point value, series, growth, totals and comparisons."""

from __future__ import annotations

import math
from decimal import Decimal
from typing import Any

from sqlalchemy import Numeric, func, literal, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from db.models import Cultura, FeaturesMl, Municipio, ProducaoAgricola
from db.models.producao_agricola import PRODUCAO_COLUMNS
from etl.constants import YEAR_MAX, YEAR_MIN
from ml.prediction.constants import TARGET_ESTADO
from rag.tools.result import UNIDADES, ToolResult, VariavelNome

_COFFEE_TOTAL = "cafe"
_COFFEE_VARIANTS = frozenset({"cafe_arabica", "cafe_canephora"})
_CAGR_NOTA = (
    "CAGR geométrico entre os dois anos. Difere de features_ml.cagr, "
    "que é log-OLS robusto no período inteiro (ADR 001)."
)


def _column(variavel: str) -> InstrumentedAttribute[Decimal | None]:
    column = PRODUCAO_COLUMNS.get(variavel)
    if column is None:
        msg = f"Variável PAM desconhecida: {variavel}"
        raise ValueError(msg)
    return column


def _as_float(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float | Decimal):
        number = float(value)
    else:
        return None
    if math.isnan(number):
        return None
    return number


def _is_known(column: Any) -> tuple[Any, Any]:
    """Exclude SQL NULL and PostgreSQL numeric NaN from aggregates."""
    typed = literal("NaN").cast(Numeric)
    return (column.is_not(None), column != typed)


def _names(session: Session, municipio_id: int, cultura_id: int) -> tuple[str | None, str | None]:
    municipio = session.scalar(select(Municipio.nome).where(Municipio.id == municipio_id))
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    municipio_nome = None if municipio is None else str(municipio)
    cultura_nome = None if cultura is None else str(cultura)
    return municipio_nome, cultura_nome


def _base(variavel: VariavelNome) -> dict[str, object]:
    return {"tabela": "producao_agricola", "variavel": variavel, "estado": TARGET_ESTADO}


def get_value(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: VariavelNome,
    ano: int,
) -> ToolResult:
    """Return one PAM value. NULL is 'dado não disponível'; 0 is 'sem produção'."""
    municipio, cultura = _names(session, municipio_id, cultura_id)
    row = session.execute(
        select(_column(variavel).label("valor")).where(
            ProducaoAgricola.municipio_id == municipio_id,
            ProducaoAgricola.cultura_id == cultura_id,
            ProducaoAgricola.ano == ano,
        )
    ).one_or_none()
    proveniencia = {
        **_base(variavel),
        "municipio_id": municipio_id,
        "cultura_id": cultura_id,
        "ano": ano,
        "n_linhas": 0 if row is None else 1,
    }
    if row is None:
        return ToolResult(
            ferramenta="get_value",
            colunas=("municipio", "cultura", "ano", "valor"),
            linhas=(),
            unidade=UNIDADES[variavel],
            proveniencia=proveniencia,
            vazio=True,
            nota="não há linha para esse ano",
        )
    valor = _as_float(row.valor)
    nota = None
    if valor is None:
        nota = "dado não disponível"
    elif valor == 0:
        nota = "sem produção"
    return ToolResult(
        ferramenta="get_value",
        colunas=("municipio", "cultura", "ano", "valor"),
        linhas=({"municipio": municipio, "cultura": cultura, "ano": ano, "valor": valor},),
        unidade=UNIDADES[variavel],
        proveniencia=proveniencia,
        vazio=False,
        nota=nota,
    )


def get_series(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: VariavelNome,
    ano_inicio: int = YEAR_MIN,
    ano_fim: int = YEAR_MAX,
) -> ToolResult:
    """Return the yearly series inside an inclusive window."""
    municipio, cultura = _names(session, municipio_id, cultura_id)
    rows = session.execute(
        select(ProducaoAgricola.ano, _column(variavel).label("valor"))
        .where(
            ProducaoAgricola.municipio_id == municipio_id,
            ProducaoAgricola.cultura_id == cultura_id,
            ProducaoAgricola.ano >= ano_inicio,
            ProducaoAgricola.ano <= ano_fim,
        )
        .order_by(ProducaoAgricola.ano)
    ).all()
    linhas = tuple(
        {
            "municipio": municipio,
            "cultura": cultura,
            "ano": int(row.ano),
            "valor": _as_float(row.valor),
        }
        for row in rows
    )
    return ToolResult(
        ferramenta="get_series",
        colunas=("municipio", "cultura", "ano", "valor"),
        linhas=linhas,
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "municipio_id": municipio_id,
            "cultura_id": cultura_id,
            "ano_inicio": ano_inicio,
            "ano_fim": ano_fim,
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
    )


def growth_between(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: VariavelNome,
    ano_inicio: int,
    ano_fim: int,
) -> ToolResult:
    """Absolute change, percent change and geometric CAGR between two years."""
    inicio = get_value(
        session,
        municipio_id=municipio_id,
        cultura_id=cultura_id,
        variavel=variavel,
        ano=ano_inicio,
    )
    fim = get_value(
        session,
        municipio_id=municipio_id,
        cultura_id=cultura_id,
        variavel=variavel,
        ano=ano_fim,
    )
    v0 = None if inicio.vazio or not inicio.linhas else _as_float(inicio.linhas[0]["valor"])
    v1 = None if fim.vazio or not fim.linhas else _as_float(fim.linhas[0]["valor"])
    absoluta = None if v0 is None or v1 is None else v1 - v0
    percentual = None
    if v0 not in (None, 0) and v1 is not None:
        percentual = (v1 - v0) / v0
    cagr = None
    anos = ano_fim - ano_inicio
    if v0 is not None and v1 is not None and v0 > 0 and v1 > 0 and anos > 0:
        cagr = (v1 / v0) ** (1 / anos) - 1
    municipio = inicio.linhas[0]["municipio"] if inicio.linhas else None
    cultura = inicio.linhas[0]["cultura"] if inicio.linhas else None
    linha = {
        "municipio": municipio,
        "cultura": cultura,
        "ano_inicio": ano_inicio,
        "ano_fim": ano_fim,
        "valor_inicio": v0,
        "valor_fim": v1,
        "variacao_absoluta": absoluta,
        "variacao_percentual": percentual,
        "cagr": cagr,
    }
    return ToolResult(
        ferramenta="growth_between",
        colunas=tuple(linha.keys()),
        linhas=(linha,),
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "municipio_id": municipio_id,
            "cultura_id": cultura_id,
            "ano_inicio": ano_inicio,
            "ano_fim": ano_fim,
            "n_linhas": 1,
        },
        vazio=v0 is None or v1 is None,
        nota=_CAGR_NOTA,
    )


def latest_observed_year(
    session: Session,
    *,
    cultura_id: int,
    variavel: VariavelNome,
    municipio_id: int | None = None,
) -> int | None:
    """Return the last year with a known value, or None when the series is empty."""
    column = _column(variavel)
    filters = [
        ProducaoAgricola.cultura_id == cultura_id,
        Municipio.estado == TARGET_ESTADO,
        *_is_known(column),
    ]
    if municipio_id is not None:
        filters.append(ProducaoAgricola.municipio_id == municipio_id)
    year = session.scalar(
        select(func.max(ProducaoAgricola.ano))
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .where(*filters)
    )
    if isinstance(year, bool) or not isinstance(year, int):
        return None
    return year


_CV_NOTA = "CV de features_ml na série inteira. CV alto em série curta não é perfil."


def compare_cv(
    session: Session,
    *,
    municipio_ids: list[int],
    cultura_id: int,
) -> ToolResult:
    """Compare the coefficient of variation already stored in features_ml."""
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    rows = session.execute(
        select(Municipio.id, Municipio.nome, FeaturesMl.cv)
        .join(FeaturesMl, FeaturesMl.municipio_id == Municipio.id)
        .where(
            Municipio.estado == TARGET_ESTADO,
            FeaturesMl.cultura_id == cultura_id,
            Municipio.id.in_(municipio_ids),
        )
        .order_by(Municipio.nome)
    ).all()
    linhas = tuple(
        {
            "municipio": str(row.nome),
            "municipio_id": int(row.id),
            "cultura": cultura,
            "valor": _as_float(row.cv),
        }
        for row in rows
    )
    return ToolResult(
        ferramenta="compare_cv",
        colunas=("municipio", "cultura", "valor"),
        linhas=linhas,
        unidade="CV",
        proveniencia={
            "tabela": "features_ml",
            "variavel": "cv",
            "estado": TARGET_ESTADO,
            "cultura_id": cultura_id,
            "municipio_ids": list(municipio_ids),
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
        nota=_CV_NOTA,
    )


def _window(ano: int | None, ano_inicio: int | None, ano_fim: int | None) -> tuple[int, int]:
    if ano is not None:
        return ano, ano
    return ano_inicio or YEAR_MIN, ano_fim or YEAR_MAX


def _aggregate_rows(
    session: Session,
    *,
    cultura_id: int,
    variavel: VariavelNome,
    ano_inicio: int,
    ano_fim: int,
    municipio_ids: list[int] | None,
) -> list[tuple[int, str, float | None]]:
    """Average the variable per municipality, ignoring NULL. MG only."""
    valor = _column(variavel)
    filters = [
        Municipio.estado == TARGET_ESTADO,
        ProducaoAgricola.cultura_id == cultura_id,
        ProducaoAgricola.ano >= ano_inicio,
        ProducaoAgricola.ano <= ano_fim,
        *_is_known(valor),
    ]
    if municipio_ids:
        filters.append(ProducaoAgricola.municipio_id.in_(municipio_ids))
    rows = session.execute(
        select(
            Municipio.id,
            Municipio.nome,
            func.avg(valor).label("valor"),
        )
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .where(*filters)
        .group_by(Municipio.id, Municipio.nome)
    ).all()
    return [(int(row.id), str(row.nome), _as_float(row.valor)) for row in rows]


def rank_municipios(
    session: Session,
    *,
    cultura_id: int,
    variavel: VariavelNome,
    top_n: int = 10,
    ordem: str = "desc",
    ano: int | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
) -> ToolResult:
    """Rank MG municipalities. NULL is ignored. ``top_n`` is capped at 50."""
    limite = min(50, max(1, top_n))
    inicio, fim = _window(ano, ano_inicio, ano_fim)
    ranked = _aggregate_rows(
        session,
        cultura_id=cultura_id,
        variavel=variavel,
        ano_inicio=inicio,
        ano_fim=fim,
        municipio_ids=None,
    )
    ranked.sort(
        key=lambda item: item[2] if item[2] is not None else float("-inf"),
        reverse=ordem != "asc",
    )
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    linhas = tuple(
        {
            "posicao": index,
            "municipio": nome,
            "municipio_id": municipio_id,
            "cultura": cultura,
            "valor": valor,
        }
        for index, (municipio_id, nome, valor) in enumerate(ranked[:limite], start=1)
    )
    return ToolResult(
        ferramenta="rank_municipios",
        colunas=("posicao", "municipio", "cultura", "valor"),
        linhas=linhas,
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "cultura_id": cultura_id,
            "ano_inicio": inicio,
            "ano_fim": fim,
            "top_n": limite,
            "ordem": ordem,
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
    )


def compare_municipios(
    session: Session,
    *,
    municipio_ids: list[int],
    cultura_id: int,
    variavel: VariavelNome,
    ano: int | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
) -> ToolResult:
    """Compare municipalities on one crop. A window is averaged; a year is a single value."""
    inicio, fim = _window(ano, ano_inicio, ano_fim)
    rows = _aggregate_rows(
        session,
        cultura_id=cultura_id,
        variavel=variavel,
        ano_inicio=inicio,
        ano_fim=fim,
        municipio_ids=municipio_ids,
    )
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    linhas = tuple(
        {"municipio": nome, "municipio_id": municipio_id, "cultura": cultura, "valor": valor}
        for municipio_id, nome, valor in sorted(rows, key=lambda item: item[1])
    )
    return ToolResult(
        ferramenta="compare_municipios",
        colunas=("municipio", "cultura", "valor"),
        linhas=linhas,
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "municipio_ids": list(municipio_ids),
            "cultura_id": cultura_id,
            "ano_inicio": inicio,
            "ano_fim": fim,
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
    )


def compare_culturas(
    session: Session,
    *,
    municipio_id: int,
    cultura_ids: list[int],
    variavel: VariavelNome,
    ano: int | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
) -> ToolResult:
    """Compare crops in one municipality. Warns when coffee total and a variant co-occur."""
    inicio, fim = _window(ano, ano_inicio, ano_fim)
    valor = _column(variavel)
    rows = session.execute(
        select(Cultura.slug, Cultura.nome_display, func.avg(valor).label("valor"))
        .join(Cultura, ProducaoAgricola.cultura_id == Cultura.id)
        .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
        .where(
            Municipio.estado == TARGET_ESTADO,
            ProducaoAgricola.municipio_id == municipio_id,
            ProducaoAgricola.cultura_id.in_(cultura_ids),
            ProducaoAgricola.ano >= inicio,
            ProducaoAgricola.ano <= fim,
            *_is_known(valor),
        )
        .group_by(Cultura.slug, Cultura.nome_display)
    ).all()
    slugs = {str(row.slug) for row in rows}
    nota = None
    if _COFFEE_TOTAL in slugs and slugs & _COFFEE_VARIANTS:
        nota = "café total já inclui arábica e canephora; somar os três conta duas vezes"
    municipio = session.scalar(select(Municipio.nome).where(Municipio.id == municipio_id))
    linhas = tuple(
        {
            "municipio": municipio,
            "cultura": str(row.nome_display),
            "cultura_slug": str(row.slug),
            "valor": _as_float(row.valor),
        }
        for row in rows
    )
    return ToolResult(
        ferramenta="compare_culturas",
        colunas=("municipio", "cultura", "valor"),
        linhas=linhas,
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "municipio_id": municipio_id,
            "cultura_ids": list(cultura_ids),
            "ano_inicio": inicio,
            "ano_fim": fim,
            "n_linhas": len(linhas),
        },
        vazio=not linhas,
        nota=nota,
    )


def state_total(
    session: Session,
    *,
    cultura_id: int,
    variavel: VariavelNome,
    ano: int | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
) -> ToolResult:
    """Sum a variable over MG. Yield is the area-weighted mean, never a sum."""
    inicio, fim = _window(ano, ano_inicio, ano_fim)
    cultura = session.scalar(select(Cultura.nome_display).where(Cultura.id == cultura_id))
    filters = [
        Municipio.estado == TARGET_ESTADO,
        ProducaoAgricola.cultura_id == cultura_id,
        ProducaoAgricola.ano >= inicio,
        ProducaoAgricola.ano <= fim,
    ]
    nota = None
    if variavel == "rendimento_medio":
        peso = ProducaoAgricola.area_colhida
        medida = ProducaoAgricola.rendimento_medio
        valor = session.scalar(
            select(func.sum(medida * peso) / func.nullif(func.sum(peso), 0))
            .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
            .where(*filters, *_is_known(medida), *_is_known(peso))
        )
        nota = "rendimento médio ponderado pela área colhida; não é soma"
    else:
        valor = session.scalar(
            select(func.sum(_column(variavel)))
            .join(Municipio, ProducaoAgricola.municipio_id == Municipio.id)
            .where(*filters, *_is_known(_column(variavel)))
        )
    numero = _as_float(valor)
    linha = {"cultura": cultura, "ano_inicio": inicio, "ano_fim": fim, "valor": numero}
    return ToolResult(
        ferramenta="state_total",
        colunas=("cultura", "ano_inicio", "ano_fim", "valor"),
        linhas=(linha,),
        unidade=UNIDADES[variavel],
        proveniencia={
            **_base(variavel),
            "cultura_id": cultura_id,
            "ano_inicio": inicio,
            "ano_fim": fim,
            "n_linhas": 1,
        },
        vazio=numero is None,
        nota=nota,
    )


def share_of_state(
    session: Session,
    *,
    municipio_id: int,
    cultura_id: int,
    variavel: VariavelNome,
    ano: int,
) -> ToolResult:
    """Municipality share of the MG total, in percent."""
    municipal = get_value(
        session,
        municipio_id=municipio_id,
        cultura_id=cultura_id,
        variavel=variavel,
        ano=ano,
    )
    total = state_total(session, cultura_id=cultura_id, variavel=variavel, ano=ano)
    parte = None
    if not municipal.vazio and municipal.linhas:
        parte = _as_float(municipal.linhas[0]["valor"])
    tudo = None if total.vazio or not total.linhas else _as_float(total.linhas[0]["valor"])
    participacao = None
    if parte is not None and tudo not in (None, 0):
        participacao = 100.0 * parte / tudo
    municipio = municipal.linhas[0]["municipio"] if municipal.linhas else None
    cultura = municipal.linhas[0]["cultura"] if municipal.linhas else None
    linha = {
        "municipio": municipio,
        "cultura": cultura,
        "ano": ano,
        "valor": parte,
        "total_mg": tudo,
        "participacao_percentual": participacao,
    }
    return ToolResult(
        ferramenta="share_of_state",
        colunas=("municipio", "cultura", "ano", "valor", "total_mg", "participacao_percentual"),
        linhas=(linha,),
        unidade="%",
        proveniencia={
            **_base(variavel),
            "municipio_id": municipio_id,
            "cultura_id": cultura_id,
            "ano": ano,
            "n_linhas": 1,
        },
        vazio=participacao is None,
        nota=total.nota,
    )
