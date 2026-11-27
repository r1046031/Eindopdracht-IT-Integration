"""Fixed, non-secret values that describe the briefing's owner and their day."""

from datetime import time, timedelta
from zoneinfo import ZoneInfo

LOCAL_TIMEZONE = ZoneInfo("Europe/Brussels")

HOME_LOCATION = "Brugge"
SCHOOL_LOCATION = "Kortrijk"

HOME_STATION = "Brugge"
SCHOOL_STATION = "Kortrijk"

CYCLING_BUFFER = timedelta(minutes=30)

DAYTIME_START = time(7, 0)
DAYTIME_END = time(20, 0)

RAIN_CHANCE_THRESHOLD_PERCENT = 50
HEAVY_RAIN_THRESHOLD_MM = 2.0
WINDY_THRESHOLD_KPH = 20.0
CLOUDY_THRESHOLD_PERCENT = 70
