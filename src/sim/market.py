import numpy as np

from src.sim.fair_value import generate_fair_value_path
from src.sim.order_book import OrderBook
from src.sim.traders import InformedTrader, NoiseTrader, ToxicAttacker


def default_traders(seed, n_noise=5, n_informed=2, n_toxic=1):
    """Build the standard customer mix. Noise traders always get the same
    seeds for a given market seed, so adding attackers does not change
    how the normal shoppers behave."""
    seeds = np.random.SeedSequence(seed).spawn(n_noise + n_informed + n_toxic)
    traders = []
    i = 0
    for k in range(n_noise):
        traders.append(NoiseTrader(f"noise{k}", seeds[i])); i += 1
    for k in range(n_informed):
        traders.append(InformedTrader(f"informed{k}", seeds[i])); i += 1
    for k in range(n_toxic):
        traders.append(ToxicAttacker(f"toxic{k}", seeds[i])); i += 1
    return traders


class Market:
    """A fake exchange: one order book, a hidden true price, and customers."""

    def __init__(self, seed, n_steps, traders=None, start_price=10_000):
        self.n_steps = n_steps
        self.start_price = start_price
        self.book = OrderBook()
        self.path = generate_fair_value_path(
            n_steps, seed=[seed, 1], start=start_price)
        self.traders = traders if traders is not None else default_traders([seed, 2])
        self.rng = np.random.default_rng([seed, 3])
        self.fills = []

    def fair_value(self, t):
        """FOR REPORTING ONLY. The robot must never call this."""
        return int(self.path[t])

    def step(self, t):
        """Let every trader decide, then run their orders in random order.
        Returns the fills that happened in this step."""
        actions = []
        for trader in self.traders:
            for side, size in trader.act(t, self.book, self.path):
                actions.append((trader.trader_id, side, size))

        fills = []
        for i in self.rng.permutation(len(actions)):
            trader_id, side, size = actions[int(i)]
            fills.extend(self.book.add_market_order(trader_id, side, size))

        self.fills.extend(fills)
        return fills