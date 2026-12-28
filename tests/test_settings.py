import pytest

from src.shared.errors import InvalidSettingError, MissingSettingError
from src.shared.settings import (
    BRIEFING_RECIPIENTS_VARIABLE,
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
    BRIEFING_RECIPIENTS_VARIABLE: "dummy-one@example.com,dummy-two@example.com",
}
RECIPIENTS = ["dummy-one@example.com", "dummy-two@example.com"]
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
    assert settings.recipients == RECIPIENTS


def test_spaces_in_a_copied_app_password_are_removed():
    environment = ENVIRONMENT | {GMAIL_APP_PASSWORD_VARIABLE: "abcd efgh\u00a0ijkl mnop"}

    assert EmailSettings.from_environment(environment).gmail_app_password == "abcdefghijklmnop"


@pytest.mark.parametrize(
    ("value", "recipients"),
    [
        ("one@example.com", ["one@example.com"]),
        ("one@example.com,two@school.example.com", ["one@example.com", "two@school.example.com"]),
        ("  one@example.com ,\ttwo@example.com\n", ["one@example.com", "two@example.com"]),
        (",one@example.com,, two@example.com,", ["one@example.com", "two@example.com"]),
        ("two@example.com,one@example.com,two@example.com", ["two@example.com", "one@example.com"]),
        ("One@example.com,one@Example.com", ["One@example.com"]),
    ],
    ids=["one", "several", "whitespace", "empty entries", "duplicates", "duplicates in other case"],
)
def test_recipients_are_read_as_a_list(value, recipients):
    environment = ENVIRONMENT | {BRIEFING_RECIPIENTS_VARIABLE: value}

    assert EmailSettings.from_environment(environment).recipients == recipients


def test_recipients_with_only_separators_count_as_missing():
    with pytest.raises(MissingSettingError) as raised:
        EmailSettings.from_environment(ENVIRONMENT | {BRIEFING_RECIPIENTS_VARIABLE: " , ,"})

    assert raised.value.variable_name == BRIEFING_RECIPIENTS_VARIABLE


@pytest.mark.parametrize(
    "malformed_address",
    [
        "dummy",
        "dummy@",
        "@example.com",
        "dummy@example",
        "dummy@example.",
        "dummy@example..com",
        "dummy@one@example.com",
        "dummy one@example.com",
        "dummy-one@example.com;dummy-two@example.com",
        "Dummy <dummy@example.com>",
    ],
)
def test_malformed_recipient_names_the_variable_but_not_the_value(malformed_address):
    value = f"valid@example.com,{malformed_address}"

    with pytest.raises(InvalidSettingError) as raised:
        EmailSettings.from_environment(ENVIRONMENT | {BRIEFING_RECIPIENTS_VARIABLE: value})

    assert raised.value.variable_name == BRIEFING_RECIPIENTS_VARIABLE
    assert malformed_address not in str(raised.value)
    assert "example" not in str(raised.value)


@pytest.mark.parametrize("variable", ENVIRONMENT)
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

    assert set(settings.list_secrets()) == {
        "dummy-sender@example.com",
        "dummy-app-password",
        *RECIPIENTS,
    }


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
