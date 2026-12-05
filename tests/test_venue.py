from src.adapters.base import Venue
from src.adapters.simulated import SimulatedVenue
from src.core.backtest import run_backtest
from src.core.factory import build_agent
from src.core.runner import run_on_venue
from src.core.shield import QuoteShield
from src.core.types import Observation, Quote
from src.main import main
from tests.test_risk import make_market


class ScriptedVenue(Venue):
    """A tiny made-up exchange. Proves the robot runs on a venue that is
    NOT our simulator, as long as it fills in the four methods."""

    def __init__(self, prices):
        self.prices = prices
        self.t = 0
        self.received = []

    def is_open(self):
        return self.t < len(self.prices)

    def observe(self):
        return Observation(self.t, self.prices[self.t], None, 0, 0, ())

    def submit(self, quote):
        self.received.append(quote)

    def advance(self):
        self.t += 1


def test_robot_runs_on_a_completely_different_venue():
    venue = ScriptedVenue([10_000 + (i % 7) for i in range(100)])
    run_on_venue(venue, build_agent())
    assert len(venue.received) == 100
    for q in venue.received:
        assert q is None or isinstance(q, Quote)


def test_venue_gives_the_robot_no_true_price():
    market = make_market(1)
    venue = SimulatedVenue(market)
    assert not hasattr(venue.observe(), "fair_value")


def test_simulated_venue_accounting_matches_the_fills():
    market = make_market(2, steps=300)
    venue = SimulatedVenue(market)
    run_on_venue(venue, QuoteShield(10_000))
    assert venue.inventory == venue.inventory_curve[-1]
    assert not venue.is_open()


def test_backtest_is_still_repeatable_after_the_refactor():
    a = run_backtest(make_market(5), build_agent())
    b = run_backtest(make_market(5), build_agent())
    assert a.pnl_curve == b.pnl_curve


def test_one_command_entrypoint_runs_and_prints(capsys):
    main(["--quick"])
    out = capsys.readouterr().out
    assert "final" in out and "finished in" in out