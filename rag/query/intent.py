"""Deterministic intent parsing for agricultural questions about Minas Gerais."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field
from rapidfuzz import fuzz, process

from etl.constants import YEAR_MAX, YEAR_MIN
from rag.query.entities import (
    CULTURA_ALIASES,
    MunicipioRef,
    _find_term,
    _mask_span,
    normalize_text,
    resolve_cultura_slugs,
    resolve_municipio_ids,
    resolve_out_of_scope_names,
)

IntentName = Literal[
    "valor_pontual",
    "serie",
    "variacao",
    "ranking",
    "comparacao_municipios",
    "comparacao_culturas",
    "total_estado",
    "participacao",
    "cluster",
    "estabilidade",
    "previsao",
    "cobertura",
    "glossario",
    "fora_escopo",
    "desconhecida",
]
Variavel = Literal[
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
]

DEFAULT_VARIAVEL: Variavel = "quantidade_produzida"
FUZZY_ACCEPT = 90
FUZZY_SUGGEST = 75
MAX_TOP_N = 50

_NOT_PLACE = frozenset(
    {
        "maior",
        "maiores",
        "menor",
        "menores",
        "produtor",
        "produtores",
        "produtiva",
        "produtivas",
        "produtivo",
        "produtivos",
        "produz",
        "produzem",
        "produziu",
        "producao",
        "cidade",
        "cidades",
        "mais",
        "minas",
        "gerais",
        "estado",
        "ranking",
        "historico",
        "serie",
        "total",
        "cluster",
        "previsao",
        "municipio",
        "municipios",
        "cultura",
        "culturas",
        "ano",
        "anos",
        "top",
    }
)

_STOPWORDS = frozenset(
    {
        "de",
        "da",
        "do",
        "em",
        "e",
        "a",
        "o",
        "os",
        "as",
        "no",
        "na",
        "para",
        "com",
        "qual",
        "quais",
        "foi",
        "um",
        "uma",
        "que",
        "por",
        "se",
    }
)

# First match wins. Production is last because it is also the default.
_VARIAVEL_ALIASES: tuple[tuple[Variavel, tuple[str, ...]], ...] = (
    ("rendimento_medio", ("rendimento", "produtividade", "kg por hectare", "kg ha")),
    ("area_plantada", ("areas plantadas", "area plantada", "hectares plantados", "plantio")),
    ("area_colhida", ("areas colhidas", "area colhida", "colheita em hectares")),
    ("valor_producao", ("faturamento", "receita", "valor", "reais")),
    ("quantidade_produzida", ("producao", "toneladas", "produziu", "colheu")),
)

_DEFINITIONAL = (
    "o que e",
    "o que significa",
    "significa",
    "como e calculado",
    "como funciona",
    "metodologia",
    "limitacao",
    "limitacoes",
)
_GLOSSARY_TERMS = (
    "cagr",
    "coeficiente de variacao",
    "k means",
    "kmeans",
    "xgboost",
    "dbscan",
    "silhueta",
    "backtest",
)
_OUT_OF_SCOPE = (
    "clima",
    "chuva",
    "chover",
    "preco",
    "precos",
    "mercado",
    "exportacao",
    "temperatura",
    "seca",
    "melhor lugar para plantar",
    "devo plantar",
    "sao paulo",
    "rio de janeiro",
    "espirito santo",
)


class IntentCatalog(BaseModel):
    """In-memory reference data used by the deterministic parser."""

    model_config = {"frozen": True}

    municipios: tuple[MunicipioRef, ...] = ()
    nomes_fora_mg: tuple[str, ...] = ()
    cultura_slugs: tuple[str, ...] | None = None


class QueryIntent(BaseModel):
    """Structured reading of one user question."""

    intent: IntentName
    municipio_ids: tuple[int, ...] = ()
    cultura_slugs: tuple[str, ...] = ()
    variavel: Variavel = DEFAULT_VARIAVEL
    ano: int | None = None
    ano_inicio: int | None = None
    ano_fim: int | None = None
    top_n: int = 10
    ordem: Literal["desc", "asc"] = "desc"
    confianca: float
    precisa_esclarecer: bool = False
    sugestoes: tuple[str, ...] = ()
    nomes_fora_escopo: tuple[str, ...] = ()
    termos_glossario: tuple[str, ...] = ()
    narrativa: bool = False
    cluster_vista: Literal["of", "peers", "profile"] = "of"
    variavel_explicita: bool = Field(default=False, exclude=True)


def _mask_names(text: str, names: tuple[str, ...] | list[str]) -> str:
    """Blank every whole-word occurrence of the given normalized names."""
    masked = text
    for name in sorted({item for item in names if item}, key=len, reverse=True):
        while True:
            match = _find_term(masked, name)
            if match is None:
                break
            masked = _mask_span(masked, match)
    return masked


def _content_tokens(text: str) -> list[str]:
    """Return tokens that are not Portuguese stopwords."""
    return [token for token in text.split() if token not in _STOPWORDS]


def _fuzzy_municipalities(
    text: str,
    municipios: tuple[MunicipioRef, ...],
    already: tuple[int, ...],
) -> tuple[tuple[int, ...], tuple[str, ...], int]:
    """Match municipality typos on the text that exact resolution left behind.

    Returns accepted ids, display-name suggestions, and how many fuzzy accepts occurred.
    """
    by_name: dict[str, list[MunicipioRef]] = {}
    for ref in municipios:
        by_name.setdefault(normalize_text(ref.nome), []).append(ref)
    if not by_name:
        return (), (), 0

    taken = set(already)
    tokens = _content_tokens(text)
    choices = list(by_name)
    candidates: list[tuple[float, int, int, str]] = []
    for size in (4, 3, 2, 1):
        if size > len(tokens):
            continue
        for start in range(len(tokens) - size + 1):
            chunk = tokens[start : start + size]
            if any(token in _NOT_PLACE for token in chunk):
                continue
            window = " ".join(chunk)
            if len(window) < 5:
                continue
            found = process.extractOne(
                window,
                choices,
                scorer=fuzz.ratio,
                score_cutoff=FUZZY_SUGGEST,
            )
            if found is None:
                continue
            name, score, _index = found
            candidates.append((float(score), size, start, str(name)))

    # Prefer the closer name when a longer window (for example "patrocino 2020") scores worse.
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    used = [False] * len(tokens)
    accepted: list[int] = []
    suggestions: list[str] = []
    fuzzy_hits = 0
    for score, size, start, name in candidates:
        if any(used[start : start + size]):
            continue
        refs = [ref for ref in by_name[name] if ref.id not in taken]
        if not refs:
            continue
        for offset in range(size):
            used[start + offset] = True
        if score >= FUZZY_ACCEPT:
            accepted.extend(ref.id for ref in refs)
            taken.update(ref.id for ref in refs)
            fuzzy_hits += 1
        else:
            suggestions.append(refs[0].nome)
    return tuple(accepted), tuple(dict.fromkeys(suggestions)), fuzzy_hits


def _resolve_variavel(text: str) -> tuple[Variavel, bool]:
    """Return the PAM variable named in the question, and whether one was named."""
    for variavel, aliases in _VARIAVEL_ALIASES:
        for alias in aliases:
            if _find_term(text, alias):
                return variavel, True
    return DEFAULT_VARIAVEL, False


def _year_out_of_range(year: int) -> bool:
    return year < YEAR_MIN or year > YEAR_MAX


def _parse_time(text: str) -> tuple[int | None, int | None, int | None, bool]:
    """Return (ano, ano_inicio, ano_fim, needs_clarification)."""
    last_n = re.search(r"\bultimos\s+(\d{1,2})\s+anos\b", text)
    if last_n:
        count = int(last_n.group(1))
        start = YEAR_MAX - count + 1
        return None, max(YEAR_MIN, start), YEAR_MAX, start < YEAR_MIN

    if re.search(r"\b(ultima safra|ultimo ano|ano atual|safra atual)\b", text):
        return YEAR_MAX, None, None, False

    since = re.search(r"\b(?:desde|a partir de)\s+(20[0-2]\d)\b", text)
    if since:
        year = int(since.group(1))
        return None, year, YEAR_MAX, _year_out_of_range(year)

    before = re.search(r"\bantes de\s+(20[0-2]\d)\b", text)
    if before:
        year = int(before.group(1))
        end = year - 1
        return None, YEAR_MIN, end, _year_out_of_range(year) or end < YEAR_MIN

    after = re.search(r"\bdepois de\s+(20[0-2]\d)\b", text)
    if after:
        year = int(after.group(1))
        start = year + 1
        return None, start, YEAR_MAX, _year_out_of_range(year) or start > YEAR_MAX

    span = re.search(r"\b(?:de|entre)\s+(20[0-2]\d)\s+(?:a|e)\s+(20[0-2]\d)\b", text)
    if span:
        start, end = sorted((int(span.group(1)), int(span.group(2))))
        return None, start, end, _year_out_of_range(start) or _year_out_of_range(end)

    years = [int(item) for item in re.findall(r"\b(20[0-2]\d)\b", text)][:2]
    if len(years) == 2:
        start, end = sorted(years)
        return None, start, end, _year_out_of_range(start) or _year_out_of_range(end)
    if len(years) == 1:
        year = years[0]
        return year, None, None, _year_out_of_range(year)
    return None, None, None, False


def _parse_top_n(text: str) -> tuple[int, Literal["desc", "asc"]]:
    """Return ranking size and direction. Defaults are top 10, descending."""
    menor = re.search(r"\b(menor|menores|piores)\b|\bmenos\s+produtiv", text)
    ordem: Literal["desc", "asc"] = "asc" if menor else "desc"
    match = re.search(r"\btop\s+(\d{1,2})\b", text)
    if match is None:
        match = re.search(r"\b(\d{1,2})\s+(?:maiores|menores|primeiros)\b", text)
    if match is None:
        return 10, ordem
    return min(MAX_TOP_N, max(1, int(match.group(1)))), ordem


def _glossary_terms(text: str) -> tuple[str, ...]:
    found = [term for term in _GLOSSARY_TERMS if _find_term(text, term)]
    return tuple(found)


def _is_definitional(text: str) -> bool:
    return any(_find_term(text, phrase) or phrase in text for phrase in _DEFINITIONAL)


def _is_out_of_scope(text: str, *, years: list[int]) -> bool:
    if any(_find_term(text, phrase) or phrase in text for phrase in _OUT_OF_SCOPE):
        return True
    future_words = re.search(r"\b(vai|sera|proximo|proximos|ano que vem)\b", text)
    mentions_future = any(year >= 2026 for year in years) or "ano que vem" in text
    return bool(future_words and mentions_future)


def _operational(text: str) -> bool:
    return bool(
        re.search(
            r"\b(previsao|previsto|ranking|maior|maiores|menor|menores|top|"
            r"cluster|agrupamento|producao|rendimento|valor|area)\b",
            text,
        )
    )


def _detect_intent(
    text: str,
    *,
    municipio_ids: tuple[int, ...],
    cultura_slugs: tuple[str, ...],
    ano: int | None,
    ano_inicio: int | None,
    out_of_scope: bool,
) -> IntentName:
    """Classify the question. First matching family wins."""
    if out_of_scope:
        return "fora_escopo"
    definitional = _is_definitional(text)
    glossary = _glossary_terms(text)
    if definitional or (glossary and not _operational(text)):
        return "glossario"
    if re.search(r"\b(previsao|previsto|prever|xgboost|erro)\b", text) and not definitional:
        return "previsao"
    if re.search(
        r"\b(cluster|agrupamento|semelhantes|parecem|parece com|pares do cluster)\b",
        text,
    ) or (re.search(r"\b(grupo|pares)\b", text) and re.search(r"\bcluster\b", text)):
        return "cluster"
    if re.search(r"\bcluster\b", text):
        return "cluster"
    if re.search(r"\b(anos sem|tem dados|primeiro ano|ultimo ano com|registra|cobertura)\b", text):
        return "cobertura"
    if re.search(r"\b(participacao|percentual|fatia)\b", text) or "do estado" in text:
        return "participacao"
    if not municipio_ids and re.search(
        r"\b(total de minas|em minas|no estado|soma|em mg|minas gerais)\b", text
    ):
        return "total_estado"
    if re.search(
        r"\b(maior|maiores|top|ranking|lider|menor|menores)\b"
        r"|\bmais\s+produtiv|\bmenos\s+produtiv"
        r"|\bque\s+mais\s+produz|\bproduz(?:em|e|iu)?\s+mais\b",
        text,
    ):
        return "ranking"
    if re.search(r"\b(estavel|estabilidade|oscila|oscilacao)\b", text):
        return "estabilidade"
    if re.search(r"\b(ja produzi|o que ja)\b", text):
        return "serie"
    if len(municipio_ids) >= 2:
        return "comparacao_municipios"
    if len(municipio_ids) == 1 and len(cultura_slugs) >= 2:
        return "comparacao_culturas"
    has_span = ano_inicio is not None
    if re.search(r"\b(cresceu|caiu|variacao|aumentou|diminuiu|diferenca|variou|mudou)\b", text):
        return "variacao"
    if has_span and re.search(r"\bevolucao\b", text):
        return "variacao"
    if has_span or re.search(r"\b(evolucao|historico|ao longo|serie)\b", text):
        return "serie"
    if municipio_ids and cultura_slugs:
        return "valor_pontual"
    return "desconhecida"


def _inherit(intent: QueryIntent, previous: QueryIntent | None) -> QueryIntent:
    """Fill empty slots from the previous turn and reuse its intent on a short follow-up."""
    if previous is None:
        return intent
    new_slot = False
    municipio_ids = intent.municipio_ids
    cultura_slugs = intent.cultura_slugs
    variavel = intent.variavel
    ano = intent.ano
    ano_inicio = intent.ano_inicio
    ano_fim = intent.ano_fim

    if municipio_ids:
        new_slot = municipio_ids != previous.municipio_ids
    else:
        municipio_ids = previous.municipio_ids
    if cultura_slugs:
        new_slot = new_slot or cultura_slugs != previous.cultura_slugs
    else:
        cultura_slugs = previous.cultura_slugs
    if intent.variavel_explicita:
        new_slot = True
    else:
        variavel = previous.variavel
    if ano is not None or ano_inicio is not None:
        new_slot = True
    else:
        ano = previous.ano
        ano_inicio = previous.ano_inicio
        ano_fim = previous.ano_fim

    resolved = intent.intent
    if resolved == "desconhecida" and new_slot and previous.intent != "desconhecida":
        resolved = previous.intent

    return intent.model_copy(
        update={
            "intent": resolved,
            "municipio_ids": municipio_ids,
            "cultura_slugs": cultura_slugs,
            "variavel": variavel,
            "ano": ano,
            "ano_inicio": ano_inicio,
            "ano_fim": ano_fim,
        }
    )


def parse_intent(
    question: str,
    catalog: IntentCatalog,
    previous: QueryIntent | None = None,
) -> QueryIntent:
    """Parse a question into entities, variable, period and intent.

    Exact municipality and crop matches win over fuzzy matches. A score between 75 and
    89 does not select the municipality; it asks the user to confirm. Names that exist
    only outside Minas Gerais mark the question as out of scope when no MG municipality
    was accepted.
    """
    normalized = normalize_text(question)
    cultura_slugs = resolve_cultura_slugs(question, catalog.cultura_slugs)
    municipio_ids = resolve_municipio_ids(question, catalog.municipios)
    matched_names = [
        normalize_text(ref.nome) for ref in catalog.municipios if ref.id in set(municipio_ids)
    ]
    alias_hits = [
        normalize_text(alias)
        for slug, aliases in CULTURA_ALIASES
        if slug in cultura_slugs
        for alias in aliases
        if _find_term(normalized, normalize_text(alias))
    ]
    remaining = _mask_names(normalized, [*matched_names, *alias_hits])
    fuzzy_ids, suggestions, fuzzy_hits = _fuzzy_municipalities(
        remaining, catalog.municipios, municipio_ids
    )
    municipio_ids = tuple(dict.fromkeys((*municipio_ids, *fuzzy_ids)))

    nomes_fora = resolve_out_of_scope_names(question, catalog.nomes_fora_mg)
    if nomes_fora and not municipio_ids:
        suggestions = ()

    variavel, variavel_explicita = _resolve_variavel(normalized)
    ano, ano_inicio, ano_fim, ano_fora = _parse_time(normalized)
    top_n, ordem = _parse_top_n(normalized)
    years = [int(item) for item in re.findall(r"\b(20[0-2]\d)\b", normalized)]
    out_of_scope = _is_out_of_scope(normalized, years=years) or bool(
        nomes_fora and not municipio_ids
    )
    intent_name = _detect_intent(
        normalized,
        municipio_ids=municipio_ids,
        cultura_slugs=cultura_slugs,
        ano=ano,
        ano_inicio=ano_inicio,
        out_of_scope=out_of_scope,
    )
    precisa = ano_fora or bool(suggestions)
    if ano_fora and intent_name not in {"fora_escopo", "glossario"}:
        precisa = True

    confianca = 1.0
    if intent_name == "desconhecida":
        confianca -= 0.3
    confianca -= 0.2 * fuzzy_hits
    if precisa:
        confianca = 0.0
    confianca = max(0.0, min(1.0, confianca))

    parsed = QueryIntent(
        intent=intent_name,
        municipio_ids=municipio_ids,
        cultura_slugs=cultura_slugs,
        variavel=variavel,
        ano=ano,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        top_n=top_n,
        ordem=ordem,
        confianca=confianca,
        precisa_esclarecer=precisa,
        sugestoes=suggestions,
        nomes_fora_escopo=nomes_fora,
        termos_glossario=_glossary_terms(normalized) if intent_name == "glossario" else (),
        narrativa=bool(re.search(r"\b(por que|porque|perfil|explique)\b", normalized)),
        cluster_vista=(
            "peers"
            if re.search(r"\b(pares|semelhantes|parecem|parece com)\b", normalized)
            else "profile"
            if re.search(r"\bperfil\b", normalized)
            else "of"
        ),
        variavel_explicita=variavel_explicita,
    )
    inherited = _inherit(parsed, previous)
    if inherited.intent != parsed.intent and inherited.confianca > 0:
        inherited = inherited.model_copy(update={"confianca": min(inherited.confianca, 0.8)})
    return inherited
