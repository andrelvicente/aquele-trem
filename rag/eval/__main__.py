"""Evaluate the parser (no database) and, optionally, the SQL tools."""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from rag.eval.golden import GOLDEN_PATH, load_golden
from rag.query.entities import MunicipioRef
from rag.query.intent import IntentCatalog, QueryIntent, parse_intent
from rag.query.router import execute, route

_EXTRA = (
    MunicipioRef(id=9001, nome="Uberlândia", estado="MG"),
    MunicipioRef(id=9002, nome="Uberaba", estado="MG"),
    MunicipioRef(id=9003, nome="Patrocínio", estado="MG"),
    MunicipioRef(id=9004, nome="Unaí", estado="MG"),
    MunicipioRef(id=9005, nome="Varginha", estado="MG"),
    MunicipioRef(id=9006, nome="Ubá", estado="MG"),
    MunicipioRef(id=9007, nome="Ouro Fino", estado="MG"),
)
_FORA = ("Campinas", "São Paulo", "Rio de Janeiro")
REPORT_PATH = Path("data/processed/rag/eval_report.json")
EXTERNAS_PATH = Path("docs/cp6-rag/externas/perguntas.txt")


def _catalog() -> IntentCatalog:
    return IntentCatalog(municipios=_EXTRA, nomes_fora_mg=_FORA)


def _names_by_id() -> dict[int, str]:
    return {item.id: item.nome for item in _EXTRA}


def _intent_from_gold(record: dict[str, Any], names: dict[str, int]) -> QueryIntent:
    entidades = record["entidades"]
    return QueryIntent(
        intent=record["intent"],
        municipio_ids=tuple(names[nome] for nome in entidades["municipios"] if nome in names),
        cultura_slugs=tuple(entidades["culturas"]),
        variavel=entidades["variavel"],
        ano=entidades["ano"],
        ano_inicio=entidades["ano_inicio"],
        ano_fim=entidades["ano_fim"],
        top_n=entidades["top_n"],
        confianca=1.0,
    )


def _f1(gold: set[str], pred: set[str]) -> float:
    if not gold and not pred:
        return 1.0
    if not gold or not pred:
        return 0.0
    true_positive = len(gold & pred)
    precision = true_positive / len(pred)
    recall = true_positive / len(gold)
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def evaluate_parser(records: list[dict[str, Any]]) -> dict[str, float]:
    """Score intent, entities, variable and period. No database and no LLM."""
    catalog = _catalog()
    by_name = {item.nome: item.id for item in _EXTRA}
    by_id = _names_by_id()
    by_record = {record["id"]: record for record in records}
    intent_hits = 0
    variable_hits = 0
    period_hits = 0
    f1_sum = 0.0

    for record in records:
        previous = None
        parent_id = record.get("anterior")
        if isinstance(parent_id, str) and parent_id in by_record:
            previous = _intent_from_gold(by_record[parent_id], by_name)
        parsed = parse_intent(record["pergunta"], catalog, previous=previous)
        entidades = record["entidades"]
        if parsed.intent == record["intent"]:
            intent_hits += 1
        if parsed.variavel == entidades["variavel"]:
            variable_hits += 1
        same_period = (
            parsed.ano == entidades["ano"]
            and parsed.ano_inicio == entidades["ano_inicio"]
            and parsed.ano_fim == entidades["ano_fim"]
        )
        if same_period:
            period_hits += 1
        gold = {f"m:{nome}" for nome in entidades["municipios"]}
        gold.update(f"c:{slug}" for slug in entidades["culturas"])
        predicted_names = {by_id[item] for item in parsed.municipio_ids if item in by_id}
        pred = {f"m:{nome}" for nome in predicted_names}
        pred.update(f"c:{slug}" for slug in parsed.cultura_slugs)
        f1_sum += _f1(gold, pred)

    total = len(records) or 1
    return {
        "n": float(len(records)),
        "intent_accuracy": intent_hits / total,
        "entity_f1": f1_sum / total,
        "variable_accuracy": variable_hits / total,
        "period_accuracy": period_hits / total,
    }


