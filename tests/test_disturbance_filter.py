from src.shared.advice.disturbance_filter import select_commute_disturbances
from src.shared.models.commute import DisturbanceKind, TrainDisturbance
from tests.conftest import local_time

STATION_NAMES = ("Brugge", "Bruges", "Kortrijk", "Courtrai")


def make_disturbance(title: str, description: str = "") -> TrainDisturbance:
    return TrainDisturbance(
        title=title,
        description=description,
        kind=DisturbanceKind.DISTURBANCE,
        published_at=local_time(7),
        link="https://www.belgiantrain.be/en/travel-info/current-traffic",
    )


def test_keeps_disturbance_with_station_in_title():
    disturbance = make_disturbance("Brugge - Oostende: track works")

    assert select_commute_disturbances([disturbance], STATION_NAMES) == [disturbance]


def test_keeps_disturbance_with_station_in_description():
    disturbance = make_disturbance("Signal failure", "Trains to Kortrijk may be delayed.")

    assert select_commute_disturbances([disturbance], STATION_NAMES) == [disturbance]


def test_matches_station_alias_case_insensitively():
    disturbance = make_disturbance("STRIKE AT BRUGES")

    assert select_commute_disturbances([disturbance], STATION_NAMES) == [disturbance]


def test_drops_unrelated_disturbance():
    unrelated = make_disturbance("Brux./Brus.-Luxemb. - Ottignies", "Infrabel works on the track.")

    assert select_commute_disturbances([unrelated], STATION_NAMES) == []


def test_does_not_match_station_inside_another_word():
    lookalike = make_disturbance("Bruggestraat level crossing closed")

    assert select_commute_disturbances([lookalike], STATION_NAMES) == []


def test_keeps_feed_order():
    first = make_disturbance("Kortrijk - Lille: planned works")
    unrelated = make_disturbance("Gent - Antwerpen: delays")
    second = make_disturbance("Accident near Brugge")

    assert select_commute_disturbances([first, unrelated, second], STATION_NAMES) == [first, second]
