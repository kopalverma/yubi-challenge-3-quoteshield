import numpy as np

from src.sim.fair_value import generate_fair_value_path
from src.sim.market import Market, default_traders
from src.sim.order_book import OrderBook, Side


def run_naive_maker(market, half_spread=2, size=5):
    """A robot with no defence. It quotes around a price that is one step
    late, and returns its final profit in ticks."""
    cash, inventory, quote_ids = 0, 0, []
    for t in range(market.n_steps):
        for oid in quote_ids:
            market.book.cancel(oid)
        ref = market.start_price if t == 0 else int(market.path[t - 1])
        bid_id, _ = market.book.add_limit_order("maker", Side.BUY, ref - half_spread, size)
        ask_id, _ = market.book.add_limit_order("maker", Side.SELL, ref + half_spread, size)
        quote_ids = [bid_id, ask_id]
        for f in market.step(t):
            if f.buyer_id == "maker":
                inventory += f.size
                cash -= f.price * f.size
            if f.seller_id == "maker":
                inventory -= f.size
                cash += f.price * f.size
    return cash + inventory * int(market.path[-1])


def test_fair_value_path_is_repeatable():
    a = generate_fair_value_path(500, seed=7)
    b = generate_fair_value_path(500, seed=7)
    assert np.array_equal(a, b)
    assert (a >= 1).all()


def test_market_order_never_rests():
    book = OrderBook()
    fills = book.add_market_order("x", Side.BUY, 5)   # empty book
    assert fills == []
    assert book.best_bid() is None and book.best_ask() is None


def test_market_order_fills_partly_and_discards_rest():
    book = OrderBook()
    book.add_limit_order("mohan", Side.SELL, 22, 3)
    fills = book.add_market_order("sita", Side.BUY, 10)
    assert sum(f.size for f in fills) == 3
    assert book.best_bid() is None                    # leftover 7 was discarded


def test_same_seed_gives_same_result():
    r1 = run_naive_maker(Market(seed=11, n_steps=500))
    r2 = run_naive_maker(Market(seed=11, n_steps=500))
    assert r1 == r2


def test_attackers_hurt_a_robot_with_no_defence():
    for seed in range(5):
        clean = Market(seed, 2000, traders=default_traders([seed, 2], 5, 0, 0))
        dirty = Market(seed, 2000, traders=default_traders([seed, 2], 5, 2, 1))
        assert run_naive_maker(dirty) < run_naive_maker(clean)