def evaluate_tools(records: list[dict[str, Any]]) -> dict[str, float]:
    """Compare tool numbers with the SQL answer key. Requires PostgreSQL."""
    from sqlalchemy import text

    from db.session import get_session

    checked = 0
    hits = 0
    csv_checked = 0
    csv_hits = 0
    with get_session() as session:
        for record in records:
            sql = record.get("gabarito_sql")
            if not isinstance(sql, str):
                continue
            parsed = parse_intent(record["pergunta"], _catalog_from_db(session))
            result = execute(session, parsed, route(parsed))
            params = record.get("gabarito_params")
            bound = params if isinstance(params, dict) else {}
            expected = session.execute(text(sql), bound).all()
            checked += 1
            field = record.get("gabarito_campo")
            campo = field if isinstance(field, str) else "valor"
            if result is not None and _matches(result.linhas, list(expected), field=campo):
                hits += 1
            if record.get("gabarito_csv"):
                csv_checked += 1
                if _matches_parquet(record, list(expected)):
                    csv_hits += 1
    return {
        "tools_checked": float(checked),
        "tools_accuracy": (hits / checked) if checked else 0.0,
        "csv_checked": float(csv_checked),
        "csv_accuracy": (csv_hits / csv_checked) if csv_checked else 0.0,
    }


def _catalog_from_db(session: object) -> IntentCatalog:
    from sqlalchemy import select

    from db.models import Municipio
    from rag.query.entities import PREFERRED_STATE, normalize_text

    rows = list(session.scalars(select(Municipio)))  # type: ignore[attr-defined]
    mg = [
        MunicipioRef(id=row.id, nome=row.nome, estado=row.estado)
        for row in rows
        if row.estado == PREFERRED_STATE
    ]
    mg_names = {normalize_text(item.nome) for item in mg}
    fora = tuple(
        sorted(
            {
                row.nome
                for row in rows
                if row.estado != PREFERRED_STATE and normalize_text(row.nome) not in mg_names
            }
        )
    )
    return IntentCatalog(municipios=tuple(mg), nomes_fora_mg=fora)


def _first_number(row: object) -> float | None:
    cells: Sequence[object]
    if isinstance(row, Sequence) and not isinstance(row, str | bytes):
        cells = list(row)
    else:
        cells = (row,)
    for cell in cells:
        if cell is None or isinstance(cell, bool) or isinstance(cell, str):
            continue
        try:
            if isinstance(cell, bool) or not isinstance(cell, int | float | Decimal):
                continue
            number = float(cell)
        except (TypeError, ValueError):
            continue
        if number != number:  # NaN
            return None
        return number
    return None


def _matches(
    linhas: tuple[Mapping[str, Any], ...],
    expected: Sequence[object],
    *,
    field: str = "valor",
) -> bool:
    """True when tool values equal the first numeric cell of each SQL row."""
    tool_values: list[float | None] = []
    for row in linhas:
        value = row.get(field)
        if value is None:
            tool_values.append(None)
        elif isinstance(value, int | float) and not isinstance(value, bool):
            tool_values.append(float(value))
    sql_values = [_first_number(row) for row in expected]
    if len(tool_values) != len(sql_values):
        return False
    for got, want in zip(tool_values, sql_values, strict=True):
        if got is None or want is None:
            if got is not want:
                return False
            continue
        if abs(got - want) > 1e-6:
            return False
    return True


def _cell0(row: object) -> object:
    if isinstance(row, Sequence) and not isinstance(row, str | bytes) and len(row) > 0:
        return row[0]
    return None


def _matches_parquet(record: dict[str, Any], expected: Sequence[object]) -> bool:
    """Confirm the SQL answer against the processed PAM parquet, when it exists."""
    path = Path("data/processed/pam_sudeste.parquet")
    if not path.exists() or not expected:
        return False
    import pandas as pd

    frame = pd.read_parquet(path)
    entidades = record["entidades"]
    variavel = str(entidades["variavel"])
    if record["intent"] == "total_estado":
        subset = frame[
            (frame["estado"] == "MG")
            & (frame["cultura"] == entidades["culturas"][0])
            & (frame["ano"] == entidades["ano"])
        ]
        total = pd.to_numeric(subset[variavel], errors="coerce").sum(min_count=1)
        cell = _cell0(expected[0])
        if isinstance(cell, bool) or not isinstance(cell, int | float | Decimal):
            return False
        return abs(float(cell) - float(total)) <= 1e-4
    if not entidades["municipios"] or entidades["ano"] is None:
        return False
    subset = frame[
        (frame["estado"] == "MG")
        & (frame["municipio"] == entidades["municipios"][0])
        & (frame["cultura"] == entidades["culturas"][0])
        & (frame["ano"] == entidades["ano"])
    ]
    if subset.empty:
        return _cell0(expected[0]) is None
    raw = pd.to_numeric(subset.iloc[0][variavel], errors="coerce")
    cell = _cell0(expected[0])
    number = None if isinstance(cell, bool) else cell
    parsed: float | None
    if isinstance(number, int | float | Decimal):
        parsed = float(number)
        if parsed != parsed:
            parsed = None
    else:
        parsed = None
    cell_missing = cell is None or (parsed is None and isinstance(cell, int | float | Decimal))
    if pd.isna(raw) or cell_missing:
        return bool(pd.isna(raw)) and cell_missing
    if parsed is None:
        return False
    return abs(parsed - float(raw)) <= 1e-4


