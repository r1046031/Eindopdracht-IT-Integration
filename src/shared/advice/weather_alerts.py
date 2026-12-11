"""Turn weather alerts into short mail lines; a wind alert shows its colour code."""

from src.shared.models.weather import WeatherAlert

WIND_KEYWORD = "wind"
COLOUR_CODE_BY_SEVERITY = {
    "moderate": "yellow",
    "severe": "orange",
    "extreme": "red",
}
UNKNOWN_SEVERITY_WIND_TEXT = "Wind warning"


def describe_alerts(alerts: list[WeatherAlert]) -> list[str]:
    """One line per alert in the order received; an alert repeated by the API is shown once."""
    descriptions = (_describe_alert(alert) for alert in alerts)
    return list(dict.fromkeys(descriptions))


def _describe_alert(alert: WeatherAlert) -> str:
    if not _is_wind_alert(alert):
        return alert.headline
    colour_code = COLOUR_CODE_BY_SEVERITY.get(alert.severity.strip().lower())
    if colour_code is None:
        return UNKNOWN_SEVERITY_WIND_TEXT
    return f"Code {colour_code}: wind"


def _is_wind_alert(alert: WeatherAlert) -> bool:
    return WIND_KEYWORD in f"{alert.event} {alert.headline}".lower()
