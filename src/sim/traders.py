import math

import numpy as np

from src.sim.order_book import Side


class Trader:
    """Base class. A trader looks at the market and returns a list of
    (side, size) market orders it wants to send this step."""

    def __init__(self, trader_id, seed):
        self.trader_id = trader_id
        self.rng = np.random.default_rng(seed)

    def act(self, t, book, path):
        return []


class NoiseTrader(Trader):
    """Random shopper with no special knowledge, but not a fool:
    - trades less often when the spread is wide
    - leans towards whichever side looks cheaper"""

    def __init__(self, trader_id, seed, trade_prob=0.5, max_size=3,
                 comfy_spread=4, elasticity=4.0, side_scale=3.0):
        super().__init__(trader_id, seed)
        self.trade_prob = trade_prob
        self.max_size = max_size
        self.comfy_spread = comfy_spread   # spread (ticks) they accept without fuss
        self.elasticity = elasticity       # smaller = more price sensitive
        self.side_scale = side_scale       # smaller = lean harder to the cheaper side

    def act(self, t, book, path):
        prob = self.trade_prob
        spread = book.spread()
        if spread is not None and spread > self.comfy_spread:
            # wider spread than they like -> they trade less often
            prob *= math.exp(-(spread - self.comfy_spread) / self.elasticity)
        if self.rng.random() >= prob:
            return []

        # a lower ask pulls buyers, a higher bid pulls sellers
        p_buy = 0.5
        bid, ask = book.best_bid(), book.best_ask()
        if bid is not None and ask is not None:
            ref = int(path[max(t - 1, 0)])     # the same delayed public price
            p_buy = 1.0 / (1.0 + math.exp(-((ref - bid) - (ask - ref)) / self.side_scale))
        side = Side.BUY if self.rng.random() < p_buy else Side.SELL
        size = int(self.rng.integers(1, self.max_size + 1))
        return [(side, size)]


class InformedTrader(Trader):
    """Knows today's true price. Buys when the board is too cheap,
    sells when the board is too expensive."""

    def __init__(self, trader_id, seed, edge=1, size=2):
        super().__init__(trader_id, seed)
        self.edge = edge
        self.size = size

    def act(self, t, book, path):
        fair = int(path[t])
        ask, bid = book.best_ask(), book.best_bid()
        if ask is not None and fair - ask >= self.edge:
            return [(Side.BUY, self.size)]
        if bid is not None and bid - fair >= self.edge:
            return [(Side.SELL, self.size)]
        return []


class ToxicAttacker(Trader):
    """Sees a few steps into the future. When a big move is coming,
    it rushes in with large orders in the winning direction."""

    def __init__(self, trader_id, seed, lookahead=5, trigger=8, burst_size=5):
        super().__init__(trader_id, seed)
        self.lookahead = lookahead
        self.trigger = trigger
        self.burst_size = burst_size

    def act(self, t, book, path):
        future = int(path[min(t + self.lookahead, len(path) - 1)])
        move = future - int(path[t])
        if move >= self.trigger:
            return [(Side.BUY, self.burst_size)]
        if move <= -self.trigger:
            return [(Side.SELL, self.burst_size)]
        return []