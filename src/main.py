"""One command: python -m src.main   (add --quick for a 10 second version)

Runs every robot on markets it was never tuned on and prints the results.
"""
import argparse
import time

from src.analysis import print_report
from src.benchmark import STEPS, START_PRICE, collect_markouts, run_comparison
from src.core.factory import build_agent
from src.core.strategy import FixedSpreadMaker

HELD_OUT_SEEDS = range(100, 130)     # never used while tuning


def main(argv=None):
    parser = argparse.ArgumentParser(description="QuoteShield evaluation")
    parser.add_argument("--quick", action="store_true", help="fewer markets, faster")
    args = parser.parse_args(argv)

    seeds = list(HELD_OUT_SEEDS)[:6] if args.quick else list(HELD_OUT_SEEDS)
    started = time.time()

    print("QuoteShield: adversarially robust market-making agent")
    print(f"{len(seeds)} unseen markets x {STEPS} steps, fixed seeds, fully repeatable")
    print("profit and stock are in ticks and units\n")
    print(f"{'robot':<24}{'market':<10}{'avg profit':>11}{'std':>8}{'worst':>9}{'max stock':>11}")
    print("-" * 73)

    for name, label, s in run_comparison(seeds):
        print(f"{name:<24}{label:<10}{s['avg_profit']:>11.0f}{s['std_profit']:>8.0f}"
              f"{s['worst']:>9}{s['max_stock']:>11}")

    print("\nADVERSE SELECTION REPORT (attacked markets, gain per unit traded, in ticks)")
    print("h = steps after the trade. Negative = the price moved against us.\n")
    for name, make in [("baseline", lambda: FixedSpreadMaker(START_PRICE)),
                       ("final robot", lambda: build_agent(START_PRICE))]:
        print_report(name, collect_markouts(make, seeds))
        print()

    print(f"finished in {time.time() - started:.1f} seconds")


if __name__ == "__main__":
    main()