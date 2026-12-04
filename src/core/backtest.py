from dataclasses import dataclass, field

from src.core.types import Observation
from src.sim.order_book import Side

MAKER_ID = "maker"


@dataclass
class BacktestResult:
    final_pnl: int
    max_abs_inventory: int
    n_fills: int
    pnl_curve: list = field(default_factory=list)
    inventory_curve: list = field(default_factory=list)


def run_backtest(market, strategy, lag=1):
    """Run one robot through one market from start to end.

    Each step: cancel old quotes, ask the robot for new quotes, place them,
    let the customers trade, then update cash and inventory from our fills.
    """
    cash, inventory = 0, 0
    quote_ids = []
    last_trade_price = None
    pnl_curve, inventory_curve = [], []
    n_fills, max_inv = 0, 0
    prev_fills = ()

    for t in range(market.n_steps):
        for oid in quote_ids:
            market.book.cancel(oid)
        quote_ids = []

        # delayed public price feed: the true price from `lag` steps ago
        reference = int(market.path[t - lag]) if t >= lag else market.start_price

        obs = Observation(t, reference, last_trade_price, inventory, cash, prev_fills)
        q = strategy.quote(obs)

        if q is not None and 0 < q.bid_price < q.ask_price \
                and q.bid_size > 0 and q.ask_size > 0:
            bid_id, _ = market.book.add_limit_order(
                MAKER_ID, Side.BUY, q.bid_price, q.bid_size)
            ask_id, _ = market.book.add_limit_order(
                MAKER_ID, Side.SELL, q.ask_price, q.ask_size)
            quote_ids = [bid_id, ask_id]

        my_fills = []
        for f in market.step(t):
            last_trade_price = f.price
            if f.buyer_id == MAKER_ID:
                inventory += f.size
                cash -= f.price * f.size
                n_fills += 1
                my_fills.append((f.size, f.price))
            if f.seller_id == MAKER_ID:
                inventory -= f.size
                cash += f.price * f.size
                n_fills += 1
                my_fills.append((-f.size, f.price))
        prev_fills = tuple(my_fills)

        max_inv = max(max_inv, abs(inventory))
        # fair value is used here only to REPORT profit, never to decide
        pnl_curve.append(cash + inventory * market.fair_value(t))
        inventory_curve.append(inventory)

    return BacktestResult(pnl_curve[-1], max_inv, n_fills, pnl_curve, inventory_curve)