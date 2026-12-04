from typing import Optional

from src.core.types import Observation, Quote


class Strategy:
    """Every robot has one job: look at an Observation, return a Quote
    (or None to stay out of the market this step)."""

    def quote(self, obs: Observation) -> Optional[Quote]:
        raise NotImplementedError


class FixedSpreadMaker(Strategy):
    """The baseline. Quotes a fixed distance around the reference price.
    No inventory control, no cheat detection."""

    def __init__(self, start_price, half_spread=2, size=5):
        self.start_price = start_price
        self.half_spread = half_spread
        self.size = size

    def quote(self, obs: Observation) -> Optional[Quote]:
        ref = obs.reference_price if obs.reference_price is not None else self.start_price
        return Quote(ref - self.half_spread, self.size,
                    ref + self.half_spread, self.size)