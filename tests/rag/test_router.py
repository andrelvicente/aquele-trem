"""Router decisions without a database."""

from __future__ import annotations

from rag.query.entities import MunicipioRef
from rag.query.intent import IntentCatalog, parse_intent
from rag.query.router import route

CATALOG = IntentCatalog(
    municipios=(
        MunicipioRef(id=1, nome="Uberlândia", estado="MG"),
        MunicipioRef(id=2, nome="Uberaba", estado="MG"),
        MunicipioRef(id=4, nome="Patrocínio", estado="MG"),
    ),
    nomes_fora_mg=("Campinas",),
)


def test_point_value_routes_to_get_value() -> None:
    intent = parse_intent("produção de soja em Uberlândia em 2020", CATALOG)
    chosen = route(intent)
    assert chosen.modo == "ferramenta"
    assert chosen.ferramenta == "get_value"


def test_ranking_routes_to_rank() -> None:
    intent = parse_intent("top 5 produtores de café em 2023", CATALOG)
    chosen = route(intent)
    assert chosen.ferramenta == "rank_municipios"


def test_most_productive_cities_route_to_rank() -> None:
    """'Cidades mais produtivas' is a ranking, not a document search."""
    intent = parse_intent("quais as cidades mais produtivas em cafe arabica", CATALOG)
    chosen = route(intent)
    assert chosen.modo == "ferramenta"
    assert chosen.ferramenta == "rank_municipios"


def test_out_of_scope_is_refused_without_a_tool() -> None:
    intent = parse_intent("qual o clima de Uberlândia", CATALOG)
    chosen = route(intent)
    assert chosen.modo == "recusa"
    assert chosen.ferramenta is None
    assert len(chosen.sugestoes) == 3


def test_campinas_is_refused() -> None:
    intent = parse_intent("soja em Campinas", CATALOG)
    assert route(intent).modo == "recusa"


def test_glossary_stays_on_vector_search() -> None:
    intent = parse_intent("o que é CAGR", CATALOG)
    assert route(intent).modo == "vetorial"


def test_ambiguous_typo_asks_instead_of_querying() -> None:
    intent = parse_intent("soja em Patrocin em 2020", CATALOG)
    chosen = route(intent)
    assert chosen.modo == "esclarecimento"
    assert "Patrocínio" in chosen.mensagem if chosen.mensagem else ""


def test_growth_without_a_window_asks_for_the_period() -> None:
    intent = parse_intent("a soja cresceu em Uberlândia", CATALOG)
    assert route(intent).modo == "esclarecimento"
