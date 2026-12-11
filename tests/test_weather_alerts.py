import pytest

from src.shared.advice.weather_alerts import describe_alerts
from src.shared.models.weather import WeatherAlert


def make_alert(headline: str, severity: str = "Moderate", event: str = "") -> WeatherAlert:
    return WeatherAlert(headline=headline, event=event, severity=severity, description="")


@pytest.mark.parametrize(
    ("severity", "expected"),
    [("Moderate", "Code yellow: wind"), ("Severe", "Code orange: wind"), ("Extreme", "Code red: wind")],
)
def test_wind_alert_shows_colour_code(severity, expected):
    alert = make_alert("Vanaf maandag 30 november: kans op wind", severity)

    assert describe_alerts([alert]) == [expected]


def test_wind_alert_is_recognised_by_event():
    alert = make_alert("Vanaf maandag 30 november", event="Moderate wind warning")

    assert describe_alerts([alert]) == ["Code yellow: wind"]


def test_wind_alert_with_unknown_severity_shows_plain_warning():
    assert describe_alerts([make_alert("Kans op wind", severity="")]) == ["Wind warning"]


def test_other_alert_keeps_headline():
    assert describe_alerts([make_alert("Plaatselijk dichte mist.")]) == ["Plaatselijk dichte mist."]


def test_repeated_alerts_are_shown_once():
    wind = make_alert("Vanaf maandag 30 november: kans op wind")
    fog = make_alert("Plaatselijk dichte mist.")

    assert describe_alerts([wind, fog, wind, wind]) == ["Code yellow: wind", "Plaatselijk dichte mist."]


def test_no_alerts_give_no_lines():
    assert describe_alerts([]) == []
