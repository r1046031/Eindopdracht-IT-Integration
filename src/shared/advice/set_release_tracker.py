"""Find the Pokémon sets to mention: newly listed in TCGdex, or releasing within a week.

"New" means new in TCGdex compared with the saved snapshot, not the official announcement.
"""

from datetime import date

from src.shared.models.tcg import SetReleaseNotice, TcgSet

REMINDER_WINDOW_DAYS = 7


def find_set_notices(
    seen_set_ids: frozenset[str] | None, sets: list[TcgSet], today: date
) -> list[SetReleaseNotice]:
    """Without a snapshot (the first run) no set counts as new; reminders still apply."""
    notices = [_to_notice(tcg_set, seen_set_ids, today) for tcg_set in sets]
    relevant_notices = [
        notice for notice in notices if notice.is_new or notice.days_until_release is not None
    ]
    return sorted(relevant_notices, key=_notice_order)


def collect_set_ids(sets: list[TcgSet]) -> frozenset[str]:
    return frozenset(tcg_set.id for tcg_set in sets)


def _to_notice(
    tcg_set: TcgSet, seen_set_ids: frozenset[str] | None, today: date
) -> SetReleaseNotice:
    return SetReleaseNotice(
        tcg_set=tcg_set,
        is_new=seen_set_ids is not None and tcg_set.id not in seen_set_ids,
        days_until_release=_days_until_release_within_window(tcg_set, today),
    )


def _days_until_release_within_window(tcg_set: TcgSet, today: date) -> int | None:
    if tcg_set.release_date is None:
        return None
    days_until_release = (tcg_set.release_date - today).days
    return days_until_release if 0 <= days_until_release <= REMINDER_WINDOW_DAYS else None


def _notice_order(notice: SetReleaseNotice) -> tuple:
    release_date = notice.tcg_set.release_date
    return release_date is None, release_date or date.max, notice.tcg_set.name
