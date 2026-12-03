from hypothesis import given, strategies as st

from src.sim.order_book import OrderBook, Side


def test_empty_book_has_no_prices():
    book = OrderBook()
    assert book.best_bid() is None
    assert book.best_ask() is None
    assert book.spread() is None
    assert book.mid_price() is None


def test_orders_that_do_not_cross_just_rest():
    book = OrderBook()
    _, f1 = book.add_limit_order("ravi", Side.BUY, 20, 5)
    _, f2 = book.add_limit_order("mohan", Side.SELL, 22, 5)
    assert f1 == [] and f2 == []
    assert book.best_bid() == 20
    assert book.best_ask() == 22
    assert book.spread() == 2
    assert book.mid_price() == 21


def test_crossing_order_fills_at_resting_price():
    book = OrderBook()
    book.add_limit_order("mohan", Side.SELL, 22, 5)
    _, fills = book.add_limit_order("sita", Side.BUY, 25, 5)   # willing to pay 25
    assert len(fills) == 1
    assert fills[0].price == 22                                # but pays 22
    assert fills[0].buyer_id == "sita"
    assert fills[0].seller_id == "mohan"


def test_earlier_order_at_same_price_fills_first():
    book = OrderBook()
    book.add_limit_order("A", Side.BUY, 20, 5)
    book.add_limit_order("B", Side.BUY, 20, 5)
    _, fills = book.add_limit_order("seller", Side.SELL, 20, 5)
    assert fills[0].buyer_id == "A"
    assert book.best_bid() == 20          # B is still waiting


def test_partial_fill_rests_leftover():
    book = OrderBook()
    book.add_limit_order("mohan", Side.SELL, 22, 4)
    _, fills = book.add_limit_order("sita", Side.BUY, 22, 10)
    assert fills[0].size == 4
    assert book.best_bid() == 22          # leftover 6 rests as a bid
    assert book.best_ask() is None


def test_cancelled_order_never_fills():
    book = OrderBook()
    oid, _ = book.add_limit_order("mohan", Side.SELL, 22, 5)
    assert book.cancel(oid) is True
    assert book.cancel(oid) is False      # second cancel finds nothing
    _, fills = book.add_limit_order("sita", Side.BUY, 30, 5)
    assert fills == []


@given(st.lists(
    st.tuples(st.sampled_from([Side.BUY, Side.SELL]),
              st.integers(min_value=1, max_value=50),
              st.integers(min_value=1, max_value=20)),
    max_size=200))
def test_book_is_never_crossed(orders):
    book = OrderBook()
    for i, (side, price, size) in enumerate(orders):
        book.add_limit_order(f"t{i}", side, price, size)
        bid, ask = book.best_bid(), book.best_ask()
        if bid is not None and ask is not None:
            assert bid < ask