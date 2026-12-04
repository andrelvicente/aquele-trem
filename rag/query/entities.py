"""Entity resolution: detect municipalities and crops mentioned in a question."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Final

PREFERRED_STATE: Final[str] = "MG"

# Order matters: more specific aliases first (arábica/canephora before generic café).
CULTURA_ALIASES: Final[tuple[tuple[str, tuple[str, ...]], ...]] = (
    ("cafe_arabica", ("cafe arabica", "arabica")),
    ("cafe_canephora", ("cafe canephora", "canephora", "conilon", "robusta")),
    ("cafe", ("cafe",)),
    ("cana_de_acucar", ("cana de acucar", "cana-de-acucar", "cana")),
    ("milho", ("milho",)),
    ("soja", ("soja",)),
)


@dataclass(frozen=True)
class MunicipioRef:
    """Minimal municipality reference used for name matching."""

    id: int
    nome: str
    estado: str


@dataclass(frozen=True)
class ResolvedEntities:
    """Entities detected in a natural-language question."""

    municipio_ids: tuple[int, ...] = field(default_factory=tuple)
    cultura_slugs: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_empty(self) -> bool:
        """Return True when no entity was detected."""
        return not self.municipio_ids and not self.cultura_slugs


def normalize_text(text: str) -> str:
    """Lowercase, strip accents and collapse non-alphanumerics into single spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


def _find_term(haystack: str, term: str) -> re.Match[str] | None:
    """Find a whole-word occurrence of ``term`` in the normalized haystack."""
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack)


def _mask_span(text: str, match: re.Match[str]) -> str:
    """Blank out a matched span so shorter names cannot re-match inside it."""
    return text[: match.start()] + " " * (match.end() - match.start()) + text[match.end() :]


def resolve_cultura_slugs(
    query: str,
    available_slugs: Iterable[str] | None = None,
) -> tuple[str, ...]:
    """Return crop slugs mentioned in the query (most specific alias wins)."""
    normalized = normalize_text(query)
    allowed = set(available_slugs) if available_slugs is not None else None
    found: list[str] = []
    for slug, aliases in CULTURA_ALIASES:
        if allowed is not None and slug not in allowed:
            continue
        for alias in aliases:
            match = _find_term(normalized, normalize_text(alias))
            if match:
                found.append(slug)
                normalized = _mask_span(normalized, match)
                break
    # A specific coffee variant supersedes the generic "café" (total) mention.
    if "cafe" in found and {"cafe_arabica", "cafe_canephora"} & set(found):
        found.remove("cafe")
    return tuple(found)


def resolve_municipio_ids(
    query: str,
    municipios: Iterable[MunicipioRef],
) -> tuple[int, ...]:
    """Return municipality ids whose names appear in the query.

    Longest names are matched first and their spans masked, so "Uberlândia" does not
    also match "Uberaba"-like prefixes or shorter names contained within. When the
    same name exists in several states, the preferred state (MG) wins.
    """
    by_name: dict[str, list[MunicipioRef]] = {}
    for ref in municipios:
        by_name.setdefault(normalize_text(ref.nome), []).append(ref)

    normalized = normalize_text(query)
    found: list[int] = []
    for name in sorted(by_name, key=len, reverse=True):
        if not name:
            continue
        match = _find_term(normalized, name)
        if not match:
            continue
        refs = by_name[name]
        preferred = [r for r in refs if r.estado == PREFERRED_STATE]
        found.extend(r.id for r in (preferred or refs))
        normalized = _mask_span(normalized, match)
    return tuple(found)


def resolve_entities(
    query: str,
    municipios: Iterable[MunicipioRef],
    cultura_slugs: Iterable[str] | None = None,
) -> ResolvedEntities:
    """Detect municipalities and crops mentioned in ``query``."""
    return ResolvedEntities(
        municipio_ids=resolve_municipio_ids(query, municipios),
        cultura_slugs=resolve_cultura_slugs(query, cultura_slugs),
    )


def slug_to_id(slugs: Iterable[str], catalog: Mapping[str, int]) -> list[int]:
    """Map crop slugs to ids using a slug → id catalog."""
    return [catalog[slug] for slug in slugs if slug in catalog]


def resolve_out_of_scope_names(
    query: str,
    nomes_fora_mg: Iterable[str],
) -> tuple[str, ...]:
    """Return normalized names that exist only outside MG and appear in the query.

    Matching is exact (whole word, accent-insensitive). Fuzzy matching is intentionally
    not applied here: a typo must not turn a Minas Gerais question into an out-of-scope one.
    """
    normalized = normalize_text(query)
    found: list[str] = []
    names = {normalize_text(item) for item in nomes_fora_mg if item}
    for name in sorted(names, key=len, reverse=True):
        match = _find_term(normalized, name)
        if not match:
            continue
        found.append(name)
        normalized = _mask_span(normalized, match)
    return tuple(found)
