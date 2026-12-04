import math
from typing import Optional

from src.core.strategy import Strategy
from src.core.types import Observation, Quote


class InventoryAwareMaker(Strategy):
    """Step 5 robot. Same idea as the baseline, plus two upgrades:

    1) Inventory skew: if it holds too much, both prices shift down
       (so it sells easier and buys harder). Too little: shift up.
    2) Volatility spread: when the reference price is jumpy, it widens
       its spread to protect itself.
    """

    def __init__(self, start_price, base_half_spread=1.5, vol_weight=0.25,
                 skew_per_unit=0.06, vol_decay=0.94, size=5):
        self.start_price = start_price
        self.base_half_spread = base_half_spread
        self.vol_weight = vol_weight
        self.skew_per_unit = skew_per_unit
        self.vol_decay = vol_decay
        self.size = size
        self._prev_ref = None
        self._var = 1.0          # running estimate of squared price change

    def _update_volatility(self, ref):
        if self._prev_ref is not None:
            change = ref - self._prev_ref
            self._var = (self.vol_decay * self._var
                         + (1 - self.vol_decay) * change * change)
        self._prev_ref = ref

    def quote(self, obs: Observation) -> Optional[Quote]:
        ref = obs.reference_price if obs.reference_price is not None else self.start_price
        self._update_volatility(ref)
        sigma = math.sqrt(self._var)

        centre = ref - self.skew_per_unit * obs.inventory
        half = self.base_half_spread + self.vol_weight * sigma

        bid = math.floor(centre - half)
        ask = math.ceil(centre + half)
        if ask <= bid:
            ask = bid + 1
        return Quote(bid, self.size, ask, self.size)