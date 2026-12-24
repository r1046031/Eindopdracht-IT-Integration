import runpy
from pathlib import Path

import pytest

from src.shared.errors import InvalidSettingError, MissingSettingError
from src.shared.settings import FUNCTION_APP_ROLE_VARIABLE

ENTRY_POINT = Path(__file__).parent.parent / "function_app.py"


def list_function_names() -> list[str]:
    """Load the entry point like Azure does and return the functions it offers."""
    app = runpy.run_path(str(ENTRY_POINT))["app"]
    return [function.get_function_name() for function in app.get_functions()]


@pytest.mark.parametrize(
    ("role", "expected_function"), [("fetcher", "daily_fetch"), ("sender", "briefing_dispatch")]
)
def test_each_app_runs_only_its_own_trigger(monkeypatch, role, expected_function):
    monkeypatch.setenv(FUNCTION_APP_ROLE_VARIABLE, role)

    assert list_function_names() == [expected_function]


def test_missing_role_names_the_setting(monkeypatch):
    monkeypatch.delenv(FUNCTION_APP_ROLE_VARIABLE, raising=False)

    with pytest.raises(MissingSettingError, match=FUNCTION_APP_ROLE_VARIABLE):
        list_function_names()


def test_unknown_role_names_the_allowed_values(monkeypatch):
    monkeypatch.setenv(FUNCTION_APP_ROLE_VARIABLE, "both")

    with pytest.raises(InvalidSettingError, match="must be fetcher or sender"):
        list_function_names()
