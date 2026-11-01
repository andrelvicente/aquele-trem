"""Map a QueryIntent to a refusal, a clarification, vector search, or one SQL tool."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Cultura
from etl.constants import YEAR_MAX, YEAR_MIN
from rag.query.intent import QueryIntent
from rag.tools.clusters import cluster_of, cluster_peers, cluster_profile
from rag.tools.cobertura import coverage
from rag.tools.predicoes import forecast_vs_actual
from rag.tools.producao import (
    compare_culturas,
    compare_cv,
    compare_municipios,
    get_series,
    get_value,
    growth_between,
    latest_observed_year,
    rank_municipios,
    share_of_state,
    state_total,
)
from rag.tools.result import ToolResult, VariavelNome

Modo = Literal["ferramenta", "vetorial", "recusa", "esclarecimento"]

TOOL_BY_INTENT: dict[str, str] = {
    "valor_pontual": "get_value",
    "serie": "get_series",
    "variacao": "growth_between",
    "ranking": "rank_municipios",
    "comparacao_municipios": "compare_municipios",
    "comparacao_culturas": "compare_culturas",
    "total_estado": "state_total",
    "participacao": "share_of_state",
    "cluster": "cluster_of",
    "estabilidade": "compare_cv",
    "previsao": "forecast_vs_actual",
    "cobertura": "coverage",
}

SUGESTOES_VALIDAS: tuple[str, ...] = (
    "Qual a produção de soja em Uberlândia em 2020?",
    "Quais os 5 maiores produtores de café de Minas em 2023?",
    "A soja cresceu em Patrocínio entre 2010 e 2020?",
)

_RECUSA = (
    "Essa pergunta fica fora do que o PAM de Minas Gerais responde: "
    "produção, área, rendimento e valor municipal de 2000 a 2025, "
    "além de clusters e do backtest de 2025. "
    "Não há clima, preço de mercado nem projeção para 2026 em diante."
)


@dataclass(frozen=True, slots=True)
class Route:
    """What the engine should do with a parsed question."""

    modo: Modo
    ferramenta: str | None = None
    mensagem: str | None = None
    sugestoes: tuple[str, ...] = ()


def route(intent: QueryIntent) -> Route:
    """Choose a path without touching the database."""
    if intent.intent == "fora_escopo" or intent.nomes_fora_escopo and not intent.municipio_ids:
        return Route(modo="recusa", mensagem=_RECUSA, sugestoes=SUGESTOES_VALIDAS)
    if intent.precisa_esclarecer:
        dica = ""
        if intent.sugestoes:
            dica = " Você quis dizer " + " ou ".join(intent.sugestoes) + "?"
        if intent.ano is not None and (intent.ano < 2000 or intent.ano > 2025):
            dica = " O recorte disponível é 2000–2025."
        return Route(
            modo="esclarecimento",
            mensagem=f"Preciso confirmar a pergunta antes de consultar os dados.{dica}",
            sugestoes=intent.sugestoes or SUGESTOES_VALIDAS,
        )
    if intent.intent in {"glossario", "desconhecida"}:
        return Route(modo="vetorial")
    if intent.intent == "cluster" and intent.narrativa and intent.cluster_vista == "profile":
        return Route(modo="vetorial", ferramenta="cluster_profile")
    if intent.intent not in TOOL_BY_INTENT:
        return Route(modo="vetorial")
    if not _slots_ok(intent):
        return Route(
            modo="esclarecimento",
            mensagem="Faltou município, cultura ou período para consultar o número.",
            sugestoes=SUGESTOES_VALIDAS,
        )
    ferramenta = TOOL_BY_INTENT[intent.intent]
    if intent.intent == "cluster" and intent.cluster_vista == "peers":
        ferramenta = "cluster_peers"
    elif intent.intent == "cluster" and intent.cluster_vista == "profile":
        ferramenta = "cluster_profile"
    return Route(modo="ferramenta", ferramenta=ferramenta)


def _slots_ok(intent: QueryIntent) -> bool:
    needs_pair = {
        "valor_pontual",
        "serie",
        "variacao",
        "participacao",
        "previsao",
        "cobertura",
        "cluster",
    }
    if intent.intent in needs_pair:
        if len(intent.municipio_ids) < 1 or len(intent.cultura_slugs) < 1:
            return False
    if intent.intent == "variacao" and (intent.ano_inicio is None or intent.ano_fim is None):
        return False
    if intent.intent == "comparacao_municipios":
        return len(intent.municipio_ids) >= 2 and len(intent.cultura_slugs) >= 1
    if intent.intent == "estabilidade":
        return len(intent.municipio_ids) >= 1 and len(intent.cultura_slugs) >= 1
    if intent.intent == "comparacao_culturas":
        return len(intent.municipio_ids) >= 1 and len(intent.cultura_slugs) >= 2
    if intent.intent in {"ranking", "total_estado"}:
        return len(intent.cultura_slugs) >= 1
    if intent.intent == "participacao" and intent.ano is None:
        return False
    return True


def _cultura_map(session: Session) -> dict[str, int]:
    rows = session.execute(select(Cultura.slug, Cultura.id)).all()
    return {str(row.slug): int(row.id) for row in rows}


def execute(session: Session, intent: QueryIntent, chosen: Route) -> ToolResult | None:
    """Run the tool selected by ``route``. Numbers are never invented here."""
    if chosen.modo != "ferramenta" or chosen.ferramenta is None:
        return None
    culturas = _cultura_map(session)
    slugs = [slug for slug in intent.cultura_slugs if slug in culturas]
    if not slugs and chosen.ferramenta not in {"cluster_profile"}:
        return None
    variavel: VariavelNome = intent.variavel
    municipio = intent.municipio_ids[0] if intent.municipio_ids else 0
    cultura_id = culturas[slugs[0]] if slugs else 0
    ano_assumido = False
    ano = intent.ano
    if (
        ano is None
        and chosen.ferramenta
        in {
            "get_value",
            "share_of_state",
            "rank_municipios",
            "compare_municipios",
            "compare_culturas",
            "forecast_vs_actual",
        }
        and intent.ano_inicio is None
        and intent.ano_fim is None
    ):
        por_municipio = chosen.ferramenta in {"get_value", "share_of_state"}
        ano = latest_observed_year(
            session,
            cultura_id=cultura_id,
            variavel=variavel,
            municipio_id=municipio if por_municipio else None,
        )
        ano_assumido = ano is not None
    if ano is None and chosen.ferramenta in {"get_value", "share_of_state", "forecast_vs_actual"}:
        ano = YEAR_MAX
    inicio = intent.ano_inicio
    fim = intent.ano_fim

    def _mark(result: ToolResult | None) -> ToolResult | None:
        if result is None or not ano_assumido or ano is None:
            return result
        nota = result.nota
        aviso = f"Ano não informado; usei {ano}, o último com dado."
        return replace(
            result,
            nota=aviso if not nota else f"{aviso} {nota}",
            proveniencia={**result.proveniencia, "ano_assumido": True, "ano": ano},
        )

    if chosen.ferramenta == "get_value":
        return _mark(
            get_value(
                session,
                municipio_id=municipio,
                cultura_id=cultura_id,
                variavel=variavel,
                ano=ano if ano is not None else YEAR_MAX,
            )
        )
    if chosen.ferramenta == "get_series":
        return get_series(
            session,
            municipio_id=municipio,
            cultura_id=cultura_id,
            variavel=variavel,
            ano_inicio=inicio or 2000,
            ano_fim=fim or YEAR_MAX,
        )
    if chosen.ferramenta == "growth_between":
        return growth_between(
            session,
            municipio_id=municipio,
            cultura_id=cultura_id,
            variavel=variavel,
            ano_inicio=inicio if inicio is not None else YEAR_MIN,
            ano_fim=fim if fim is not None else YEAR_MAX,
        )
    ano_consulta = ano if ano_assumido else intent.ano
    if chosen.ferramenta == "rank_municipios":
        return _mark(
            rank_municipios(
                session,
                cultura_id=cultura_id,
                variavel=variavel,
                top_n=intent.top_n,
                ordem=intent.ordem,
                ano=ano_consulta,
                ano_inicio=inicio,
                ano_fim=fim,
            )
        )
    if chosen.ferramenta == "compare_municipios":
        return _mark(
            compare_municipios(
                session,
                municipio_ids=list(intent.municipio_ids),
                cultura_id=cultura_id,
                variavel=variavel,
                ano=ano_consulta,
                ano_inicio=inicio,
                ano_fim=fim,
            )
        )
    if chosen.ferramenta == "compare_culturas":
        return _mark(
            compare_culturas(
                session,
                municipio_id=municipio,
                cultura_ids=[culturas[slug] for slug in slugs],
                variavel=variavel,
                ano=ano_consulta,
                ano_inicio=inicio,
                ano_fim=fim,
            )
        )
    if chosen.ferramenta == "state_total":
        return state_total(
            session,
            cultura_id=cultura_id,
            variavel=variavel,
            ano=intent.ano,
            ano_inicio=inicio,
            ano_fim=fim,
        )
    if chosen.ferramenta == "share_of_state":
        return _mark(
            share_of_state(
                session,
                municipio_id=municipio,
                cultura_id=cultura_id,
                variavel=variavel,
                ano=ano if ano is not None else YEAR_MAX,
            )
        )
    if chosen.ferramenta == "cluster_of":
        return cluster_of(session, municipio_id=municipio, cultura_id=cultura_id)
    if chosen.ferramenta == "cluster_peers":
        return cluster_peers(session, municipio_id=municipio, cultura_id=cultura_id)
    if chosen.ferramenta == "cluster_profile":
        assignment = cluster_of(session, municipio_id=municipio, cultura_id=cultura_id)
        if assignment.vazio or not assignment.linhas:
            return assignment
        raw_cluster = assignment.linhas[0]["cluster_id"]
        if isinstance(raw_cluster, bool) or not isinstance(raw_cluster, int):
            return assignment
        return cluster_profile(session, cultura_id=cultura_id, cluster_id=raw_cluster)
    if chosen.ferramenta == "compare_cv":
        return compare_cv(
            session,
            municipio_ids=list(intent.municipio_ids),
            cultura_id=cultura_id,
        )
    if chosen.ferramenta == "forecast_vs_actual":
        return _mark(
            forecast_vs_actual(
                session,
                municipio_id=municipio,
                cultura_id=cultura_id,
                ano=ano if ano is not None else YEAR_MAX,
            )
        )
    if chosen.ferramenta == "coverage":
        return coverage(session, municipio_id=municipio, cultura_id=cultura_id)
    return None
