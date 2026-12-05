import statistics as st

from src.analysis import markouts, max_drawdown, merge
from src.core.backtest import run_backtest
from src.core.factory import build_agent
from src.core.shield import QuoteShield
from src.core.smart import InventoryAwareMaker
from src.core.strategy import FixedSpreadMaker
from src.sim.market import Market, default_traders

START_PRICE = 10_000
STEPS = 2_000

ROBOTS = [
    ("baseline", lambda: FixedSpreadMaker(START_PRICE)),
    ("inventory-aware", lambda: InventoryAwareMaker(START_PRICE)),
    ("shield", lambda: QuoteShield(START_PRICE)),
    ("shield+kernel (final)", lambda: build_agent(START_PRICE)),
]

CONDITIONS = [
    ("calm", 0, 0),
    ("attacked", 2, 1),
]


def make_market(seed, n_informed, n_toxic, steps=STEPS):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, steps, traders=traders, start_price=START_PRICE)


def evaluate(make_robot, seeds, n_informed, n_toxic, steps=STEPS):
    """Run one robot on many markets and summarise."""
    results = [run_backtest(make_market(s, n_informed, n_toxic, steps), make_robot())
               for s in seeds]
    pnl = [r.final_pnl for r in results]
    dips = [max_drawdown(r.pnl_curve) for r in results]
    return {
        "markets": len(pnl),
        "avg_profit": st.mean(pnl),
        "std_profit": st.stdev(pnl) if len(pnl) > 1 else 0.0,
        "worst": min(pnl),
        "max_stock": max(r.max_abs_inventory for r in results),
        "avg_dip": st.mean(dips),
        "worst_dip": max(dips),
    }


def run_comparison(seeds, steps=STEPS):
    rows = []
    for name, make in ROBOTS:
        for label, n_inf, n_tox in CONDITIONS:
            rows.append((name, label, evaluate(make, seeds, n_inf, n_tox, steps)))
    return rows


def collect_markouts(make_robot, seeds, n_informed=2, n_toxic=1, steps=STEPS):
    """Adverse-selection markouts for one robot, added up over many markets."""
    many = []
    for s in seeds:
        market = make_market(s, n_informed, n_toxic, steps)
        result = run_backtest(market, make_robot())
        many.append(markouts(result.fill_log, market.path))
    return merge(many)