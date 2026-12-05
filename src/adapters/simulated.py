from dataclasses import dataclass, field
from typing import Optional

from src.adapters.base import Venue
from src.core.types import Observation, Quote
from src.sim.order_book import Side

MAKER_ID = "maker"


@dataclass
class BacktestResult:
    final_pnl: int
    max_abs_inventory: int
    n_fills: int
    pnl_curve: list = field(default_factory=list)
    inventory_curve: list = field(default_factory=list)
    # for reports only: (step, signed_size, price, who traded with us)
    fill_log: list = field(default_factory=list)
    # for reports only: steps where the robot chose to show no quotes at all
    quiet_steps: list = field(default_factory=list)


class SimulatedVenue(Venue):
    """Our own fake exchange, wrapped so it looks like any other venue."""

    def __init__(self, market, lag=1):
        self.market = market
        self.lag = lag
        self.t = 0
        self.cash = 0
        self.inventory = 0
        self._quote_ids = []
        self._last_trade_price = None
        self._prev_fills = ()
        self._n_fills = 0
        self._max_inv = 0
        self.pnl_curve, self.inventory_curve = [], []
        self.fill_log = []
        self.quiet_steps = []

    def is_open(self):
        return self.t < self.market.n_steps

    def observe(self):
        m = self.market
        # delayed public price feed: the true price from `lag` steps ago
        ref = int(m.path[self.t - self.lag]) if self.t >= self.lag else m.start_price
        return Observation(self.t, ref, self._last_trade_price,
                           self.inventory, self.cash, self._prev_fills)

    def submit(self, q: Optional[Quote]):
        book = self.market.book
        for oid in self._quote_ids:
            book.cancel(oid)
        self._quote_ids = []
        if q is None:
            self.quiet_steps.append(self.t)
            return
        has_bid = q.bid_size > 0 and q.bid_price > 0
        has_ask = q.ask_size > 0 and q.ask_price > 0
        if has_bid and has_ask and q.bid_price >= q.ask_price:
            return                                   # crossed quotes are ignored
        if has_bid:
            oid, _ = book.add_limit_order(MAKER_ID, Side.BUY, q.bid_price, q.bid_size)
            self._quote_ids.append(oid)
        if has_ask:
            oid, _ = book.add_limit_order(MAKER_ID, Side.SELL, q.ask_price, q.ask_size)
            self._quote_ids.append(oid)

    def advance(self):
        my_fills = []
        for f in self.market.step(self.t):
            self._last_trade_price = f.price
            if f.buyer_id == MAKER_ID:
                self.inventory += f.size
                self.cash -= f.price * f.size
                self._n_fills += 1
                my_fills.append((f.size, f.price))
                self.fill_log.append((self.t, f.size, f.price, f.seller_id))
            if f.seller_id == MAKER_ID:
                self.inventory -= f.size
                self.cash += f.price * f.size
                self._n_fills += 1
                my_fills.append((-f.size, f.price))
                self.fill_log.append((self.t, -f.size, f.price, f.buyer_id))
        self._prev_fills = tuple(my_fills)
        self._max_inv = max(self._max_inv, abs(self.inventory))
        # fair value is used here only to REPORT profit, never to decide
        self.pnl_curve.append(self.cash + self.inventory * self.market.fair_value(self.t))
        self.inventory_curve.append(self.inventory)
        self.t += 1

    def result(self) -> BacktestResult:
        return BacktestResult(self.pnl_curve[-1], self._max_inv, self._n_fills,
                              self.pnl_curve, self.inventory_curve, self.fill_log,
                              self.quiet_steps)