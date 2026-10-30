"""Map query: historical sum, recalculated yield, and nulls stay null."""

from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.queries.producao import get_anos_disponiveis, get_producao_mapa
from db.models import Cultura, Municipio, ProducaoAgricola


def _add_producao(
    session: Session,
    *,
    municipio: Municipio,
    cultura: Cultura,
    ano: int,
    quantidade: float | None = None,
    area_colhida: float | None = None,
    rendimento: float | None = None,
) -> None:
    session.add(
        ProducaoAgricola(
            municipio_id=municipio.id,
            cultura_id=cultura.id,
            ano=ano,
            quantidade_produzida=quantidade,
            area_colhida=area_colhida,
            rendimento_medio=rendimento,
        )
    )


def test_historical_sum_and_single_year_value(db_session: Session) -> None:
    """The full series sums the measure; one year returns that year only."""
    cultura = Cultura(slug="soja", nome_display="Soja (em grão)")
    outro = Cultura(slug="milho", nome_display="Milho (em grão)")
    uberaba = Municipio(nome="Uberaba", estado="MG")
    campinas = Municipio(nome="Campinas", estado="SP")
    db_session.add_all([cultura, outro, uberaba, campinas])
    db_session.flush()

    _add_producao(db_session, municipio=uberaba, cultura=cultura, ano=2020, quantidade=100)
    _add_producao(db_session, municipio=uberaba, cultura=cultura, ano=2021, quantidade=50)
    _add_producao(db_session, municipio=uberaba, cultura=outro, ano=2021, quantidade=999)
    _add_producao(db_session, municipio=campinas, cultura=cultura, ano=2019, quantidade=1)
    _add_producao(db_session, municipio=campinas, cultura=cultura, ano=2021, quantidade=9999)
    db_session.flush()

    historico = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="quantidade_produzida",
        ano=None,
    )
    ano = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="quantidade_produzida",
        ano=2020,
    )

    assert historico["municipio"].tolist() == ["Uberaba"]
    assert historico["valor"].tolist() == [150]
    assert ano["valor"].tolist() == [100]
    assert get_anos_disponiveis(db_session, cultura_slug="soja") == [2021, 2020]


def test_historical_yield_is_recalculated_not_averaged(db_session: Session) -> None:
    """Full-series yield is tonnes converted to kg, divided by harvested area."""
    cultura = Cultura(slug="soja", nome_display="Soja (em grão)")
    patos = Municipio(nome="Patos de Minas", estado="MG")
    db_session.add_all([cultura, patos])
    db_session.flush()

    _add_producao(
        db_session,
        municipio=patos,
        cultura=cultura,
        ano=2020,
        quantidade=100,
        area_colhida=10,
        rendimento=10_000,
    )
    _add_producao(
        db_session,
        municipio=patos,
        cultura=cultura,
        ano=2021,
        quantidade=100,
        area_colhida=50,
        rendimento=2_000,
    )
    db_session.flush()

    frame = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="rendimento_medio",
        ano=None,
    )
    single_year = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="rendimento_medio",
        ano=2020,
    )

    assert frame["valor"].iloc[0] == pytest.approx(200 * 1000 / 60)
    assert frame["valor"].iloc[0] != pytest.approx(6_000)
    assert single_year["valor"].iloc[0] == pytest.approx(10_000)


def test_null_measure_stays_null(db_session: Session) -> None:
    """A missing measure is not stored or returned as zero."""
    cultura = Cultura(slug="soja", nome_display="Soja (em grão)")
    unai = Municipio(nome="Unaí", estado="MG")
    araxa = Municipio(nome="Araxá", estado="MG")
    db_session.add_all([cultura, unai, araxa])
    db_session.flush()

    _add_producao(db_session, municipio=unai, cultura=cultura, ano=2020, quantidade=None)
    _add_producao(db_session, municipio=unai, cultura=cultura, ano=2021, quantidade=100)
    _add_producao(db_session, municipio=araxa, cultura=cultura, ano=2020, quantidade=None)
    _add_producao(
        db_session,
        municipio=araxa,
        cultura=cultura,
        ano=2021,
        quantidade=10,
        area_colhida=0,
        rendimento=None,
    )
    db_session.flush()

    parcial = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="quantidade_produzida",
        ano=None,
    )
    sem_dado = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="quantidade_produzida",
        ano=2020,
    )
    rendimento = get_producao_mapa(
        db_session,
        cultura_slug="soja",
        variavel="rendimento_medio",
        ano=None,
    )

    unai_valor = float(parcial.loc[parcial["municipio"] == "Unaí", "valor"].iloc[0])
    araxa_ano = sem_dado.loc[sem_dado["municipio"] == "Araxá", "valor"].iloc[0]
    araxa_rendimento = rendimento.loc[rendimento["municipio"] == "Araxá", "valor"].iloc[0]
    assert unai_valor == pytest.approx(100)
    assert pd.isna(araxa_ano)
    assert pd.isna(araxa_rendimento)


def test_unknown_variable_is_rejected(db_session: Session) -> None:
    with pytest.raises(ValueError, match="Unsupported production variable"):
        get_producao_mapa(
            db_session,
            cultura_slug="soja",
            variavel="preco",
            ano=None,
        )
