import pytest

from src.shared.errors import BriefingError
from src.shared.safe_errors import run_safely


def test_successful_run_raises_nothing():
    finished = []

    run_safely("The fetcher", lambda: finished.append(True))

    assert finished == [True]


def test_error_is_logged_and_replaced_by_one_without_its_text(caplog):
    def fail():
        raise RuntimeError("dummy-secret")

    with pytest.raises(BriefingError, match="The fetcher failed with RuntimeError") as raised:
        run_safely("The fetcher", fail)

    assert "dummy-secret" not in str(raised.value)
    assert raised.value.__context__ is None
    assert "RuntimeError: dummy-secret" in caplog.text
