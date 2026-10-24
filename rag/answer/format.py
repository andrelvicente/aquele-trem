"""Portuguese number formatting shared by documents and answers."""

from __future__ import annotations


def format_number(value: float | None, *, decimals: int = 0) -> str:
    """Format a number with Brazilian separators. Missing values become ``n/d``."""
    if value is None:
        return "n/d"
    if decimals == 0:
        return f"{value:,.0f}".replace(",", ".")
    rendered = f"{value:,.{decimals}f}"
    return rendered.replace(",", "X").replace(".", ",").replace("X", ".")


def format_pct(value: float | None) -> str:
    """Format a ratio (0.032) as a signed percentage (``+3,2%``)."""
    if value is None:
        return "n/d"
    return f"{value * 100:+.1f}%".replace(".", ",")
