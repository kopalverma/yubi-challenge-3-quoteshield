from collections import Counter
from dataclasses import dataclass
from numbers import Integral
from typing import Optional

from src.core.strategy import Strategy
from src.core.types import Observation, Quote


@dataclass(frozen=True)
class RiskLimits:
    max_inventory: int = 60          # never hold more than this, long or short
    max_drawdown: int = 2_500        # ticks lost from the best point -> kill switch
    max_price_deviation: int = 30    # quotes further than this from reference are rejected
    max_quote_size: int = 10         # biggest single quote allowed


class RiskKernel(Strategy):
    """The safety layer. Wraps ANY strategy and checks every quote it makes.

    The strategy proposes, the kernel decides. This file contains no
    machine learning and no market opinions, only plain rules, so the
    guarantees can be proven by tests.

    A side with nothing to quote comes back with size 0 and price 0.
    """

    def __init__(self, inner: Strategy, limits: RiskLimits = RiskLimits()):
        self.inner = inner
        self.limits = limits
        self.peak_equity = 0
        self.halted = False              # kill switch, once on it stays on
        self.halt_step = None
        self.interventions = Counter()   # how often each rule had to step in

    # ---------- small helpers ----------

    @staticmethod
    def _is_int(x):
        return isinstance(x, Integral) and not isinstance(x, bool)

    def _check_kill_switch(self, obs):
        if obs.reference_price is None:
            return
        equity = obs.cash + obs.inventory * obs.reference_price   # marked at PUBLIC price
        self.peak_equity = max(self.peak_equity, equity)
        if not self.halted and self.peak_equity - equity >= self.limits.max_drawdown:
            self.halted = True
            self.halt_step = obs.t

    # ---------- the one method that matters ----------

    def quote(self, obs: Observation) -> Optional[Quote]:
        L = self.limits
        self._check_kill_switch(obs)

        # Always ask the strategy, even when halted, so its own memory stays current.
        try:
            q = self.inner.quote(obs)
        except Exception:
            self.interventions["strategy_crashed"] += 1
            return None
        if q is None:
            return None

        bid_p, bid_s = q.bid_price, q.bid_size
        ask_p, ask_s = q.ask_price, q.ask_size

        # 1. each side must be made of positive whole numbers
        if not (self._is_int(bid_p) and self._is_int(bid_s) and bid_p > 0 and bid_s > 0):
            if bid_s != 0:
                self.interventions["malformed_side"] += 1
            bid_p, bid_s = 0, 0
        if not (self._is_int(ask_p) and self._is_int(ask_s) and ask_p > 0 and ask_s > 0):
            if ask_s != 0:
                self.interventions["malformed_side"] += 1
            ask_p, ask_s = 0, 0

        # 2. price sanity: no quote far away from the public reference price
        ref = obs.reference_price
        if ref is not None:
            if bid_s and abs(bid_p - ref) > L.max_price_deviation:
                self.interventions["price_band"] += 1
                bid_p, bid_s = 0, 0
            if ask_s and abs(ask_p - ref) > L.max_price_deviation:
                self.interventions["price_band"] += 1
                ask_p, ask_s = 0, 0

        # 3. size caps: one quote cannot be huge, and a full fill must not
        #    push inventory past the limit
        bid_s = min(bid_s, L.max_quote_size, L.max_inventory - obs.inventory)
        ask_s = min(ask_s, L.max_quote_size, L.max_inventory + obs.inventory)
        if bid_s <= 0:
            bid_p, bid_s = 0, 0
        if ask_s <= 0:
            ask_p, ask_s = 0, 0

        # 4. after the kill switch: only reduce what we already hold
        if self.halted:
            if obs.inventory > 0:
                bid_p, bid_s = 0, 0
                ask_s = min(ask_s, obs.inventory)
            elif obs.inventory < 0:
                ask_p, ask_s = 0, 0
                bid_s = min(bid_s, -obs.inventory)
            else:
                bid_p, bid_s, ask_p, ask_s = 0, 0, 0, 0
            if ask_s <= 0:
                ask_p, ask_s = 0, 0
            if bid_s <= 0:
                bid_p, bid_s = 0, 0

        # 5. never show a crossed market
        if bid_s and ask_s and bid_p >= ask_p:
            self.interventions["crossed"] += 1
            return None

        if not bid_s and not ask_s:
            return None
        return Quote(bid_p, bid_s, ask_p, ask_s)