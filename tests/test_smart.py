import statistics as st

from src.core.backtest import run_backtest
from src.core.smart import InventoryAwareMaker
from src.core.strategy import FixedSpreadMaker
from src.core.types import Observation
from src.sim.market import Market, default_traders

STEPS = 2000


def make_market(seed, n_informed, n_toxic):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, STEPS, traders=traders)


def test_holding_too_much_pushes_prices_down():
    flat = InventoryAwareMaker(10_000).quote(Observation(0, 10_000, None, 0, 0))
    long_ = InventoryAwareMaker(10_000).quote(Observation(0, 10_000, None, 100, 0))
    assert long_.bid_price < flat.bid_price and long_.ask_price < flat.ask_price


def test_holding_too_little_pushes_prices_up():
    flat = InventoryAwareMaker(10_000).quote(Observation(0, 10_000, None, 0, 0))
    short = InventoryAwareMaker(10_000).quote(Observation(0, 10_000, None, -100, 0))
    assert short.bid_price > flat.bid_price and short.ask_price > flat.ask_price


def test_spread_is_wider_when_the_market_is_jumpy():
    calm, jumpy = InventoryAwareMaker(10_000), InventoryAwareMaker(10_000)
    for i, r in enumerate([10_000] * 5):
        q_calm = calm.quote(Observation(i, r, None, 0, 0))
    for i, r in enumerate([10_000, 10_020, 9_990, 10_030, 10_000]):
        q_jumpy = jumpy.quote(Observation(i, r, None, 0, 0))
    assert (q_jumpy.ask_price - q_jumpy.bid_price) > (q_calm.ask_price - q_calm.bid_price)


def test_quotes_are_always_valid_integers():
    m = InventoryAwareMaker(10_000)
    for i in range(300):
        inv = (i * 37) % 400 - 200
        q = m.quote(Observation(i, 10_000 + (i % 17) * 5, None, inv, 0))
        assert isinstance(q.bid_price, int) and isinstance(q.ask_price, int)
        assert 0 < q.bid_price < q.ask_price


def test_smart_robot_holds_far_less_inventory_than_baseline():
    for seed in range(5):
        for n_inf, n_tox in [(0, 0), (2, 1)]:
            base = run_backtest(make_market(seed, n_inf, n_tox), FixedSpreadMaker(10_000))
            smart = run_backtest(make_market(seed, n_inf, n_tox), InventoryAwareMaker(10_000))
            assert smart.max_abs_inventory < base.max_abs_inventory


def test_smart_robot_is_steadier_and_still_profitable_on_unseen_markets():
    seeds = range(100, 115)            # never used while tuning
    base = [run_backtest(make_market(s, 2, 1), FixedSpreadMaker(10_000)).final_pnl for s in seeds]
    smart = [run_backtest(make_market(s, 2, 1), InventoryAwareMaker(10_000)).final_pnl for s in seeds]
    assert min(smart) > 0
    assert st.stdev(smart) < st.stdev(base)