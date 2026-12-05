from src.perf import Timed, book_depth_cost, main, percentile, quote_latency
from src.core.strategy import FixedSpreadMaker
from src.core.types import Observation


def test_percentile_picks_the_right_values():
    values = [5, 1, 4, 2, 3]
    assert percentile(values, 0) == 1
    assert percentile(values, 50) == 3
    assert percentile(values, 100) == 5
    assert percentile([7], 99) == 7


def test_timer_records_one_entry_per_call_and_does_not_change_the_answer():
    plain = FixedSpreadMaker(10_000)
    timed = Timed(FixedSpreadMaker(10_000))
    obs = Observation(0, 10_000, None, 0, 0, ())
    assert timed.quote(obs) == plain.quote(obs)
    timed.quote(obs)
    assert len(timed.nanos) == 2 and all(n >= 0 for n in timed.nanos)


def test_latency_summary_is_ordered():
    r = quote_latency(1)
    assert r["calls"] == 2000
    assert r["p50"] <= r["p95"] <= r["p99"] <= r["max"]


def test_book_depth_measurement_keeps_the_book_the_same_size():
    rows = book_depth_cost([10, 200], trials=20)
    assert [lv for lv, _ in rows] == [10, 200]
    assert all(us > 0 for _, us in rows)


def test_main_prints_every_section(capsys):
    main(["--quick"])
    out = capsys.readouterr().out
    for needle in ("ENVIRONMENT", "DECISION LATENCY", "THROUGHPUT", "10x CUSTOMERS", "ORDER BOOK DEPTH"):
        assert needle in out