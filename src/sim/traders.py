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
    """Random shopper with no special knowledge. Harmless."""

    def __init__(self, trader_id, seed, trade_prob=0.5, max_size=3):
        super().__init__(trader_id, seed)
        self.trade_prob = trade_prob
        self.max_size = max_size

    def act(self, t, book, path):
        if self.rng.random() >= self.trade_prob:
            return []
        side = Side.BUY if self.rng.random() < 0.5 else Side.SELL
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