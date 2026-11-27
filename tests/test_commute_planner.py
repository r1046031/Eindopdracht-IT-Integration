from src.shared.advice.commute_planner import calculate_target_arrival, plan_commute
from tests.conftest import local_time, make_school_event, make_train


def test_target_arrival_leaves_thirty_minutes_to_cycle():
    assert calculate_target_arrival(make_school_event(8, 45)) == local_time(8, 15)


def test_recommends_latest_on_time_train_and_one_backup():
    trains = [make_train(7, 30), make_train(8, 0), make_train(8, 20), make_train(7, 45)]

    plan = plan_commute(make_school_event(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [
        local_time(8, 0),
        local_time(7, 45),
    ]


def test_train_arriving_exactly_at_target_is_on_time():
    plan = plan_commute(make_school_event(8, 45), [make_train(8, 15)])

    assert plan.trains[0].arrival.scheduled_time == local_time(8, 15)


def test_delayed_train_that_arrives_too_late_is_skipped():
    trains = [make_train(8, 10, delay_minutes=10), make_train(7, 40)]

    plan = plan_commute(make_school_event(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [local_time(7, 40)]


def test_canceled_train_is_skipped():
    trains = [make_train(8, 0, is_canceled=True), make_train(7, 30)]

    plan = plan_commute(make_school_event(8, 45), trains)

    assert [train.arrival.scheduled_time for train in plan.trains] == [local_time(7, 30)]


def test_no_train_in_time_gives_empty_plan():
    plan = plan_commute(make_school_event(8, 45), [make_train(8, 40)])

    assert plan.trains == []
    assert plan.target_arrival == local_time(8, 15)


def test_prefers_direct_train_over_slightly_later_train_with_transfer():
    direct = make_train(9, 45, travel_minutes=48)
    with_transfer = make_train(10, 1, travel_minutes=63, transfers=1)

    plan = plan_commute(make_school_event(11, 0), [with_transfer, direct])

    assert plan.trains == [direct, with_transfer]


def test_takes_transfer_train_when_it_leaves_much_later():
    direct = make_train(9, 0, travel_minutes=48)
    with_transfer = make_train(10, 20, travel_minutes=60, transfers=1)

    plan = plan_commute(make_school_event(11, 0), [direct, with_transfer])

    assert plan.trains == [with_transfer, direct]
