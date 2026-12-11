from src.shared.advice.location_comparison import compare_with_home
from src.shared.models.weather import WeatherForecast
from tests.conftest import make_day_of_hours, make_forecast


def make_location(
    location: str,
    max_temperature_c: float = 10.0,
    chance_of_rain_percent: int = 10,
    chance_of_snow_percent: int = 0,
) -> WeatherForecast:
    return make_forecast(location, make_day_of_hours()).model_copy(
        update={
            "max_temperature_c": max_temperature_c,
            "chance_of_rain_percent": chance_of_rain_percent,
            "chance_of_snow_percent": chance_of_snow_percent,
        }
    )


def test_similar_weather_gives_no_notices():
    home = make_location("Brugge")
    school = make_location("Kortrijk", max_temperature_c=12.9, chance_of_rain_percent=29)

    assert compare_with_home(home, school) == []


def test_warmer_location_is_mentioned():
    school = make_location("Kortrijk", max_temperature_c=13.0)

    assert compare_with_home(make_location("Brugge"), school) == ["In Kortrijk it will be 3° warmer (max 13°)."]


def test_colder_location_is_mentioned():
    school = make_location("Kortrijk", max_temperature_c=5.6)

    assert compare_with_home(make_location("Brugge"), school) == ["In Kortrijk it will be 4° colder (max 6°)."]


def test_higher_chance_of_rain_is_mentioned():
    school = make_location("Kortrijk", chance_of_rain_percent=35)

    assert compare_with_home(make_location("Brugge"), school) == [
        "In Kortrijk the chance of rain is 25% higher (35%)."
    ]


def test_higher_chance_of_snow_is_mentioned():
    school = make_location("Kortrijk", chance_of_snow_percent=20)

    assert compare_with_home(make_location("Brugge"), school) == [
        "In Kortrijk the chance of snow is 20% higher (20%)."
    ]


def test_lower_chance_of_rain_is_not_mentioned():
    home = make_location("Brugge", chance_of_rain_percent=80)

    assert compare_with_home(home, make_location("Kortrijk", chance_of_rain_percent=10)) == []


def test_every_difference_is_mentioned_in_order():
    school = make_location(
        "Kortrijk", max_temperature_c=14.0, chance_of_rain_percent=60, chance_of_snow_percent=30
    )

    assert compare_with_home(make_location("Brugge"), school) == [
        "In Kortrijk it will be 4° warmer (max 14°).",
        "In Kortrijk the chance of rain is 50% higher (60%).",
        "In Kortrijk the chance of snow is 30% higher (30%).",
    ]
