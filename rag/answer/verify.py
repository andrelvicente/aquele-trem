"""Check that a narrative does not introduce numbers or municipalities."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rag.query.entities import normalize_text

_NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")
_DENIALS: tuple[str, ...] = (
    "nao ha numero",
    "nao ha dados",
    "nao ha informac",
    "nao incluem",
    "nao fornece",
    "nao posso",
    "nao esta disponivel",
    "nao estao disponiveis",
)


@dataclass(frozen=True, slots=True)
class VerifyReport:
    """Result of comparing a narrative with the deterministic answer."""

    ok: bool
    motivo: str | None = None


def _parse_number(token: str) -> float | None:
    """Parse a Portuguese number. Dots group thousands; the comma is the decimal mark."""
    if "." in token and "," in token:
        token = token.replace(".", "").replace(",", ".")
    elif "," in token:
        token = token.replace(",", ".")
    elif "." in token:
        token = token.replace(".", "")
    try:
        return float(token)
    except ValueError:
        return None


def _numbers(text: str) -> list[float]:
    found: list[float] = []
    for match in _NUMBER.finditer(text):
        number = _parse_number(match.group(0))
        if number is not None:
            found.append(number)
    return found


def _close(number: float, allowed: list[float]) -> bool:
    return any(abs(number - candidate) <= 0.5 for candidate in allowed)


def _denies_data(text: str) -> bool:
    """Return True when the text claims the requested figures are unavailable."""
    normalized = normalize_text(text)
    return any(phrase in normalized for phrase in _DENIALS)


def verify_numbers(
    answer: str,
    reference: str,
    *,
    allowed_names: tuple[str, ...] = (),
    catalog_names: tuple[str, ...] = (),
) -> VerifyReport:
    """Accept an answer whose numbers already appear in the tool render.

    Years from 2000 to 2025 are allowed even when the render does not repeat them.
    A municipality name from the catalog that is not in the tool rows fails the check.
    A narrative that denies the figures is rejected when the render contains numbers.
    """
    if _denies_data(answer) and not _denies_data(reference) and reference.strip():
        return VerifyReport(ok=False, motivo="narrativa recusa a resposta da ferramenta")

    allowed = _numbers(reference)
    for number in _numbers(answer):
        if 2000 <= number <= 2025 and number == int(number):
            continue
        if not _close(number, allowed):
            return VerifyReport(ok=False, motivo=f"número fora dos fatos: {number}")

    allowed_norm = {normalize_text(name) for name in allowed_names if name}
    normalized_answer = normalize_text(answer)
    for name in catalog_names:
        token = normalize_text(name)
        if len(token) < 4 or token in allowed_norm:
            continue
        if re.search(rf"\b{re.escape(token)}\b", normalized_answer):
            return VerifyReport(ok=False, motivo=f"município fora dos fatos: {name}")
    return VerifyReport(ok=True)


VECTOR_REJECTION = "Não foi possível confirmar os números dessa resposta nos documentos."


def grounded_narrative(
    narrative: str,
    reference: str,
    *,
    allowed_names: tuple[str, ...] = (),
    catalog_names: tuple[str, ...] = (),
) -> tuple[str, bool]:
    """Return the narrative only when every number and municipality is in the reference."""
    check = verify_numbers(
        narrative,
        reference,
        allowed_names=allowed_names,
        catalog_names=catalog_names,
    )
    if check.ok:
        return narrative, True
    return VECTOR_REJECTION, False
