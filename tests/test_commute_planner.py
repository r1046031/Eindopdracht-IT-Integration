from src.shared.advice.commute_planner import calculate_target_arrival, plan_commute
from tests.conftest import local_time, make_lesson, make_train


def test_target_arrival_leaves_thirty_minutes_to_cycle():
    assert calculate_target_arrival(make_lesson(8, 45)) == local_time(8, 15)


def test_recommends_latest_on_time_train_and_one_backup():
    trains = [make_train(7, 30), make_train(8, 0), make_train(8, 20), make_train(7, 45)]

    plan = plan_commute(make_lesson(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [
        local_time(8, 0),
        local_time(7, 45),
    ]


def test_train_arriving_exactly_at_target_is_on_time():
    plan = plan_commute(make_lesson(8, 45), [make_train(8, 15)])

    assert plan.trains[0].arrival.scheduled_time == local_time(8, 15)


def test_delayed_train_that_arrives_too_late_is_skipped():
    trains = [make_train(8, 10, delay_minutes=10), make_train(7, 40)]

    plan = plan_commute(make_lesson(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [local_time(7, 40)]


def test_canceled_train_is_skipped():
    trains = [make_train(8, 0, is_canceled=True), make_train(7, 30)]

    plan = plan_commute(make_lesson(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [local_time(7, 30)]


def test_no_train_in_time_gives_empty_plan():
    plan = plan_commute(make_lesson(8, 45), [make_train(8, 40)])

    assert plan.trains == []
    assert plan.target_arrival == local_time(8, 15)
