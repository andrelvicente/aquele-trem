"""RAG ingestion pipeline: generate documents, embed, and persist."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

from db.session import get_session
from ml.prediction.constants import TARGET_ESTADO
from rag.config import get_rag_settings
from rag.documents.generator import generate_documents
from rag.store.embedder import embed_texts
from rag.store.loader import load_documents

logger = logging.getLogger(__name__)
DEFAULT_REPORT_DIR = Path("data/processed/rag")


def run_rag_pipeline(
    *,
    estado: str = TARGET_ESTADO,
    report_dir: Path = DEFAULT_REPORT_DIR,
    skip_embed: bool = False,
) -> dict[str, Any]:
    """Generate analytical documents, embed them, and upsert into documentos_rag."""
    settings = get_rag_settings()

    with get_session() as session:
        documents, generation_stats = generate_documents(session, estado=estado)
        if not documents:
            report = {
                "estado": estado,
                "documents_generated": 0,
                "documents_persisted": 0,
                **generation_stats,
            }
            _write_report(report, report_dir)
            return report

        embeddings: list[list[float] | None]
        if skip_embed:
            embeddings = [None] * len(documents)
        else:
            texts = [doc.conteudo for doc in documents]
            embeddings = [list(vector) for vector in embed_texts(texts, settings=settings)]

        persisted = load_documents(session, documents, embeddings)

    report = {
        "estado": estado,
        "documents_generated": generation_stats["generated"],
        "documents_skipped": generation_stats["skipped"],
        "documents_persisted": persisted,
        "embedding_model": settings.embedding_model,
        "embedding_batch_size": settings.rag_batch_size,
    }
    report_path = _write_report(report, report_dir)
    report["report_path"] = str(report_path)
    logger.info("RAG pipeline complete: %s", report)
    return report


def _write_report(report: dict[str, Any], report_dir: Path) -> Path:
    """Persist pipeline summary JSON to disk."""
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report_path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate RAG documents, embed them, and persist to documentos_rag.",
    )
    parser.add_argument(
        "--estado",
        default=TARGET_ESTADO,
        help="State filter for document generation (default: MG)",
    )
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=DEFAULT_REPORT_DIR,
        help="Directory for pipeline report JSON",
    )
    parser.add_argument(
        "--skip-embed",
        action="store_true",
        help="Skip OpenAI embedding calls (uses zero vectors; for local testing only)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser


def main() -> None:
    """CLI entry point for RAG ingestion."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    run_rag_pipeline(
        estado=args.estado,
        report_dir=args.report_dir,
        skip_embed=args.skip_embed,
    )


if __name__ == "__main__":
    main()
