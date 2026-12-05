"""One command: python -m src.main   (add --quick for a 10 second version)

Runs every robot on markets it was never tuned on, prints the results,
and writes a report page to output/report.html.
"""
import argparse
import os
import time

from src.analysis import print_report
from src.benchmark import STEPS, START_PRICE, collect_markouts, make_market, run_comparison
from src.core.backtest import run_backtest
from src.core.factory import build_agent
from src.core.risk import RiskLimits
from src.core.strategy import FixedSpreadMaker
from src.dashboard import write_dashboard

HELD_OUT_SEEDS = range(100, 130)     # never used while tuning


def pick_median_index(differences):
    """Index of the median value, ties broken by position. Not the best, not the worst."""
    order = sorted(range(len(differences)), key=lambda i: (differences[i], i))
    return order[len(order) // 2]


def demo_market_results(seeds):
    """Pick the attacked market where the final robot beat the baseline by the
    median amount, and keep both runs for the report charts."""
    runs = []
    for seed in seeds:
        base = run_backtest(make_market(seed, 2, 1), FixedSpreadMaker(START_PRICE))
        kernel = build_agent(START_PRICE)
        final = run_backtest(make_market(seed, 2, 1), kernel)
        runs.append((seed, base, final, kernel))
    pick = pick_median_index([final.final_pnl - base.final_pnl for _s, base, final, _k in runs])
    seed, base, final, kernel = runs[pick]
    toxic_steps = sorted({t for t, _s, _p, who in base.fill_log if who.startswith("toxic")})
    return {"seed": seed, "baseline": base, "final": final, "kernel": kernel,
            "toxic_steps": toxic_steps}


def main(argv=None):
    parser = argparse.ArgumentParser(description="QuoteShield evaluation")
    parser.add_argument("--quick", action="store_true", help="fewer markets, faster")
    parser.add_argument("--out", default=os.path.join("output", "report.html"),
                        help="where to write the report page")
    args = parser.parse_args(argv)

    seeds = list(HELD_OUT_SEEDS)[:6] if args.quick else list(HELD_OUT_SEEDS)
    started = time.time()

    print("QuoteShield: adversarially robust market-making agent")
    print(f"{len(seeds)} unseen markets x {STEPS} steps, fixed seeds, fully repeatable")
    print("profit and stock are in ticks and units\n")
    print(f"{'robot':<24}{'market':<10}{'avg profit':>11}{'std':>8}{'worst':>9}{'avg dip':>9}{'max stock':>11}")
    print("-" * 82)

    rows = run_comparison(seeds)
    for name, label, s in rows:
        print(f"{name:<24}{label:<10}{s['avg_profit']:>11.0f}{s['std_profit']:>8.0f}"
              f"{s['worst']:>9}{s['avg_dip']:>9.0f}{s['max_stock']:>11}")

    print("\nADVERSE SELECTION REPORT (attacked markets, gain per unit traded, in ticks)")
    print("h = steps after the trade. Negative = the price moved against us.\n")
    markouts_by_robot = {}
    for name, make in [("baseline", lambda: FixedSpreadMaker(START_PRICE)),
                       ("final robot", lambda: build_agent(START_PRICE))]:
        markouts_by_robot[name] = collect_markouts(make, seeds)
        print_report(name, markouts_by_robot[name])
        print()

    settings = {"markets": len(seeds), "steps": STEPS, "start_price": START_PRICE,
                "seeds": range(seeds[0], seeds[-1] + 1), "limits": RiskLimits()}
    path = write_dashboard(args.out, rows, markouts_by_robot,
                           demo_market_results(seeds), settings)
    print(f"report page written to {path}")
    print(f"finished in {time.time() - started:.1f} seconds")


if __name__ == "__main__":
    main()