"""Tests for question entity resolution."""

from __future__ import annotations

import pytest

from rag.query.entities import (
    MunicipioRef,
    normalize_text,
    resolve_cultura_slugs,
    resolve_entities,
    resolve_municipio_ids,
    resolve_out_of_scope_names,
)

MUNICIPIOS = [
    MunicipioRef(id=3170206, nome="Uberlândia", estado="MG"),
    MunicipioRef(id=3170107, nome="Uberaba", estado="MG"),
    MunicipioRef(id=3169901, nome="Ubá", estado="MG"),
    MunicipioRef(id=3170800, nome="Urucânia", estado="MG"),
    MunicipioRef(id=3550001, nome="Bom Jesus", estado="SP"),
    MunicipioRef(id=3101508, nome="Bom Jesus", estado="MG"),
    MunicipioRef(id=3155108, nome="Ouro Fino", estado="MG"),
]


def test_normalize_text_strips_accents() -> None:
    """Accents, case and punctuation must be normalized."""
    assert normalize_text("Uberlândia, MG!") == "uberlandia mg"


def test_resolves_municipio_ignoring_accents_and_case() -> None:
    """The failing production query must resolve to Uberlândia only."""
    assert resolve_municipio_ids("qual é a produção de cafe em uberlandia", MUNICIPIOS) == (
        3170206,
    )


def test_short_name_does_not_match_inside_other_word() -> None:
    """'Ubá' must not match inside 'Uberaba' or 'Uberlândia'."""
    assert resolve_municipio_ids("soja em Uberaba", MUNICIPIOS) == (3170107,)


def test_prefers_mg_for_ambiguous_names() -> None:
    """Homonymous municipalities resolve to the MG one."""
    assert resolve_municipio_ids("milho em Bom Jesus", MUNICIPIOS) == (3101508,)


def test_multiple_municipios() -> None:
    """Several municipalities in one question are all returned."""
    ids = resolve_municipio_ids("compare Uberaba e Ouro Fino", MUNICIPIOS)
    assert set(ids) == {3170107, 3155108}


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("produção de café em Uberlândia", ("cafe",)),
        ("café arábica em Ubá", ("cafe_arabica",)),
        ("café conilon", ("cafe_canephora",)),
        ("cana-de-açúcar", ("cana_de_acucar",)),
        ("soja e milho", ("milho", "soja")),
        ("quais municípios crescem mais?", ()),
    ],
)
def test_resolve_cultura_slugs(question: str, expected: tuple[str, ...]) -> None:
    """Crop aliases map to catalog slugs."""
    assert resolve_cultura_slugs(question) == expected


def test_out_of_scope_names_match_only_outside_mg() -> None:
    """A name that exists only outside MG is flagged; an MG name is not."""
    nomes = ("campinas", "sao paulo")
    assert resolve_out_of_scope_names("produção em Campinas", nomes) == ("campinas",)
    assert resolve_out_of_scope_names("soja em Uberlândia", nomes) == ()


def test_resolve_entities_combined() -> None:
    """Municipality and crop are resolved together."""
    entities = resolve_entities("qual é a produção de café em Uberlândia", MUNICIPIOS)
    assert entities.municipio_ids == (3170206,)
    assert entities.cultura_slugs == ("cafe",)
    assert not entities.is_empty