def evaluate_retrieval(records: list[dict[str, Any]]) -> dict[str, float]:
    """hit@5 for glossary questions: a glossary document must appear in the top 5."""
    from db.session import get_session
    from rag.query.retriever import DocumentoRagRetriever

    vector_records = [record for record in records if record.get("intent") == "glossario"]
    hits = 0
    with get_session() as session:
        retriever = DocumentoRagRetriever(session)
        for record in vector_records:
            retriever.bind_intent(parse_intent(record["pergunta"], _catalog()))
            nodes = retriever.retrieve(record["pergunta"])
            top = nodes[:5]
            if any(node.node.metadata.get("doc_tipo") == "glossario" for node in top):
                hits += 1
    total = len(vector_records)
    return {
        "retrieval_n": float(total),
        "hit_at_5": (hits / total) if total else 0.0,
    }


def evaluate_e2e(records: list[dict[str, Any]], *, limit: int = 40) -> dict[str, Any]:
    """Ask a sample through the engine and measure numeric fidelity. Not for CI."""
    import time
    from datetime import date

    from db.session import get_session
    from rag.answer.render import render_answer
    from rag.answer.verify import verify_numbers
    from rag.config import get_rag_settings
    from rag.query.engine import RAGQueryEngine

    settings = get_rag_settings()
    sample = [record for record in records if isinstance(record.get("gabarito_sql"), str)][:limit]
    latencies: list[float] = []
    checked = 0
    faithful = 0
    fallbacks = 0
    with get_session() as session:
        engine = RAGQueryEngine(session, settings=settings)
        catalog_names = tuple(item.nome for item in engine._catalog().municipios)
        for record in sample:
            started = time.perf_counter()
            response = engine.ask(record["pergunta"])
            latencies.append((time.perf_counter() - started) * 1000)
            if response.modo != "ferramenta" or response.facts is None or response.intent is None:
                continue
            checked += 1
            if "narrativa omitida" in response.answer:
                fallbacks += 1
            reference = render_answer(response.intent, response.facts)
            allowed = tuple(
                str(row["municipio"]) for row in response.facts.linhas if row.get("municipio")
            )
            if verify_numbers(
                response.answer,
                reference,
                allowed_names=allowed,
                catalog_names=catalog_names,
            ).ok:
                faithful += 1
    latencies.sort()

    def _percentile(rank: float) -> float:
        if not latencies:
            return 0.0
        index = min(len(latencies) - 1, int(round(rank * (len(latencies) - 1))))
        return latencies[index]

    return {
        "e2e_n": checked,
        "e2e_fidelity": (faithful / checked) if checked else 0.0,
        "e2e_fallbacks": fallbacks,
        "e2e_latency_p50_ms": _percentile(0.50),
        "e2e_latency_p95_ms": _percentile(0.95),
        "e2e_model": settings.resolved_llm_model,
        "e2e_date": date.today().isoformat(),
    }


def _write(report: dict[str, Any]) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


def main() -> None:
    """CLI: --parser, --tools, --retrieval, or a combination."""
    parser = argparse.ArgumentParser(description="Evaluate RAG intent, tools and retrieval.")
    parser.add_argument("--parser", action="store_true")
    parser.add_argument("--tools", action="store_true")
    parser.add_argument("--retrieval", action="store_true")
    parser.add_argument("--e2e", action="store_true", help="Sample of 40 questions. Not for CI.")
    parser.add_argument("--golden", type=Path, default=GOLDEN_PATH)
    args = parser.parse_args()
    records = load_golden(args.golden)
    externas_n = 0
    if EXTERNAS_PATH.is_file():
        externas_n = sum(
            1
            for line in EXTERNAS_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        )
    report: dict[str, Any] = {
        "n_golden": len(records),
        "gabarito_autoria": (
            "Rótulos e SQL escritos no projeto. Não há segundo anotador. "
            "O acordo com o gabarito não é generalização."
        ),
        "externas_arquivo": str(EXTERNAS_PATH),
        "externas_bytes": EXTERNAS_PATH.stat().st_size if EXTERNAS_PATH.is_file() else 0,
        "externas_n": externas_n,
    }
    selected = args.parser or args.tools or args.retrieval or args.e2e
    if args.parser or not selected:
        report.update(evaluate_parser(records))
    if args.tools:
        report.update(evaluate_tools(records))
    if args.retrieval:
        report.update(evaluate_retrieval(records))
    if args.e2e:
        report.update(evaluate_e2e(records))
    _write(report)


if __name__ == "__main__":
    main()
