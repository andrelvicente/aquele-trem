"""Chat failures do not expose driver errors."""

from __future__ import annotations

from app.errors import CHAT_FAILURE, chat_failure_message


def test_chat_failure_hides_the_exception() -> None:
    try:
        raise RuntimeError("postgresql://user:secret@localhost/aquele_trem")
    except RuntimeError:
        message = chat_failure_message()
    assert message == CHAT_FAILURE
    assert "secret" not in message
    assert "postgresql" not in message
