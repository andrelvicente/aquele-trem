"""Numeric fidelity checks do not need a database or an LLM."""

from __future__ import annotations

from rag.answer.verify import grounded_narrative, verify_numbers


def test_verify_accepts_numbers_copied_from_the_render() -> None:
    reference = "Uberlândia produziu 143.820 t de soja em 2020."
    answer = "Em 2020, Uberlândia produziu 143.820 t de soja."

    report = verify_numbers(answer, reference, allowed_names=("Uberlândia",))

    assert report.ok


def test_verify_rejects_a_number_that_is_not_in_the_facts() -> None:
    reference = "Uberlândia produziu 143.820 t de soja em 2020."
    answer = "Uberlândia produziu 999.999 t de soja em 2020."

    report = verify_numbers(answer, reference, allowed_names=("Uberlândia",))

    assert not report.ok
    assert report.motivo is not None
    assert "999999" in report.motivo.replace(".", "")


def test_verify_rejects_a_municipality_outside_the_facts() -> None:
    reference = "Uberlândia produziu 10 t de soja em 2020."
    answer = "Uberlândia e Patrocínio produziram 10 t de soja em 2020."

    report = verify_numbers(
        answer,
        reference,
        allowed_names=("Uberlândia",),
        catalog_names=("Uberlândia", "Patrocínio"),
    )

    assert not report.ok
    assert report.motivo is not None
    assert "Patrocínio" in report.motivo


def test_verify_rejects_a_refusal_when_the_facts_have_numbers() -> None:
    reference = "| municipio | ano | valor |\n| Uberlândia | 2024 | 883 t |"

    report = verify_numbers("Não há número.", reference, allowed_names=("Uberlândia",))

    assert not report.ok


def test_verify_keeps_a_refusal_when_the_facts_also_refuse() -> None:
    reference = "Não há número para essa consulta."

    report = verify_numbers("Não há número.", reference)

    assert report.ok


def test_grounded_narrative_drops_a_new_number() -> None:
    narrative, verified = grounded_narrative(
        "O município produziu 999 t.",
        "O município produziu 10 t.",
    )
    assert verified is False
    assert "999" not in narrative
