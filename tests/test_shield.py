import statistics as st

from src.core.backtest import run_backtest
from src.core.shield import QuoteShield
from src.core.smart import InventoryAwareMaker
from src.core.toxicity import ToxicityDetector
from src.core.types import Observation
from src.sim.market import Market, default_traders

STEPS = 2000


def make_market(seed, n_informed, n_toxic):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, STEPS, traders=traders)


def obs(t, fills=(), inventory=0):
    return Observation(t, 10_000, None, inventory, 0, tuple(fills))


def test_normal_trades_do_not_raise_the_alarm():
    det = ToxicityDetector()
    for _ in range(50):
        det.update([(2, 10_000), (-2, 10_000)])
    assert det.score < 0.1


def test_large_one_sided_trade_raises_the_alarm_with_right_direction():
    det = ToxicityDetector()
    for _ in range(50):
        det.update([(2, 10_000), (-2, 10_000)])
    det.update([(-8, 10_000)])             # we SOLD 8 -> a customer BOUGHT big
    assert det.score > 0.9 and det.direction == 1


def test_detector_survives_empty_input():
    det = ToxicityDetector()
    for _ in range(10):
        det.update([])
    assert det.score == 0.0 and det.direction == 0


def test_shield_pulls_quotes_after_a_big_print_then_returns():
    robot = QuoteShield(10_000, cooldown=3)
    for t in range(30):
        robot.quote(obs(t, [(2, 10_000)]))
    assert robot.quote(obs(30, [(-9, 10_000)])) is None      # pulled at once
    steps_out = 1
    t = 31
    while robot.quote(obs(t)) is None and steps_out < 50:    # quiet steps follow
        steps_out += 1
        t += 1
    assert 3 <= steps_out <= 12                              # out a few steps, then back


def test_shield_quotes_normally_in_calm_conditions():
    robot = QuoteShield(10_000)
    for t in range(100):
        q = robot.quote(obs(t, [(2, 10_000)] if t % 2 else [(-2, 10_000)]))
        assert q is not None and 0 < q.bid_price < q.ask_price


def test_shield_beats_the_step5_robot_when_attackers_are_present():
    seeds = range(100, 130)            # never used while tuning
    smart = [run_backtest(make_market(s, 2, 1), InventoryAwareMaker(10_000)).final_pnl
             for s in seeds]
    shield = [run_backtest(make_market(s, 2, 1), QuoteShield(10_000)).final_pnl
              for s in seeds]
    assert st.mean(shield) > st.mean(smart)
    assert min(shield) > 0


def test_shield_costs_almost_nothing_in_a_harmless_market():
    seeds = range(100, 115)
    smart = [run_backtest(make_market(s, 0, 0), InventoryAwareMaker(10_000)).final_pnl
             for s in seeds]
    shield = [run_backtest(make_market(s, 0, 0), QuoteShield(10_000)).final_pnl
              for s in seeds]
    assert st.mean(shield) > 0.95 * st.mean(smart)