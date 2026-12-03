from collections import deque
from dataclasses import dataclass
from enum import Enum


class Side(Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass
class Order:
    order_id: int
    trader_id: str
    side: Side
    price: int       # in ticks (integer), never a float
    size: int        # integer units
    timestamp: int   # grows with every event, gives time priority


@dataclass
class Fill:
    price: int
    size: int
    buyer_id: str
    seller_id: str
    timestamp: int


class OrderBook:
    """A limit order book with price-time priority.

    bids: price -> queue of buy orders (oldest first)
    asks: price -> queue of sell orders (oldest first)
    """

    def __init__(self):
        self.bids = {}
        self.asks = {}
        self.orders = {}     # order_id -> Order, so cancel is fast
        self._next_id = 1
        self._clock = 0

    def _tick(self):
        self._clock += 1
        return self._clock

    # ---------- adding orders ----------

    def add_limit_order(self, trader_id, side, price, size):
        """Add an order. Returns (order_id, fills).

        The order first tries to match against the other side.
        Whatever size is left rests on the board.
        """
        if not isinstance(price, int) or not isinstance(size, int):
            raise TypeError("price and size must be integers (ticks and units)")
        if price <= 0 or size <= 0:
            raise ValueError("price and size must be positive")

        order = Order(self._next_id, trader_id, side, price, size, self._tick())
        self._next_id += 1

        fills = self._match(order)

        if order.size > 0:
            self._rest(order)

        return order.order_id, fills

    def add_market_order(self, trader_id, side, size):
        """Trade immediately at whatever prices are on the board.
        Any size that cannot be filled is thrown away (never rests).
        Returns the list of Fills.
        """
        if not isinstance(size, int) or size <= 0:
            raise ValueError("size must be a positive integer")

        # a price so extreme that it always crosses the other side
        price = 10**12 if side == Side.BUY else 1
        order = Order(self._next_id, trader_id, side, price, size, self._tick())
        self._next_id += 1
        return self._match(order)

    def _match(self, order):
        """Trade the new order against the opposite side while prices cross."""
        fills = []

        if order.side == Side.BUY:
            book = self.asks
            pick_best = min                              # buyer wants the cheapest seller
            crosses = lambda p: p <= order.price
        else:
            book = self.bids
            pick_best = max                              # seller wants the highest buyer
            crosses = lambda p: p >= order.price

        while order.size > 0 and book:
            best_price = pick_best(book)
            if not crosses(best_price):
                break

            queue = book[best_price]
            resting = queue[0]                           # oldest order at this price
            traded = min(order.size, resting.size)

            if order.side == Side.BUY:
                buyer, seller = order.trader_id, resting.trader_id
            else:
                buyer, seller = resting.trader_id, order.trader_id

            # the trade happens at the price already on the board
            fills.append(Fill(best_price, traded, buyer, seller, self._tick()))

            order.size -= traded
            resting.size -= traded

            if resting.size == 0:
                queue.popleft()
                del self.orders[resting.order_id]
                if not queue:
                    del book[best_price]

        return fills

    def _rest(self, order):
        """Put leftover size on the board."""
        book = self.bids if order.side == Side.BUY else self.asks
        if order.price not in book:
            book[order.price] = deque()
        book[order.price].append(order)
        self.orders[order.order_id] = order

    # ---------- cancelling ----------

    def cancel(self, order_id):
        """Remove a resting order. Returns True if it existed."""
        order = self.orders.pop(order_id, None)
        if order is None:
            return False

        book = self.bids if order.side == Side.BUY else self.asks
        queue = book[order.price]
        queue.remove(order)
        if not queue:
            del book[order.price]
        return True

    # ---------- reading the board ----------

    def best_bid(self):
        return max(self.bids) if self.bids else None

    def best_ask(self):
        return min(self.asks) if self.asks else None

    def spread(self):
        bid, ask = self.best_bid(), self.best_ask()
        if bid is None or ask is None:
            return None
        return ask - bid

    def mid_price(self):
        bid, ask = self.best_bid(), self.best_ask()
        if bid is None or ask is None:
            return None
        return (bid + ask) / 2