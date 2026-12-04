"""Home copy for the defense landing page stays factual and Streamlit-free."""

from __future__ import annotations

from db.constants import (
    EXPECTED_CULTURA_COUNT,
    EXPECTED_MUNICIPIO_COUNT,
    EXPECTED_PRODUCAO_COUNT,
)
from etl.constants import YEAR_MAX, YEAR_MIN


def test_home_content_exposes_defense_facts() -> None:
    from app.home_content import defense_home

    home = defense_home()

    assert home.title == "Aquele Trem"
    assert "Minas Gerais" in home.subtitle
    assert home.source_label.startswith("IBGE PAM")
    assert "5457" in home.source_label
    assert home.period == f"{YEAR_MIN}–{YEAR_MAX}"
    assert home.mg_municipios == 853
    assert home.sudeste_municipios == EXPECTED_MUNICIPIO_COUNT
    assert home.sudeste_registros == EXPECTED_PRODUCAO_COUNT
    assert home.culturas == EXPECTED_CULTURA_COUNT
    assert len(home.crop_names) == EXPECTED_CULTURA_COUNT
    assert "Café (em grão) Total" in home.crop_names

    assert any("docker compose" in step for step in home.reproduction_steps)
    assert any("etl.pipeline" in step for step in home.reproduction_steps)
    assert any("streamlit run app/main.py" in step for step in home.reproduction_steps)

    page_names = {page.name for page in home.pages}
    assert {"Dashboard", "Análise Municipal", "Chat RAG", "Clusters", "Mapa de Calor"} <= page_names
    assert home.demo_pages == ("Dashboard", "Análise Municipal", "Chat RAG")

    stack_layers = {item.layer for item in home.stack}
    assert {"Dados", "ML", "RAG", "Interface"} <= stack_layers

    assert "SQL" in home.architecture_notes[0] or any(
        "SQL" in note for note in home.architecture_notes
    )
    assert any("run_id" in note for note in home.architecture_notes)
