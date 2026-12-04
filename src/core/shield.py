import math
from typing import Optional

from src.core.smart import InventoryAwareMaker
from src.core.toxicity import ToxicityDetector
from src.core.types import Observation, Quote


class QuoteShield(InventoryAwareMaker):
    """The full robot: the Step 5 robot plus a defense against toxic flow.

    Main defense: when a suspicious large one-sided trade shows up, STOP
    quoting for a few steps (the 'pull' defense). An attacker cannot trade
    against an empty board.

    widen, lean and size_cut are extra knobs, switched off by default
    because they did not help in our tests (see SUBMISSION.md).
    """

    def __init__(self, start_price, pull_score=0.9, cooldown=4,
                 widen=0.0, lean=0.0, size_cut=0.0, **kw):
        super().__init__(start_price, **kw)
        self.det = ToxicityDetector()
        self.pull_score = pull_score
        self.cooldown = cooldown
        self.widen = widen
        self.lean_ticks = lean
        self.size_cut = size_cut
        self._pull_left = 0

    def quote(self, obs: Observation) -> Optional[Quote]:
        self.det.update(obs.fills)
        base = super().quote(obs)            # also keeps volatility up to date
        score = self.det.score

        if score >= self.pull_score:
            self._pull_left = self.cooldown
        if self._pull_left > 0:
            self._pull_left -= 1
            return None

        extra = self.widen * score
        shift = self.lean_ticks * self.det.direction * min(score, 2.0)
        bid = math.floor(base.bid_price + shift - extra)
        ask = math.ceil(base.ask_price + shift + extra)
        size = max(1, int(round(self.size * (1 - self.size_cut * min(score, 1.0)))))
        if ask <= bid:
            ask = bid + 1
        return Quote(bid, size, ask, size)