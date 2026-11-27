from datetime import date, timedelta

import pytest

from src.shared.advice.set_release_tracker import collect_set_ids, find_set_notices
from src.shared.models.tcg import TcgSet
from tests.conftest import TEST_DAY

OLD_SET = TcgSet(id="base1", name="Base Set", release_date=date(1999, 1, 9))


def make_set(set_id: str, days_from_today: int | None) -> TcgSet:
    release_date = None if days_from_today is None else TEST_DAY + timedelta(days=days_from_today)
    return TcgSet(id=set_id, name=f"Set {set_id}", release_date=release_date)


def test_first_run_reports_no_new_sets():
    notices = find_set_notices(None, [OLD_SET, make_set("me06", -21)], TEST_DAY)

    assert notices == []


def test_first_run_still_reminds_of_upcoming_release():
    notices = find_set_notices(None, [OLD_SET, make_set("me07", 3)], TEST_DAY)

    assert [(notice.tcg_set.id, notice.is_new, notice.days_until_release) for notice in notices] == [
        ("me07", False, 3)
    ]


def test_set_missing_from_snapshot_is_new():
    sets = [OLD_SET, make_set("me08", 40)]

    notices = find_set_notices(frozenset({"base1"}), sets, TEST_DAY)

    assert [(notice.tcg_set.id, notice.is_new, notice.days_until_release) for notice in notices] == [
        ("me08", True, None)
    ]


def test_new_set_without_release_date_is_new_without_reminder():
    notices = find_set_notices(frozenset({"base1"}), [OLD_SET, make_set("me09", None)], TEST_DAY)

    assert notices[0].is_new
    assert notices[0].days_until_release is None


def test_known_set_without_release_date_is_not_mentioned():
    notices = find_set_notices(frozenset({"me09"}), [make_set("me09", None)], TEST_DAY)

    assert notices == []


@pytest.mark.parametrize(
    ("days_from_today", "expected_days"),
    [(0, 0), (1, 1), (3, 3), (7, 7), (8, None), (-1, None), (-30, None)],
)
def test_reminder_window_is_zero_to_seven_days(days_from_today, expected_days):
    tcg_set = make_set("me07", days_from_today)

    notices = find_set_notices(frozenset({"me07"}), [tcg_set], TEST_DAY)

    reminders = [notice.days_until_release for notice in notices]
    assert reminders == ([] if expected_days is None else [expected_days])


def test_new_set_releasing_soon_gives_one_notice():
    notices = find_set_notices(frozenset(), [make_set("me07", 2)], TEST_DAY)

    assert len(notices) == 1
    assert (notices[0].is_new, notices[0].days_until_release) == (True, 2)


def test_notices_are_sorted_by_release_date_with_undated_last():
    sets = [make_set("undated", None), make_set("later", 6), make_set("sooner", 1)]

    notices = find_set_notices(frozenset(), sets, TEST_DAY)

    assert [notice.tcg_set.id for notice in notices] == ["sooner", "later", "undated"]


def test_collect_set_ids():
    assert collect_set_ids([OLD_SET, make_set("me06", 0)]) == frozenset({"base1", "me06"})
