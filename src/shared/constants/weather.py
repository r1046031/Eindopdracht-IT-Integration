"""Where the weather is checked, which hours count as daytime, and the advice thresholds."""

from datetime import time

HOME_LOCATION = "Brugge"
SCHOOL_LOCATION = "Kortrijk"

DAYTIME_START = time(7, 0)
DAYTIME_END = time(20, 0)

RAIN_CHANCE_THRESHOLD_PERCENT = 50
HEAVY_RAIN_THRESHOLD_MM = 2.0
WINDY_THRESHOLD_KPH = 20.0
CLOUDY_THRESHOLD_PERCENT = 70
