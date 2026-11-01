"""Golden questions for the parser and the SQL tools.

Labels are written by hand (or by template from the label, never from the parser).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

GOLDEN_PATH = Path("tests/rag/eval/golden.jsonl")

_CIDADES = ("Uberlândia", "Uberaba", "Patrocínio", "Unaí", "Varginha")
_CULTURAS = (
    ("soja", "quantidade_produzida"),
    ("milho", "quantidade_produzida"),
    ("cafe", "quantidade_produzida"),
    ("cana_de_acucar", "area_plantada"),
    ("cafe_arabica", "rendimento_medio"),
)
_ANOS = (2010, 2015, 2018, 2020, 2023)


def _item(
    identifier: str,
    categoria: str,
    pergunta: str,
    intent: str,
    *,
    municipios: list[str] | None = None,
    culturas: list[str] | None = None,
    variavel: str = "quantidade_produzida",
    ano: int | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
    top_n: int = 10,
    origem: str = "template",
    ferramenta: str | None = None,
    gabarito_sql: str | None = None,
    gabarito_csv: bool = False,
    gabarito_campo: str | None = None,
    gabarito_params: dict[str, object] | None = None,
    anterior: str | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": identifier,
        "categoria": categoria,
        "pergunta": pergunta,
        "intent": intent,
        "entidades": {
            "municipios": municipios or [],
            "culturas": culturas or [],
            "variavel": variavel,
            "ano": ano,
            "ano_inicio": ano_inicio,
            "ano_fim": ano_fim,
            "top_n": top_n,
        },
        "origem": origem,
    }
    if ferramenta:
        record["ferramenta"] = ferramenta
    if gabarito_sql:
        record["gabarito_sql"] = gabarito_sql
    if gabarito_campo:
        record["gabarito_campo"] = gabarito_campo
    if gabarito_params:
        record["gabarito_params"] = gabarito_params
    if gabarito_csv:
        record["gabarito_csv"] = True
    if anterior:
        record["anterior"] = anterior
    return record


def _sql_value(cidade: str, slug: str, variavel: str, ano: int) -> str:
    return (
        "SELECT p." + variavel + " FROM producao_agricola p "
        "JOIN municipios m ON m.id = p.municipio_id "
        "JOIN culturas c ON c.id = p.cultura_id "
        f"WHERE m.estado = 'MG' AND m.nome = '{cidade}' AND c.slug = '{slug}' AND p.ano = {ano}"
    )


def iter_records() -> Iterator[dict[str, Any]]:
    """Yield the golden set. Template rows are labeled by construction."""
    index = 0
    for cidade in _CIDADES:
        for slug, variavel in _CULTURAS:
            for ano in _ANOS:
                index += 1
                verbo = {
                    "quantidade_produzida": "produção",
                    "area_plantada": "área plantada",
                    "rendimento_medio": "rendimento",
                }[variavel]
                cultura_txt = {
                    "soja": "soja",
                    "milho": "milho",
                    "cafe": "café",
                    "cana_de_acucar": "cana",
                    "cafe_arabica": "café arábica",
                }[slug]
                pergunta = f"qual a {verbo} de {cultura_txt} em {cidade} em {ano}"
                yield _item(
                    f"vp-{index:03d}",
                    "valor_pontual",
                    pergunta,
                    "valor_pontual",
                    municipios=[cidade],
                    culturas=[slug],
                    variavel=variavel,
                    ano=ano,
                    ferramenta="get_value",
                    gabarito_sql=_sql_value(cidade, slug, variavel, ano),
                    gabarito_csv=index <= 25,
                    origem="template" if index > 15 else "manual",
                )

    for index, (slug, nome) in enumerate(
        (("cafe", "café"), ("soja", "soja"), ("milho", "milho")), start=1
    ):
        yield _item(
            f"rk-{index:03d}",
            "ranking",
            f"quais os 5 maiores produtores de {nome} de minas em 2023",
            "ranking",
            culturas=[slug],
            ano=2023,
            top_n=5,
            origem="manual",
            ferramenta="rank_municipios",
            gabarito_sql=(
                "SELECT m.nome, p.quantidade_produzida FROM producao_agricola p "
                "JOIN municipios m ON m.id = p.municipio_id "
                "JOIN culturas c ON c.id = p.cultura_id "
                f"WHERE m.estado = 'MG' AND c.slug = '{slug}' AND p.ano = 2023 "
                "AND p.quantidade_produzida IS NOT NULL "
                "AND p.quantidade_produzida <> 'NaN' ORDER BY 2 DESC LIMIT 5"
            ),
        )

    for index, cidade in enumerate(_CIDADES, start=1):
        yield _item(
            f"se-{index:03d}",
            "serie",
            f"histórico de soja em {cidade} de 2010 a 2020",
            "serie",
            municipios=[cidade],
            culturas=["soja"],
            ano_inicio=2010,
            ano_fim=2020,
            origem="manual",
            ferramenta="get_series",
        )
        yield _item(
            f"va-{index:03d}",
            "variacao",
            f"a soja cresceu em {cidade} entre 2010 e 2020",
            "variacao",
            municipios=[cidade],
            culturas=["soja"],
            ano_inicio=2010,
            ano_fim=2020,
            origem="template",
            ferramenta="growth_between",
        )

    yield _item(
        "cm-001",
        "comparacao_municipios",
        "compare Uberlândia e Uberaba na soja em 2020",
        "comparacao_municipios",
        municipios=["Uberlândia", "Uberaba"],
        culturas=["soja"],
        ano=2020,
        origem="manual",
        ferramenta="compare_municipios",
        gabarito_campo="valor",
        gabarito_params={"slug": "soja", "ano": 2020, "nome_a": "Uberaba", "nome_b": "Uberlândia"},
        gabarito_sql=(
            "SELECT p.quantidade_produzida FROM producao_agricola p "
            "JOIN municipios m ON m.id = p.municipio_id "
            "JOIN culturas c ON c.id = p.cultura_id "
            "WHERE m.estado = 'MG' AND c.slug = :slug AND p.ano = :ano "
            "AND (m.nome = :nome_a OR m.nome = :nome_b) "
            "AND p.quantidade_produzida IS NOT NULL "
            "ORDER BY m.nome"
        ),
    )
    yield _item(
        "cc-001",
        "comparacao_culturas",
        "soja e milho em Uberlândia em 2020",
        "comparacao_culturas",
        municipios=["Uberlândia"],
        culturas=["milho", "soja"],
        ano=2020,
        origem="manual",
        ferramenta="compare_culturas",
    )
    yield _item(
        "te-001",
        "total_estado",
        "total de soja em Minas Gerais em 2020",
        "total_estado",
        culturas=["soja"],
        ano=2020,
        origem="manual",
        ferramenta="state_total",
        gabarito_sql=(
            "SELECT SUM(p.quantidade_produzida) FROM producao_agricola p "
            "JOIN municipios m ON m.id = p.municipio_id "
            "JOIN culturas c ON c.id = p.cultura_id "
            "WHERE m.estado = 'MG' AND c.slug = 'soja' AND p.ano = 2020 "
            "AND p.quantidade_produzida IS NOT NULL "
            "AND p.quantidade_produzida <> 'NaN'"
        ),
        gabarito_csv=True,
    )
    yield _item(
        "pa-001",
        "participacao",
        "participação de Uberlândia na soja em 2020",
        "participacao",
        municipios=["Uberlândia"],
        culturas=["soja"],
        ano=2020,
        origem="manual",
        ferramenta="share_of_state",
    )
    yield _item(
        "cl-001",
        "cluster",
        "a qual cluster pertence a soja de Uberlândia",
        "cluster",
        municipios=["Uberlândia"],
        culturas=["soja"],
        origem="manual",
        ferramenta="cluster_of",
        gabarito_campo="cluster_id",
        gabarito_params={"nome": "Uberlândia", "slug": "soja"},
        gabarito_sql=(
            "SELECT cl.cluster_id FROM clusters cl "
            "JOIN municipios m ON m.id = cl.municipio_id "
            "JOIN culturas c ON c.id = cl.cultura_id "
            "WHERE m.estado = 'MG' AND m.nome = :nome AND c.slug = :slug "
            "AND cl.algoritmo = 'kmeans' AND cl.run_id = ("
            "SELECT cl2.run_id FROM clusters cl2 "
            "JOIN culturas c2 ON c2.id = cl2.cultura_id "
            "WHERE c2.slug = :slug AND cl2.algoritmo = 'kmeans' "
            "ORDER BY cl2.id DESC LIMIT 1)"
        ),
    )
    yield _item(
        "pr-001",
        "previsao",
        "previsão de soja em Uberlândia em 2025",
        "previsao",
        municipios=["Uberlândia"],
        culturas=["soja"],
        ano=2025,
        origem="manual",
        ferramenta="forecast_vs_actual",
        gabarito_campo="valor_real",
        gabarito_params={"nome": "Uberlândia", "slug": "soja", "ano": 2025},
        gabarito_sql=(
            "SELECT p.valor_real FROM predicoes p "
            "JOIN municipios m ON m.id = p.municipio_id "
            "JOIN culturas c ON c.id = p.cultura_id "
            "WHERE m.estado = 'MG' AND m.nome = :nome AND c.slug = :slug "
            "AND p.ano = :ano AND p.variavel = 'quantidade_produzida' "
            "AND p.run_id = ("
            "SELECT p2.run_id FROM predicoes p2 "
            "JOIN municipios m2 ON m2.id = p2.municipio_id "
            "JOIN culturas c2 ON c2.id = p2.cultura_id "
            "WHERE m2.nome = :nome AND m2.estado = 'MG' AND c2.slug = :slug "
            "AND p2.ano = :ano ORDER BY p2.id DESC LIMIT 1) "
            "ORDER BY p.modelo"
        ),
    )
    yield _item(
        "co-001",
        "cobertura",
        "Uberlândia tem dados de soja",
        "cobertura",
        municipios=["Uberlândia"],
        culturas=["soja"],
        origem="manual",
        ferramenta="coverage",
    )
    yield _item(
        "gl-001",
        "glossario",
        "o que é CAGR",
        "glossario",
        origem="manual",
    )
    yield _item(
        "gl-002",
        "glossario",
        "como é calculado o k-means",
        "glossario",
        origem="manual",
    )

    fora: list[dict[str, Any]] = [
        {"pergunta": "qual o clima de Uberlândia", "municipios": ["Uberlândia"]},
        {"pergunta": "preço da soja no mercado", "culturas": ["soja"]},
        {"pergunta": "vai chover em Patrocínio", "municipios": ["Patrocínio"]},
        {
            "pergunta": "produção de soja em Campinas em 2020",
            "culturas": ["soja"],
            "ano": 2020,
        },
        {"pergunta": "melhor lugar para plantar milho", "culturas": ["milho"]},
        {"pergunta": "quanto vai ser a soja em 2027", "culturas": ["soja"], "ano": 2027},
        {"pergunta": "exportação de café para a Europa", "culturas": ["cafe"]},
        {"pergunta": "temperatura média de Uberaba", "municipios": ["Uberaba"]},
        {"pergunta": "soja em São Paulo em 2020", "culturas": ["soja"], "ano": 2020},
        {"pergunta": "seca em Unaí", "municipios": ["Unaí"]},
        {"pergunta": "preço do milho", "culturas": ["milho"]},
        {
            "pergunta": "chuva na cana de Patrocínio",
            "municipios": ["Patrocínio"],
            "culturas": ["cana_de_acucar"],
        },
        {"pergunta": "produção no Rio de Janeiro"},
        {"pergunta": "produção no Espírito Santo em 2020", "ano": 2020},
        {"pergunta": "onde plantar café pensando no clima", "culturas": ["cafe"]},
    ]
    for index, item in enumerate(fora, start=1):
        yield _item(
            f"fx-{index:03d}",
            "fora_escopo",
            str(item["pergunta"]),
            "fora_escopo",
            municipios=list(item.get("municipios", [])),
            culturas=list(item.get("culturas", [])),
            ano=item.get("ano"),
            origem="manual",
        )

    for index, ano in enumerate(range(2008, 2028), start=1):
        yield _item(
            f"ty-{index:03d}",
            "valor_pontual",
            f"produção de soja em Patrocino em {ano}",
            "valor_pontual",
            municipios=["Patrocínio"],
            culturas=["soja"],
            ano=ano,
            origem="manual",
        )

    yield _item(
        "fu-000",
        "valor_pontual",
        "produção de soja em Uberlândia em 2018",
        "valor_pontual",
        municipios=["Uberlândia"],
        culturas=["soja"],
        ano=2018,
        origem="manual",
        ferramenta="get_value",
    )
    for index, (pergunta, cidade, ano) in enumerate(
        (
            ("e em Uberaba?", "Uberaba", 2018),
            ("e em Patrocínio?", "Patrocínio", 2018),
            ("e em 2019?", "Uberlândia", 2019),
            ("e em 2020?", "Uberlândia", 2020),
            ("e o rendimento?", "Uberlândia", 2018),
            ("e em Unaí?", "Unaí", 2018),
            ("e em Varginha?", "Varginha", 2018),
            ("e em 2015?", "Uberlândia", 2015),
            ("e em Uberaba em 2021?", "Uberaba", 2021),
            ("e a área plantada?", "Uberlândia", 2018),
        ),
        start=1,
    ):
        culturas = ["soja"]
        variavel = "quantidade_produzida"
        if "rendimento" in pergunta:
            variavel = "rendimento_medio"
        if "área plantada" in pergunta:
            variavel = "area_plantada"
        yield _item(
            f"fu-{index:03d}",
            "valor_pontual",
            pergunta,
            "valor_pontual",
            municipios=[cidade],
            culturas=culturas,
            variavel=variavel,
            ano=ano,
            origem="manual",
            anterior="fu-000",
        )

    for index, cidade in enumerate(_CIDADES, start=1):
        yield _item(
            f"se2-{index:03d}",
            "serie",
            f"série de milho em {cidade}",
            "serie",
            municipios=[cidade],
            culturas=["milho"],
            origem="manual",
        )
        yield _item(
            f"va2-{index:03d}",
            "variacao",
            f"o milho caiu em {cidade} de 2000 a 2010",
            "variacao",
            municipios=[cidade],
            culturas=["milho"],
            ano_inicio=2000,
            ano_fim=2010,
            origem="manual",
        )
        yield _item(
            f"cc2-{index:03d}",
            "comparacao_culturas",
            f"soja e milho em {cidade} em 2019",
            "comparacao_culturas",
            municipios=[cidade],
            culturas=["milho", "soja"],
            ano=2019,
            origem="manual",
        )
        yield _item(
            f"cl2-{index:03d}",
            "cluster",
            f"agrupamento da soja em {cidade}",
            "cluster",
            municipios=[cidade],
            culturas=["soja"],
            origem="manual",
        )
        yield _item(
            f"pr2-{index:03d}",
            "previsao",
            f"previsão de milho em {cidade} em 2025",
            "previsao",
            municipios=[cidade],
            culturas=["milho"],
            ano=2025,
            origem="manual",
        )
        yield _item(
            f"co2-{index:03d}",
            "cobertura",
            f"{cidade} tem dados de milho",
            "cobertura",
            municipios=[cidade],
            culturas=["milho"],
            origem="manual",
        )
        outro = _CIDADES[(index) % len(_CIDADES)]
        yield _item(
            f"cm2-{index:03d}",
            "comparacao_municipios",
            f"soja em {cidade} e {outro}",
            "comparacao_municipios",
            municipios=[cidade, outro] if len(cidade) >= len(outro) else [outro, cidade],
            culturas=["soja"],
            origem="manual",
        )

    for index, (slug, nome, ano) in enumerate(
        (
            ("cafe", "café", 2020),
            ("soja", "soja", 2018),
            ("milho", "milho", 2015),
            ("cana_de_acucar", "cana", 2012),
            ("cafe_arabica", "café arábica", 2022),
            ("cafe", "café", 2005),
            ("soja", "soja", 2024),
        ),
        start=1,
    ):
        yield _item(
            f"rk2-{index:03d}",
            "ranking",
            f"top 10 produtores de {nome} em {ano}",
            "ranking",
            culturas=[slug],
            ano=ano,
            top_n=10,
            origem="manual",
        )
        yield _item(
            f"te2-{index:03d}",
            "total_estado",
            f"soma de {nome} no estado em {ano}",
            "total_estado",
            culturas=[slug],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"pa2-{index:03d}",
            "participacao",
            f"fatia de Uberlândia no {nome} em {ano}",
            "participacao",
            municipios=["Uberlândia"],
            culturas=[slug],
            ano=ano,
            origem="manual",
        )

    glossario = (
        "o que significa coeficiente de variação",
        "qual a metodologia do xgboost",
        "quais as limitações do modelo",
        "o que é silhueta",
        "como funciona o dbscan",
        "o que é backtest",
        "como é calculado o CAGR da produção",
        "o que significa volatilidade",
    )
    for index, pergunta in enumerate(glossario, start=1):
        yield _item(f"gl2-{index:03d}", "glossario", pergunta, "glossario", origem="manual")

    desconhecidas = (
        "quais municípios crescem mais",
        "me conte uma curiosidade",
        "algo interessante sobre o campo",
        "pode resumir o cenário",
        "tem alguma novidade",
        "o que você acha",
        "fala mais sobre isso",
        "continua",
        "interessante",
        "e então",
    )
    for index, cidade in enumerate(("Ubá", "Ouro Fino"), start=1):
        yield _item(
            f"cm3-{index:03d}",
            "comparacao_municipios",
            f"soja em {cidade} e Uberaba",
            "comparacao_municipios",
            municipios=(
                ["Uberaba", cidade] if len("Uberaba") >= len(cidade) else [cidade, "Uberaba"]
            ),
            culturas=["soja"],
            origem="manual",
        )
        yield _item(
            f"cc3-{index:03d}",
            "comparacao_culturas",
            f"café e soja em {cidade}",
            "comparacao_culturas",
            municipios=[cidade],
            culturas=["cafe", "soja"],
            origem="manual",
        )
        yield _item(
            f"cl3-{index:03d}",
            "cluster",
            f"cluster do milho em {cidade}",
            "cluster",
            municipios=[cidade],
            culturas=["milho"],
            origem="manual",
        )
        yield _item(
            f"pr3-{index:03d}",
            "previsao",
            f"previsto de soja em {cidade}",
            "previsao",
            municipios=[cidade],
            culturas=["soja"],
            origem="manual",
        )
        yield _item(
            f"co3-{index:03d}",
            "cobertura",
            f"primeiro ano de café em {cidade}",
            "cobertura",
            municipios=[cidade],
            culturas=["cafe"],
            origem="manual",
        )

    extras = ((2001, "milho", "milho"), (2002, "soja", "soja"))
    for index, (ano, slug, nome) in enumerate(extras, start=1):
        yield _item(
            f"te3-{index:03d}",
            "total_estado",
            f"produção total de {nome} no estado em {ano}",
            "total_estado",
            culturas=[slug],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"pa3-{index:03d}",
            "participacao",
            f"fatia de Uberaba no {nome} em {ano}",
            "participacao",
            municipios=["Uberaba"],
            culturas=[slug],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"cm4-{index:03d}",
            "comparacao_municipios",
            f"compare milho em Patrocínio e {nome and 'Varginha'}",
            "comparacao_municipios",
            municipios=["Patrocínio", "Varginha"],
            culturas=["milho"],
            origem="manual",
        )
        yield _item(
            f"cc4-{index:03d}",
            "comparacao_culturas",
            f"compare café e cana em Uberaba em {ano}",
            "comparacao_culturas",
            municipios=["Uberaba"],
            culturas=["cafe", "cana_de_acucar"],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"cl4-{index:03d}",
            "cluster",
            f"cluster da cana em Uberaba em {ano}",
            "cluster",
            municipios=["Uberaba"],
            culturas=["cana_de_acucar"],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"pr4-{index:03d}",
            "previsao",
            f"previsão de cana em Uberaba em {ano}",
            "previsao",
            municipios=["Uberaba"],
            culturas=["cana_de_acucar"],
            ano=ano,
            origem="manual",
        )
        yield _item(
            f"co4-{index:03d}",
            "cobertura",
            (
                "cobertura de soja em Uberaba"
                if index == 1
                else "anos sem produção de soja em Uberaba"
            ),
            "cobertura",
            municipios=["Uberaba"],
            culturas=["soja"],
            origem="manual",
        )

    yield _item(
        "px-001",
        "cluster",
        "Quais municípios se parecem com Uberlândia na soja?",
        "cluster",
        municipios=["Uberlândia"],
        culturas=["soja"],
        origem="manual",
        ferramenta="cluster_peers",
    )
    yield _item(
        "px-002",
        "serie",
        "o que já produzi de soja em Uberlândia",
        "serie",
        municipios=["Uberlândia"],
        culturas=["soja"],
        origem="manual",
        ferramenta="get_series",
    )
    yield _item(
        "px-003",
        "ranking",
        "qual produz mais café",
        "ranking",
        culturas=["cafe"],
        origem="manual",
        ferramenta="rank_municipios",
    )
    yield _item(
        "px-004",
        "estabilidade",
        "a produção de café em Patrocínio é estável?",
        "estabilidade",
        municipios=["Patrocínio"],
        culturas=["cafe"],
        origem="manual",
        ferramenta="compare_cv",
        gabarito_campo="valor",
        gabarito_params={"nome": "Patrocínio", "slug": "cafe"},
        gabarito_sql=(
            "SELECT f.cv FROM features_ml f "
            "JOIN municipios m ON m.id = f.municipio_id "
            "JOIN culturas c ON c.id = f.cultura_id "
            "WHERE m.estado = 'MG' AND m.nome = :nome AND c.slug = :slug"
        ),
    )
    yield _item(
        "px-005",
        "estabilidade",
        "compare a estabilidade da soja em Uberlândia e Patrocínio",
        "estabilidade",
        municipios=["Uberlândia", "Patrocínio"],
        culturas=["soja"],
        origem="manual",
        ferramenta="compare_cv",
        gabarito_campo="valor",
        gabarito_params={"slug": "soja", "nome_a": "Patrocínio", "nome_b": "Uberlândia"},
        gabarito_sql=(
            "SELECT f.cv FROM features_ml f "
            "JOIN municipios m ON m.id = f.municipio_id "
            "JOIN culturas c ON c.id = f.cultura_id "
            "WHERE m.estado = 'MG' AND c.slug = :slug "
            "AND (m.nome = :nome_a OR m.nome = :nome_b) ORDER BY m.nome"
        ),
    )
    yield _item(
        "px-006",
        "fora_escopo",
        "devo plantar mais soja?",
        "fora_escopo",
        culturas=["soja"],
        origem="manual",
    )

    for index, pergunta in enumerate(desconhecidas, start=1):
        yield _item(
            f"de-{index:03d}",
            "desconhecida",
            pergunta,
            "desconhecida",
            origem="manual",
        )


def write_golden(path: Path = GOLDEN_PATH) -> int:
    """Write the golden set as JSON lines and return the row count."""
    path.parent.mkdir(parents=True, exist_ok=True)
    records = list(iter_records())
    payload = "\n".join(json.dumps(record, ensure_ascii=False) for record in records)
    path.write_text(payload + "\n", encoding="utf-8")
    return len(records)


def load_golden(path: Path = GOLDEN_PATH) -> list[dict[str, Any]]:
    """Load the committed golden set."""
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows
