from abc import ABC, abstractmethod
from typing import Optional

from src.core.types import Observation, Quote


class Venue(ABC):
    """The ONLY thing a robot ever talks to.

    To run the robot on a different exchange, write one new class that
    fills in these four methods. The strategy and the risk kernel do not change.
    """

    @abstractmethod
    def is_open(self) -> bool:
        """True while the market is still running."""

    @abstractmethod
    def observe(self) -> Observation:
        """Everything the robot is allowed to know right now."""

    @abstractmethod
    def submit(self, quote: Optional[Quote]) -> None:
        """Replace our current quotes with these (None = show nothing).
        A side with size 0 means 'no quote on that side'."""

    @abstractmethod
    def advance(self) -> None:
        """Let time pass: customers trade, our fills come back."""