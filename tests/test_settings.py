import pytest

from src.shared.errors import MissingSettingError
from src.shared.settings import (
    CONTAINER_NAME_VARIABLE,
    GMAIL_ADDRESS_VARIABLE,
    GMAIL_APP_PASSWORD_VARIABLE,
    QUEUE_NAME_VARIABLE,
    SERVICE_BUS_CONNECTION_STRING_VARIABLE,
    STORAGE_CONNECTION_STRING_VARIABLE,
    AzureSettings,
    EmailSettings,
)

ENVIRONMENT = {
    GMAIL_ADDRESS_VARIABLE: "dummy-sender@example.com",
    GMAIL_APP_PASSWORD_VARIABLE: "dummy-app-password",
}
STORAGE_KEY = "dummy-storage-key=="
SERVICE_BUS_KEY = "dummy-bus-key="
AZURE_ENVIRONMENT = {
    STORAGE_CONNECTION_STRING_VARIABLE: (
        f"DefaultEndpointsProtocol=https;AccountName=example;AccountKey={STORAGE_KEY}"
    ),
    CONTAINER_NAME_VARIABLE: "payloads",
    SERVICE_BUS_CONNECTION_STRING_VARIABLE: (
        "Endpoint=sb://bus.example/;SharedAccessKeyName=send;"
        f"SharedAccessKey={SERVICE_BUS_KEY};EntityPath=briefing-ready"
    ),
    QUEUE_NAME_VARIABLE: "briefing-ready",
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


def test_azure_settings_are_read_from_the_environment():
    settings = AzureSettings.from_environment(AZURE_ENVIRONMENT)

    assert settings == AzureSettings(
        storage_connection_string=AZURE_ENVIRONMENT[STORAGE_CONNECTION_STRING_VARIABLE],
        container_name="payloads",
        service_bus_connection_string=AZURE_ENVIRONMENT[SERVICE_BUS_CONNECTION_STRING_VARIABLE],
        queue_name="briefing-ready",
    )


@pytest.mark.parametrize("variable", AZURE_ENVIRONMENT)
def test_missing_azure_setting_names_the_variable(variable):
    with pytest.raises(MissingSettingError) as raised:
        AzureSettings.from_environment(AZURE_ENVIRONMENT | {variable: " "})

    assert raised.value.variable_name == variable


def test_azure_settings_repr_holds_no_credentials():
    text = repr(AzureSettings.from_environment(AZURE_ENVIRONMENT))

    assert "dummy" not in text
    assert "SharedAccessKey" not in text


def test_azure_settings_list_the_connection_strings_and_their_keys():
    settings = AzureSettings.from_environment(AZURE_ENVIRONMENT)

    assert set(settings.list_secrets()) == {
        AZURE_ENVIRONMENT[STORAGE_CONNECTION_STRING_VARIABLE],
        AZURE_ENVIRONMENT[SERVICE_BUS_CONNECTION_STRING_VARIABLE],
        STORAGE_KEY,
        SERVICE_BUS_KEY,
    }
