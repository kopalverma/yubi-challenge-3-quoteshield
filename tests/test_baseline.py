from src.core.backtest import run_backtest
from src.core.strategy import FixedSpreadMaker, Strategy
from src.core.types import Observation, Quote
from src.sim.market import Market, default_traders

STEPS = 2000


def make_market(seed, n_informed, n_toxic):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, STEPS, traders=traders)


def test_baseline_makes_money_in_a_harmless_market():
    for seed in range(5):
        r = run_backtest(make_market(seed, 0, 0), FixedSpreadMaker(10_000))
        assert r.final_pnl > 0


def test_attackers_hurt_the_baseline():
    for seed in range(5):
        clean = run_backtest(make_market(seed, 0, 0), FixedSpreadMaker(10_000))
        dirty = run_backtest(make_market(seed, 2, 1), FixedSpreadMaker(10_000))
        assert dirty.final_pnl < clean.final_pnl


def test_backtest_is_repeatable():
    a = run_backtest(make_market(3, 2, 1), FixedSpreadMaker(10_000))
    b = run_backtest(make_market(3, 2, 1), FixedSpreadMaker(10_000))
    assert a.final_pnl == b.final_pnl and a.pnl_curve == b.pnl_curve


def test_robot_never_sees_the_true_price():
    assert "fair_value" not in Observation.__dataclass_fields__


def test_robot_that_stays_out_makes_exactly_zero():
    class StayOut(Strategy):
        def quote(self, obs):
            return None
    r = run_backtest(make_market(1, 2, 1), StayOut())
    assert r.final_pnl == 0 and r.n_fills == 0


def test_bad_quotes_are_ignored_not_crashed():
    class Broken(Strategy):
        def quote(self, obs):
            return Quote(100, 5, 90, 5)       # bid above ask
    r = run_backtest(make_market(1, 0, 0), Broken())
    assert r.n_fills == 0