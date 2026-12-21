"""Where the daily commute starts and ends, and how long the bike ride takes."""

from datetime import timedelta

HOME_STATION = "Brugge"
SCHOOL_STATION = "Kortrijk"

# Names the iRail disturbances feed may use for the commute stations, in any language.
COMMUTE_STATION_NAMES = (HOME_STATION, "Bruges", SCHOOL_STATION, "Courtrai")

CYCLING_BUFFER = timedelta(minutes=30)
