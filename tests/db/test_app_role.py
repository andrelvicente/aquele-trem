"""The app role can read PAM and cannot write it."""

from __future__ import annotations

import pytest
from psycopg2.errors import InsufficientPrivilege
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ProgrammingError

from db.config import APP_ROLE_NAME, APP_ROLE_PASSWORD


@pytest.mark.usefixtures("db_engine")
def test_app_role_cannot_write_producao(db_engine: Engine) -> None:
    app_url = make_url(db_engine.url).set(username=APP_ROLE_NAME, password=APP_ROLE_PASSWORD)
    engine = create_engine(app_url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1 FROM producao_agricola LIMIT 1"))
        with engine.begin() as connection:
            with pytest.raises(ProgrammingError) as raised:
                connection.execute(
                    text(
                        "INSERT INTO producao_agricola "
                        "(municipio_id, cultura_id, ano, quantidade_produzida) "
                        "VALUES (1, 1, 2000, 1)"
                    )
                )
        assert isinstance(raised.value.orig, InsufficientPrivilege)
    finally:
        engine.dispose()
