from src.analysis import counterparty_kind, markouts, merge
from src.benchmark import collect_markouts, make_market, START_PRICE
from src.core.backtest import run_backtest
from src.core.factory import build_agent
from src.core.strategy import FixedSpreadMaker
from src.main import main

PATH = [100, 103, 103, 103, 103] + [103] * 30


def test_buying_then_price_rises_is_a_gain():
    m = markouts([(0, 5, 100, "noise0")], PATH, horizons=(0, 1))
    assert m["noise"]["m0"] == 0
    assert m["noise"]["m1"] == 15            # 5 units x 3 ticks


def test_selling_then_price_rises_is_a_loss():
    m = markouts([(0, -5, 100, "toxic0")], PATH, horizons=(0, 1))
    assert m["toxic"]["m1"] == -15


def test_horizon_is_clamped_at_the_end_of_the_path():
    last = len(PATH) - 1
    m = markouts([(last, 2, 100, "noise0")], PATH, horizons=(0, 20))
    assert m["noise"]["m0"] == m["noise"]["m20"] == 6


def test_traders_are_grouped_by_kind_and_results_merge():
    assert counterparty_kind("noise17") == "noise"
    a = markouts([(0, 1, 100, "noise1")], PATH, horizons=(0, 1))
    b = markouts([(0, 1, 100, "noise2")], PATH, horizons=(0, 1))
    assert merge([a, b])["noise"]["fills"] == 2


def test_fill_log_agrees_with_inventory():
    market = make_market(4, 2, 1)
    result = run_backtest(market, build_agent(START_PRICE))
    assert sum(size for _t, size, _p, _w in result.fill_log) == result.inventory_curve[-1]


def test_toxic_trades_look_fine_at_first_then_lose():
    """The textbook signature of adverse selection."""
    m = collect_markouts(lambda: FixedSpreadMaker(START_PRICE), range(10))
    toxic, noise = m["toxic"], m["noise"]
    assert toxic["m0"] > 0                   # looks profitable when it happens
    assert toxic["m20"] < 0                  # but loses once the price moves
    assert noise["m20"] > 0                  # normal customers stay profitable


def test_final_robot_trades_much_less_with_toxic_flow_than_baseline():
    seeds = range(10)
    base = collect_markouts(lambda: FixedSpreadMaker(START_PRICE), seeds)
    final = collect_markouts(lambda: build_agent(START_PRICE), seeds)
    assert final["toxic"]["units"] < 0.6 * base["toxic"]["units"]
    assert final["toxic"]["m20"] > base["toxic"]["m20"]       # less total damage


def test_main_prints_the_adverse_selection_report(capsys):
    main(["--quick"])
    assert "ADVERSE SELECTION REPORT" in capsys.readouterr().out



def test_max_drawdown_is_the_deepest_fall_from_a_peak():
    from src.analysis import max_drawdown
    assert max_drawdown([0, 5, 3, 8, 2]) == 6
    assert max_drawdown([1, 2, 3]) == 0                  # only going up
    assert max_drawdown([]) == 0


def test_drawdown_counts_a_loss_from_the_starting_zero():
    from src.analysis import max_drawdown
    assert max_drawdown([-4, -9, -2]) == 9