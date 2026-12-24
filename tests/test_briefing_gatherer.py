from src.fetcher import briefing_gatherer
from src.shared.models.calendar import CalendarLabel
from src.shared.set_snapshot_store import JsonFileSetSnapshotStore
from src.shared.settings import Settings
from tests.conftest import TEST_DAY

SETTINGS = Settings(
    weatherapi_key="dummy-key",
    schedule_ics_url="https://calendar.example/dummy-school",
    school_extra_calendar_url="https://calendar.example/dummy-extra",
    private_calendar_url="https://calendar.example/dummy-private",
)


def test_builder_gets_the_given_snapshot_store_and_the_timetable_first(monkeypatch, tmp_path):
    used_sources = []

    class FakeBuilder:
        def __init__(self, sources, _card_watch) -> None:
            used_sources.append(sources)

        def build(self, day):
            return day

    monkeypatch.setattr(briefing_gatherer, "BriefingBuilder", FakeBuilder)
    store = JsonFileSetSnapshotStore(tmp_path / "sets.json")

    assert briefing_gatherer.gather_briefing(SETTINGS, TEST_DAY, store) == TEST_DAY

    [sources] = used_sources
    assert sources.set_snapshots is store
    assert [calendar.label for calendar in sources.calendars] == [
        CalendarLabel.SCHOOL,
        CalendarLabel.SCHOOL_EXTRA,
        CalendarLabel.PRIVATE,
    ]
