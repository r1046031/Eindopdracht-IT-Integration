"""Where the weather is checked, which hours count as daytime, the hourly strip window, and the advice thresholds.

The forecast shown is for home; school is only mentioned when it differs by the thresholds below.
"""

from datetime import time

HOME_LOCATION = "Brugge"
SCHOOL_LOCATION = "Kortrijk"

DAYTIME_START = time(7, 0)
DAYTIME_END = time(20, 0)

HOURLY_STRIP_START = time(8, 0)
HOURLY_STRIP_END = time(22, 0)

RAIN_CHANCE_THRESHOLD_PERCENT = 50
HEAVY_RAIN_THRESHOLD_MM = 2.0
WINDY_THRESHOLD_KPH = 20.0
CLOUDY_THRESHOLD_PERCENT = 70

TEMPERATURE_DIFFERENCE_THRESHOLD_C = 3.0
PRECIPITATION_CHANCE_DIFFERENCE_THRESHOLD_PERCENT = 20
