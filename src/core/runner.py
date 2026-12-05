from src.adapters.base import Venue
from src.core.strategy import Strategy


def run_on_venue(venue: Venue, strategy: Strategy) -> None:
    """The whole robot loop. Works on any venue."""
    while venue.is_open():
        obs = venue.observe()
        venue.submit(strategy.quote(obs))
        venue.advance()