"""Deterministic intent parser tests. No database."""

from __future__ import annotations

import pytest

from rag.query.entities import MunicipioRef
from rag.query.intent import IntentCatalog, parse_intent
from rag.query.router import route

CATALOG = IntentCatalog(
    municipios=(
        MunicipioRef(id=1, nome="Uberlândia", estado="MG"),
        MunicipioRef(id=2, nome="Uberaba", estado="MG"),
        MunicipioRef(id=3, nome="Ubá", estado="MG"),
        MunicipioRef(id=4, nome="Patrocínio", estado="MG"),
        MunicipioRef(id=5, nome="Ouro Fino", estado="MG"),
        MunicipioRef(id=6, nome="Bom Jesus", estado="MG"),
    ),
    nomes_fora_mg=("Campinas", "São Paulo", "Rio de Janeiro"),
)


CASES: list[tuple[str, str, tuple[str, ...], tuple[int, ...], str]] = [
    (
        "produção de café em Uberlândia em 2018",
        "valor_pontual",
        ("cafe",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "qual o rendimento de soja em Uberaba em 2020",
        "valor_pontual",
        ("soja",),
        (2,),
        "rendimento_medio",
    ),
    (
        "produtividade do milho em Ubá em 2015",
        "valor_pontual",
        ("milho",),
        (3,),
        "rendimento_medio",
    ),
    (
        "área plantada de cana em Patrocínio em 2012",
        "valor_pontual",
        ("cana_de_acucar",),
        (4,),
        "area_plantada",
    ),
    (
        "área colhida de café arábica em Ouro Fino em 2019",
        "valor_pontual",
        ("cafe_arabica",),
        (5,),
        "area_colhida",
    ),
    (
        "faturamento da soja em Uberlândia em 2022",
        "valor_pontual",
        ("soja",),
        (1,),
        "valor_producao",
    ),
    (
        "valor da produção de milho em Uberaba em 2021",
        "valor_pontual",
        ("milho",),
        (2,),
        "valor_producao",
    ),
    (
        "café conilon em Ubá em 2011",
        "valor_pontual",
        ("cafe_canephora",),
        (3,),
        "quantidade_produzida",
    ),
    (
        "histórico de soja em Uberlândia",
        "serie",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "evolução do milho em Uberaba ao longo do tempo",
        "serie",
        ("milho",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "série de cana em Patrocínio",
        "serie",
        ("cana_de_acucar",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "soja em Uberlândia de 2010 a 2020",
        "serie",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "milho em Ubá entre 2005 e 2015",
        "serie",
        ("milho",),
        (3,),
        "quantidade_produzida",
    ),
    (
        "café em Ouro Fino desde 2015",
        "serie",
        ("cafe",),
        (5,),
        "quantidade_produzida",
    ),
    (
        "soja em Uberaba a partir de 2018",
        "serie",
        ("soja",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "últimos 5 anos de milho em Patrocínio",
        "serie",
        ("milho",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "última safra de soja em Uberlândia",
        "valor_pontual",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "soja em Uberlândia antes de 2010",
        "serie",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "milho em Uberaba depois de 2015",
        "serie",
        ("milho",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "a soja cresceu em Uberlândia entre 2010 e 2020",
        "variacao",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "qual a diferença de produção de café em uberlandia de 2025 para 2024",
        "variacao",
        ("cafe",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "o milho caiu em Ubá de 2000 a 2010",
        "variacao",
        ("milho",),
        (3,),
        "quantidade_produzida",
    ),
    (
        "variação da cana em Patrocínio entre 2012 e 2018",
        "variacao",
        ("cana_de_acucar",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "top 5 produtores de café em 2023",
        "ranking",
        ("cafe",),
        (),
        "quantidade_produzida",
    ),
    (
        "quais os 10 maiores produtores de soja",
        "ranking",
        ("soja",),
        (),
        "quantidade_produzida",
    ),
    (
        "ranking de rendimento de milho em 2020",
        "ranking",
        ("milho",),
        (),
        "rendimento_medio",
    ),
    (
        "menores áreas plantadas de cana em 2019",
        "ranking",
        ("cana_de_acucar",),
        (),
        "area_plantada",
    ),
    (
        "quais as cidades mais produtivas em cafe arabica",
        "ranking",
        ("cafe_arabica",),
        (),
        "quantidade_produzida",
    ),
    (
        "quais cidades produzem mais café arábica",
        "ranking",
        ("cafe_arabica",),
        (),
        "quantidade_produzida",
    ),
    (
        "municípios que mais produzem soja",
        "ranking",
        ("soja",),
        (),
        "quantidade_produzida",
    ),
    (
        "compare Uberlândia e Uberaba na soja em 2020",
        "comparacao_municipios",
        ("soja",),
        (1, 2),
        "quantidade_produzida",
    ),
    (
        "soja em Uberaba e Ouro Fino",
        "comparacao_municipios",
        ("soja",),
        (5, 2),
        "quantidade_produzida",
    ),
    (
        "soja e milho em Uberlândia em 2020",
        "comparacao_culturas",
        ("milho", "soja"),
        (1,),
        "quantidade_produzida",
    ),
    (
        "café arábica e café canephora em Ubá",
        "comparacao_culturas",
        ("cafe_arabica", "cafe_canephora"),
        (3,),
        "quantidade_produzida",
    ),
    (
        "total de soja em Minas Gerais em 2020",
        "total_estado",
        ("soja",),
        (),
        "quantidade_produzida",
    ),
    (
        "soma de milho no estado em 2018",
        "total_estado",
        ("milho",),
        (),
        "quantidade_produzida",
    ),
    (
        "produção de café em MG em 2022",
        "total_estado",
        ("cafe",),
        (),
        "quantidade_produzida",
    ),
    (
        "participação de Uberlândia na soja em 2020",
        "participacao",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "qual a fatia de Ubá no café em 2019",
        "participacao",
        ("cafe",),
        (3,),
        "quantidade_produzida",
    ),
    (
        "percentual de Patrocínio no milho do estado",
        "participacao",
        ("milho",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "a qual cluster pertence a soja de Uberlândia",
        "cluster",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "municípios semelhantes a Uberaba no milho",
        "cluster",
        ("milho",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "agrupamento da cana em Patrocínio",
        "cluster",
        ("cana_de_acucar",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "previsão de soja em Uberlândia",
        "previsao",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "previsto versus observado de milho em Uberaba em 2025",
        "previsao",
        ("milho",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "erro do modelo de café em Ubá",
        "previsao",
        ("cafe",),
        (3,),
        "quantidade_produzida",
    ),
    (
        "Uberlândia tem dados de soja",
        "cobertura",
        ("soja",),
        (1,),
        "quantidade_produzida",
    ),
    (
        "primeiro ano de milho em Uberaba",
        "cobertura",
        ("milho",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "anos sem produção de cana em Patrocínio",
        "cobertura",
        ("cana_de_acucar",),
        (4,),
        "quantidade_produzida",
    ),
    (
        "o que é CAGR",
        "glossario",
        (),
        (),
        "quantidade_produzida",
    ),
    (
        "o que significa coeficiente de variação",
        "glossario",
        (),
        (),
        "quantidade_produzida",
    ),
    (
        "como é calculado o k-means",
        "glossario",
        (),
        (),
        "quantidade_produzida",
    ),
    (
        "qual a metodologia do xgboost",
        "glossario",
        (),
        (),
        "quantidade_produzida",
    ),
    (
        "quais as limitações da previsão",
        "glossario",
        (),
        (),
        "quantidade_produzida",
    ),
    (
        "qual o clima de Uberlândia",
        "fora_escopo",
        (),
        (1,),
        "quantidade_produzida",
    ),
    (
        "preço da soja em Uberaba",
        "fora_escopo",
        ("soja",),
        (2,),
        "quantidade_produzida",
    ),
    (
        "vai chover em Patrocínio",
        "fora_escopo",
        (),
        (4,),
        "quantidade_produzida",
    ),
    (
        "produção de soja em Campinas em 2020",
        "fora_escopo",
        ("soja",),
        (),
        "quantidade_produzida",
    ),
    (
        "melhor lugar para plantar milho",
        "fora_escopo",
        ("milho",),
        (),
        "quantidade_produzida",
    ),
    (
        "quanto vai ser a soja em 2027",
        "fora_escopo",
        ("soja",),
        (),
        "quantidade_produzida",
    ),
    (
        "quais municípios crescem mais",
        "desconhecida",
        (),
        (),
        "quantidade_produzida",
    ),
]


@pytest.mark.parametrize(("question", "intent", "slugs", "municipios", "variavel"), CASES)
def test_parse_intent_cases(
    question: str,
    intent: str,
    slugs: tuple[str, ...],
    municipios: tuple[int, ...],
    variavel: str,
) -> None:
    """Each intent family, variable alias and temporal pattern resolves."""
    parsed = parse_intent(question, CATALOG)
    assert parsed.intent == intent
    assert parsed.cultura_slugs == slugs
    assert parsed.municipio_ids == municipios
    assert parsed.variavel == variavel


def test_period_patterns() -> None:
    """Temporal expressions fill ano or the inclusive window."""
    point = parse_intent("soja em Uberlândia em 2018", CATALOG)
    assert point.ano == 2018

    window = parse_intent("soja em Uberlândia de 2010 a 2020", CATALOG)
    assert window.ano_inicio == 2010
    assert window.ano_fim == 2020

    last = parse_intent("últimos 5 anos de milho em Patrocínio", CATALOG)
    assert last.ano_inicio == 2021
    assert last.ano_fim == 2025

    latest = parse_intent("última safra de soja em Uberlândia", CATALOG)
    assert latest.ano == 2025

    before = parse_intent("soja em Uberlândia antes de 2010", CATALOG)
    assert before.ano_inicio == 2000
    assert before.ano_fim == 2009


def test_ranking_size_and_direction() -> None:
    """Top-N and 'menores' set size and order, capped at 50."""
    top = parse_intent("top 5 produtores de café em 2023", CATALOG)
    assert top.top_n == 5
    assert top.ordem == "desc"
    assert top.ano == 2023

    smallest = parse_intent("3 menores produtores de soja", CATALOG)
    assert smallest.top_n == 3
    assert smallest.ordem == "asc"

    capped = parse_intent("top 80 produtores de milho", CATALOG)
    assert capped.top_n == 50

    least = parse_intent("cidades menos produtivas em café arábica", CATALOG)
    assert least.intent == "ranking"
    assert least.ordem == "asc"
    assert least.cultura_slugs == ("cafe_arabica",)


def test_fuzzy_typo_is_accepted_above_90() -> None:
    """A one-character typo of Patrocínio is accepted, not merely suggested."""
    parsed = parse_intent("soja em Patrocino em 2020", CATALOG)
    assert parsed.municipio_ids == (4,)
    assert parsed.precisa_esclarecer is False


def test_fuzzy_between_75_and_89_asks_for_confirmation() -> None:
    """A weaker typo suggests the name and does not select it."""
    parsed = parse_intent("produção de soja em Patrocin em 2020", CATALOG)
    assert parsed.municipio_ids == ()
    assert parsed.precisa_esclarecer is True
    assert parsed.sugestoes == ("Patrocínio",)
    assert parsed.confianca == 0.0


def test_uba_does_not_match_inside_uberaba() -> None:
    """The short name Ubá must not fire inside Uberaba."""
    parsed = parse_intent("soja em Uberaba", CATALOG)
    assert parsed.municipio_ids == (2,)


def test_uberlandia_mg_suffix_is_exact() -> None:
    """A state suffix does not block the exact municipality match."""
    parsed = parse_intent("café em Uberlândia-MG em 2019", CATALOG)
    assert parsed.municipio_ids == (1,)
    assert parsed.cultura_slugs == ("cafe",)
    assert parsed.ano == 2019


def test_out_of_scope_name_does_not_fuzzy_into_mg() -> None:
    """Campinas is outside MG and must not become an MG suggestion."""
    parsed = parse_intent("soja em Campinas", CATALOG)
    assert parsed.intent == "fora_escopo"
    assert parsed.nomes_fora_escopo == ("campinas",)
    assert parsed.sugestoes == ()


def test_year_outside_window_asks_for_clarification() -> None:
    """A year after 2025, without a forecast verb, needs clarification."""
    parsed = parse_intent("soja em Uberlândia em 2028", CATALOG)
    assert parsed.precisa_esclarecer is True
    assert parsed.ano == 2028


def test_follow_up_inherits_slots() -> None:
    """'e em Uberaba?' and 'e em 2019?' reuse the previous intent and empty slots."""
    first = parse_intent("produção de soja em Uberlândia em 2018", CATALOG)
    switched = parse_intent("e em Uberaba?", CATALOG, previous=first)
    assert switched.intent == "valor_pontual"
    assert switched.municipio_ids == (2,)
    assert switched.cultura_slugs == ("soja",)
    assert switched.ano == 2018

    year = parse_intent("e em 2019?", CATALOG, previous=first)
    assert year.intent == "valor_pontual"
    assert year.municipio_ids == (1,)
    assert year.cultura_slugs == ("soja",)
    assert year.ano == 2019


def test_cafe_total_does_not_expand_when_variant_is_named() -> None:
    """Arábica replaces the generic coffee slug."""
    parsed = parse_intent("café arábica em Ubá em 2020", CATALOG)
    assert parsed.cultura_slugs == ("cafe_arabica",)


def test_confianca_drops_for_unknown_intent() -> None:
    """A question with no trigger is unknown and less confident."""
    parsed = parse_intent("quais municípios crescem mais", CATALOG)
    assert parsed.intent == "desconhecida"
    assert parsed.confianca == pytest.approx(0.7)


def test_parecem_vai_para_pares_do_cluster() -> None:
    """'Se parecem' is a cluster question, not the 2025 point value."""
    parsed = parse_intent("Quais municípios se parecem com Uberlândia na soja?", CATALOG)
    assert parsed.intent == "cluster"
    assert parsed.cluster_vista == "peers"
    assert route(parsed).ferramenta == "cluster_peers"


def test_paraphrases_and_stability() -> None:
    """Producer phrasing stays on the municipality series, ranking, or CV."""
    serie = parse_intent("o que já produzi de soja em Uberlândia", CATALOG)
    assert serie.intent == "serie"
    ranking = parse_intent("qual produz mais café", CATALOG)
    assert ranking.intent == "ranking"
    assert ranking.ano is None
    estavel = parse_intent("a produção de café em Patrocínio é estável?", CATALOG)
    assert estavel.intent == "estabilidade"
    comparar = parse_intent(
        "compare a estabilidade da soja em Uberlândia e Patrocínio",
        CATALOG,
    )
    assert comparar.intent == "estabilidade"
    assert route(comparar).ferramenta == "compare_cv"
    recusa = parse_intent("devo plantar mais soja?", CATALOG)
    assert recusa.intent == "fora_escopo"
