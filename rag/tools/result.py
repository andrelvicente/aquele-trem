"""Provenance wrapper returned by every parameterized RAG tool."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

VariavelNome = Literal[
    "area_plantada",
    "area_colhida",
    "quantidade_produzida",
    "rendimento_medio",
    "valor_producao",
]

UNIDADES: dict[str, str] = {
    "quantidade_produzida": "t",
    "area_plantada": "ha",
    "area_colhida": "ha",
    "rendimento_medio": "kg/ha",
    "valor_producao": "mil R$",
}


@dataclass(frozen=True, slots=True)
class ToolResult:
    """Rows plus the filters that produced them. Numbers in answers come from here."""

    ferramenta: str
    colunas: tuple[str, ...]
    linhas: tuple[Mapping[str, Any], ...]
    unidade: str
    proveniencia: dict[str, object]
    vazio: bool
    nota: str | None = None

    def valores_numericos(self) -> set[float]:
        """Return every finite number stored in the rows, for the fidelity check."""
        found: set[float] = set()
        for row in self.linhas:
            for value in row.values():
                if isinstance(value, bool) or not isinstance(value, int | float):
                    continue
                found.add(float(value))
        return found
