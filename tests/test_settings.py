import pytest

from src.shared.errors import MissingSettingError
from src.shared.settings import (
    GMAIL_ADDRESS_VARIABLE,
    GMAIL_APP_PASSWORD_VARIABLE,
    EmailSettings,
)

ENVIRONMENT = {
    GMAIL_ADDRESS_VARIABLE: "dummy-sender@example.com",
    GMAIL_APP_PASSWORD_VARIABLE: "dummy-app-password",
}


def test_email_settings_are_read_from_the_environment():
    settings = EmailSettings.from_environment(ENVIRONMENT)

    assert settings.gmail_address == "dummy-sender@example.com"
    assert settings.gmail_app_password == "dummy-app-password"


def test_spaces_in_a_copied_app_password_are_removed():
    environment = ENVIRONMENT | {GMAIL_APP_PASSWORD_VARIABLE: "abcd efgh\u00a0ijkl mnop"}

    assert EmailSettings.from_environment(environment).gmail_app_password == "abcdefghijklmnop"


@pytest.mark.parametrize("variable", [GMAIL_ADDRESS_VARIABLE, GMAIL_APP_PASSWORD_VARIABLE])
@pytest.mark.parametrize("missing_value", [None, "", "   "])
def test_missing_email_setting_names_the_variable(variable, missing_value):
    environment = {name: value for name, value in ENVIRONMENT.items() if name != variable}
    if missing_value is not None:
        environment[variable] = missing_value

    with pytest.raises(MissingSettingError) as raised:
        EmailSettings.from_environment(environment)

    assert raised.value.variable_name == variable


def test_email_settings_repr_holds_no_credentials():
    assert "dummy" not in repr(EmailSettings.from_environment(ENVIRONMENT))


def test_email_settings_list_every_secret():
    settings = EmailSettings.from_environment(ENVIRONMENT)

    assert set(settings.list_secrets()) == set(ENVIRONMENT.values())
