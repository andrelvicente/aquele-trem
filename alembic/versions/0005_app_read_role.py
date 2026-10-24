"""Read role for the Streamlit process and the RAG query log.

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-24
"""

from __future__ import annotations

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

_ROLE = "aquele_trem_app"
_PASSWORD = "aquele_trem_app"
_READ_TABLES = (
    "municipios",
    "culturas",
    "producao_agricola",
    "features_ml",
    "clusters",
    "predicoes",
    "documentos_rag",
    "rag_query_log",
)


def upgrade() -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{_ROLE}') THEN
                CREATE ROLE {_ROLE} LOGIN PASSWORD '{_PASSWORD}';
            END IF;
        END
        $$;
        """
    )
    op.execute(
        f"""
        DO $$
        BEGIN
            EXECUTE format('GRANT CONNECT ON DATABASE %I TO {_ROLE}', current_database());
        END
        $$;
        """
    )
    op.execute(f"GRANT USAGE ON SCHEMA public TO {_ROLE}")
    tables = ", ".join(_READ_TABLES)
    op.execute(f"GRANT SELECT ON {tables} TO {_ROLE}")
    op.execute(f"GRANT INSERT, UPDATE ON rag_query_log TO {_ROLE}")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE rag_query_log_id_seq TO {_ROLE}")


def downgrade() -> None:
    op.execute(f"REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM {_ROLE}")
    op.execute(f"REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM {_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {_ROLE}")
