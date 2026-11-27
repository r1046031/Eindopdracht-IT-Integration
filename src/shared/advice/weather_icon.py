"""Pick an emoji for a WeatherAPI condition code, the icon of the hourly strip.

Condition codes: https://www.weatherapi.com/docs/weather_conditions.json
"""

CLEAR = 1000
PARTLY_CLOUDY = 1003
CLOUDY_CODES = frozenset({1006, 1009})
FOG_CODES = frozenset({1030, 1135, 1147})
LIGHT_RAIN_CODES = frozenset({1063, 1072, 1150, 1153, 1168, 1171, 1180, 1183, 1240})
RAIN_CODES = frozenset({1186, 1189, 1192, 1195, 1198, 1201, 1243, 1246})
SNOW_CODES = frozenset(
    {1066, 1069, 1114, 1117, 1204, 1207, 1210, 1213, 1216, 1219, 1222, 1225, 1237, 1249, 1252, 1255, 1258, 1261, 1264}
)
THUNDER_CODES = frozenset({1087, 1273, 1276, 1279, 1282})

SUN = "☀️"
MOON = "🌙"
SUN_BEHIND_CLOUD = "⛅"
CLOUD = "☁️"
FOG = "🌫️"
SUN_BEHIND_RAIN_CLOUD = "🌦️"
RAIN_CLOUD = "🌧️"
SNOW_CLOUD = "🌨️"
THUNDER_CLOUD = "⛈️"
THERMOMETER = "🌡️"

_EMOJI_BY_CODE_GROUP = (
    (CLOUDY_CODES, CLOUD),
    (FOG_CODES, FOG),
    (RAIN_CODES, RAIN_CLOUD),
    (SNOW_CODES, SNOW_CLOUD),
    (THUNDER_CODES, THUNDER_CLOUD),
)


def weather_emoji(condition_code: int, is_day: bool) -> str:
    """Night hours show the moon or a plain cloud instead of a sun."""
    if condition_code == CLEAR:
        return SUN if is_day else MOON
    if condition_code == PARTLY_CLOUDY:
        return SUN_BEHIND_CLOUD if is_day else CLOUD
    if condition_code in LIGHT_RAIN_CODES:
        return SUN_BEHIND_RAIN_CLOUD if is_day else RAIN_CLOUD
    for codes, emoji in _EMOJI_BY_CODE_GROUP:
        if condition_code in codes:
            return emoji
    return THERMOMETER
