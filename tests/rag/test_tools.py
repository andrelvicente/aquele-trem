"""SQL tools against the fixture database."""

from __future__ import annotations

from sqlalchemy.orm import Session

from db.models import Cultura, Municipio, ProducaoAgricola
from rag.tools.cobertura import coverage
from rag.tools.producao import get_value, rank_municipios, state_total


def test_get_value_distinguishes_null_and_zero(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> None:
    """A missing PAM cell is not the same fact as a recorded zero."""
    db_session.add_all(
        [
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2020,
                quantidade_produzida=None,
            ),
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2021,
                quantidade_produzida=0,
            ),
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2022,
                quantidade_produzida=1500,
            ),
        ]
    )
    db_session.flush()

    missing = get_value(
        db_session,
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        variavel="quantidade_produzida",
        ano=2020,
    )
    zero = get_value(
        db_session,
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        variavel="quantidade_produzida",
        ano=2021,
    )
    present = get_value(
        db_session,
        municipio_id=sample_municipio.id,
        cultura_id=sample_cultura.id,
        variavel="quantidade_produzida",
        ano=2022,
    )

    assert missing.nota == "dado não disponível"
    assert missing.vazio is False
    assert zero.nota == "sem produção"
    assert zero.linhas[0]["valor"] == 0
    assert present.linhas[0]["valor"] == 1500
    assert present.unidade == "t"


def test_rank_ignores_other_states_and_nulls(
    db_session: Session,
    sample_cultura: Cultura,
) -> None:
    """Ranking is MG-only and drops NULL production."""
    mg_a = Municipio(id=3100104, nome="Abadia dos Dourados", estado="MG")
    mg_b = Municipio(id=3100203, nome="Abaeté", estado="MG")
    sp = Municipio(id=3509502, nome="Campinas", estado="SP")
    db_session.add_all([mg_a, mg_b, sp])
    db_session.flush()
    db_session.add_all(
        [
            ProducaoAgricola(
                municipio_id=mg_a.id,
                cultura_id=sample_cultura.id,
                ano=2023,
                quantidade_produzida=10,
            ),
            ProducaoAgricola(
                municipio_id=mg_b.id,
                cultura_id=sample_cultura.id,
                ano=2023,
                quantidade_produzida=None,
            ),
            ProducaoAgricola(
                municipio_id=sp.id,
                cultura_id=sample_cultura.id,
                ano=2023,
                quantidade_produzida=9999,
            ),
        ]
    )
    db_session.flush()

    ranked = rank_municipios(
        db_session,
        cultura_id=sample_cultura.id,
        variavel="quantidade_produzida",
        ano=2023,
        top_n=5,
    )

    names = [row["municipio"] for row in ranked.linhas]
    assert names == ["Abadia dos Dourados"]
    assert ranked.proveniencia["n_linhas"] == 1


def test_state_total_sums_only_mg(db_session: Session, sample_cultura: Cultura) -> None:
    """The state total does not add São Paulo."""
    mg = Municipio(id=3100104, nome="Abadia dos Dourados", estado="MG")
    sp = Municipio(id=3509502, nome="Campinas", estado="SP")
    db_session.add_all([mg, sp])
    db_session.flush()
    db_session.add_all(
        [
            ProducaoAgricola(
                municipio_id=mg.id,
                cultura_id=sample_cultura.id,
                ano=2023,
                quantidade_produzida=40,
            ),
            ProducaoAgricola(
                municipio_id=sp.id,
                cultura_id=sample_cultura.id,
                ano=2023,
                quantidade_produzida=60,
            ),
        ]
    )
    db_session.flush()

    total = state_total(
        db_session, cultura_id=sample_cultura.id, variavel="quantidade_produzida", ano=2023
    )

    assert total.linhas[0]["valor"] == 40


def test_coverage_counts_zero_and_null_separately(
    db_session: Session,
    sample_municipio: Municipio,
    sample_cultura: Cultura,
) -> None:
    """Coverage reports positive years, zeros and nulls as different facts."""
    db_session.add_all(
        [
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2020,
                quantidade_produzida=5,
            ),
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2021,
                quantidade_produzida=0,
            ),
            ProducaoAgricola(
                municipio_id=sample_municipio.id,
                cultura_id=sample_cultura.id,
                ano=2022,
                quantidade_produzida=None,
            ),
        ]
    )
    db_session.flush()

    result = coverage(db_session, municipio_id=sample_municipio.id, cultura_id=sample_cultura.id)

    row = result.linhas[0]
    assert row["anos_com_producao"] == 1
    assert row["anos_zero"] == 1
    assert row["anos_nulos"] == 1
    assert row["primeiro_ano"] == 2020
    assert row["ultimo_ano"] == 2020
