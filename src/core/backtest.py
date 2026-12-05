from src.adapters.simulated import MAKER_ID, BacktestResult, SimulatedVenue  # noqa: F401
from src.core.runner import run_on_venue


def run_backtest(market, strategy, lag=1):
    """Run one robot through one fake market from start to end."""
    venue = SimulatedVenue(market, lag)
    run_on_venue(venue, strategy)
    return venue.result()