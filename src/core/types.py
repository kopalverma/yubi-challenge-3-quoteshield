from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class Quote:
    """The two prices the robot shows, with how much it will trade at each."""
    bid_price: int
    bid_size: int
    ask_price: int
    ask_size: int


@dataclass(frozen=True)
class Observation:
    """Everything the robot is allowed to know at the start of a step.

    There is deliberately NO true fair value in here.
    """
    t: int
    reference_price: Optional[int]   # delayed public price feed
    last_trade_price: Optional[int]
    inventory: int
    cash: int
    # our own fills from the previous step: (signed_size, price)
    # signed_size > 0 means WE bought, < 0 means WE sold
    fills: Tuple[Tuple[int, int], ...] = ()