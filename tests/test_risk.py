import random

from hypothesis import given, settings, strategies as hst

from src.core.backtest import run_backtest
from src.core.risk import RiskKernel, RiskLimits
from src.core.shield import QuoteShield
from src.core.strategy import Strategy
from src.core.types import Observation, Quote
from src.sim.market import Market, default_traders


def make_market(seed, n_informed=2, n_toxic=1, steps=600):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, steps, traders=traders)


def obs(inventory=0, cash=0, ref=10_000, t=0):
    return Observation(t, ref, None, inventory, cash, ())


class Chaos(Strategy):
    """A hostile or badly broken strategy: random garbage every step."""

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def quote(self, o):
        r, ref = self.rng, (o.reference_price or 10_000)
        pick = r.randint(0, 9)
        if pick == 0:
            return None
        if pick == 1:
            raise RuntimeError("strategy crashed")
        if pick == 2:
            return Quote(ref - 2, 10**6, ref + 2, 10**6)         # absurd size
        if pick == 3:
            return Quote(ref + 5, 5, ref - 5, 5)                 # crossed
        if pick == 4:
            return Quote(ref - 500, 5, ref + 500, 5)             # silly prices
        if pick == 5:
            return Quote(-3, 5, 0, -2)                           # negative nonsense
        if pick == 6:
            return Quote(ref - 2.5, 5, ref + 2.5, 5)             # floats
        if pick == 7:
            return Quote(ref - 1, 10, ref + 1, 0)                # one-sided
        return Quote(ref - r.randint(1, 4), r.randint(1, 10),
                     ref + r.randint(1, 4), r.randint(1, 10))


class AlwaysOverpays(Strategy):
    """A strategy that loses money on purpose: it buys far above the price."""

    def quote(self, o):
        ref = o.reference_price or 10_000
        return Quote(ref + 10, 10, ref + 12, 10)


# ---------- the main invariant ----------

@settings(max_examples=25, deadline=None)
@given(hst.integers(min_value=0, max_value=10**6))
def test_inventory_limit_cannot_be_broken_by_any_strategy(seed):
    limits = RiskLimits(max_inventory=40)
    kernel = RiskKernel(Chaos(seed), limits)
    result = run_backtest(make_market(seed % 50), kernel)
    assert max(abs(i) for i in result.inventory_curve) <= 40


@settings(max_examples=25, deadline=None)
@given(hst.integers(min_value=0, max_value=10**6))
def test_every_quote_leaving_the_kernel_is_clean(seed):
    kernel = RiskKernel(Chaos(seed))
    rng = random.Random(seed)
    for t in range(200):
        o = obs(inventory=rng.randint(-100, 100), ref=10_000 + rng.randint(-50, 50), t=t)
        q = kernel.quote(o)
        if q is None:
            continue
        for price, size in [(q.bid_price, q.bid_size), (q.ask_price, q.ask_size)]:
            assert isinstance(price, int) and isinstance(size, int)
            if size:
                assert price > 0 and size <= 10
                assert abs(price - o.reference_price) <= 30
        if q.bid_size and q.ask_size:
            assert q.bid_price < q.ask_price


# ---------- individual rules ----------

def test_crashing_strategy_is_contained():
    class Crashes(Strategy):
        def quote(self, o):
            raise ValueError("boom")
    kernel = RiskKernel(Crashes())
    assert kernel.quote(obs()) is None
    assert kernel.interventions["strategy_crashed"] == 1


def test_quote_far_from_reference_is_rejected():
    class Far(Strategy):
        def quote(self, o):
            return Quote(9_000, 5, 11_000, 5)
    assert RiskKernel(Far()).quote(obs()) is None


def test_at_the_limit_only_the_reducing_side_is_quoted():
    class Normal(Strategy):
        def quote(self, o):
            return Quote(9_998, 5, 10_002, 5)
    kernel = RiskKernel(Normal(), RiskLimits(max_inventory=20))
    q = kernel.quote(obs(inventory=20))             # already at the long limit
    assert q.bid_size == 0 and q.ask_size == 5      # may sell, may not buy
    q = kernel.quote(obs(inventory=-20))
    assert q.ask_size == 0 and q.bid_size == 5


def test_near_the_limit_size_is_trimmed_so_a_full_fill_cannot_break_it():
    class Normal(Strategy):
        def quote(self, o):
            return Quote(9_998, 5, 10_002, 5)
    q = RiskKernel(Normal(), RiskLimits(max_inventory=20)).quote(obs(inventory=17))
    assert q.bid_size == 3


# ---------- kill switch ----------

def test_kill_switch_stops_a_money_losing_strategy_and_only_reduces_after():
    limits = RiskLimits(max_drawdown=1_500)
    kernel = RiskKernel(AlwaysOverpays(), limits)
    result = run_backtest(make_market(7, steps=1500), kernel)
    assert kernel.halted
    h = kernel.halt_step
    after = [abs(i) for i in result.inventory_curve[h:]]
    assert all(b <= a for a, b in zip(after, after[1:]))   # never grows again


def test_kill_switch_limits_the_damage_compared_to_no_kernel():
    free = run_backtest(make_market(7, steps=1500), AlwaysOverpays())
    guarded = run_backtest(make_market(7, steps=1500),
                           RiskKernel(AlwaysOverpays(), RiskLimits(max_drawdown=1_500)))
    assert guarded.final_pnl > free.final_pnl


# ---------- it must not get in the way of a good robot ----------

def test_kernel_does_not_interfere_with_a_healthy_robot():
    for seed in range(5):
        plain = run_backtest(make_market(seed, steps=2000), QuoteShield(10_000))
        guarded_kernel = RiskKernel(QuoteShield(10_000))
        guarded = run_backtest(make_market(seed, steps=2000), guarded_kernel)
        assert not guarded_kernel.halted
        assert guarded.final_pnl == plain.final_pnl