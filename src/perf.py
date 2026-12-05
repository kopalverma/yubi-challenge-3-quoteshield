"""Performance checks.   python -m src.perf   (add --quick for a fast version)

Four measurements: how long one quote takes, how many steps per second the
whole system runs, how the run time grows with 10x more steps or customers,
and how the order book slows down as it gets deeper.
"""
import argparse
import os
import platform
import time

import numpy as np

from src.benchmark import START_PRICE, make_market
from src.core.backtest import run_backtest
from src.core.factory import build_agent
from src.core.strategy import Strategy
from src.sim.market import Market, default_traders
from src.sim.order_book import OrderBook, Side


class Timed(Strategy):
    """Wraps a strategy and records how long every quote() call takes."""

    def __init__(self, inner):
        self.inner = inner
        self.nanos = []

    def quote(self, obs):
        start = time.perf_counter_ns()
        q = self.inner.quote(obs)
        self.nanos.append(time.perf_counter_ns() - start)
        return q


def percentile(values, p):
    ordered = sorted(values)
    k = min(len(ordered) - 1, max(0, round(p / 100 * (len(ordered) - 1))))
    return ordered[k]


def quote_latency(markets):
    """Time every quote() call of the final robot inside real runs. Microseconds."""
    nanos = []
    for seed in range(markets):
        robot = Timed(build_agent(START_PRICE))
        run_backtest(make_market(200 + seed, 2, 1), robot)
        nanos.extend(robot.nanos)
    us = [n / 1000 for n in nanos]
    return {"calls": len(us), "p50": percentile(us, 50), "p95": percentile(us, 95),
            "p99": percentile(us, 99), "p99.9": percentile(us, 99.9), "max": max(us)}


def run_time(steps, n_noise=5, n_informed=2, n_toxic=1):
    """Seconds to run the final robot for `steps` steps against this many customers."""
    traders = default_traders([300, 2], n_noise, n_informed, n_toxic)
    market = Market(300, steps, traders=traders, start_price=START_PRICE)
    start = time.perf_counter()
    run_backtest(market, build_agent(START_PRICE))
    return time.perf_counter() - start


def book_depth_cost(levels_list, trials):
    """Microseconds for one market order when each side holds `levels` price levels."""
    base = 1_000_000
    out = []
    for levels in levels_list:
        book = OrderBook()
        for i in range(levels):
            book.add_limit_order("a", Side.SELL, base + 1 + i, 1)
            book.add_limit_order("b", Side.BUY, base - 1 - i, 1)
        spent = 0
        for _ in range(trials):
            start = time.perf_counter_ns()
            fills = book.add_market_order("c", Side.BUY, 1)
            spent += time.perf_counter_ns() - start
            book.add_limit_order("a", Side.SELL, fills[0].price, 1)   # put it back
        out.append((levels, spent / trials / 1000))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="QuoteShield performance checks")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args(argv)
    q = args.quick

    print("ENVIRONMENT")
    print(f"python {platform.python_version()}, numpy {np.__version__}, {platform.platform()}")
    print(f"cpu cores {os.cpu_count()}, single process, one thread")
    print()

    lat = quote_latency(2 if q else 10)
    print(f"1. DECISION LATENCY: one quote() call, {lat['calls']:,} calls, microseconds")
    print("   " + "  ".join(f"{k} {v:.1f}" for k, v in lat.items() if k != "calls"))
    print()

    small, big = (1_000, 3_000) if q else (2_000, 20_000)
    t_small, t_big = run_time(small), run_time(big)
    print("2. THROUGHPUT AND 10x STEPS")
    print(f"   {small:,} steps: {t_small:.2f} s  ({small / t_small:,.0f} steps per second)")
    print(f"   {big:,} steps: {t_big:.2f} s  ({big / t_big:,.0f} steps per second)")
    print(f"   steps grew {big / small:.0f}x, time grew {t_big / t_small:.1f}x")
    print()

    t_few = run_time(small)
    t_many = run_time(small, n_noise=50, n_informed=20, n_toxic=10)
    print("3. 10x CUSTOMERS (5+2+1 against 50+20+10)")
    print(f"   {t_few:.2f} s against {t_many:.2f} s, time grew {t_many / t_few:.1f}x")
    print()

    levels = [10, 1_000, 10_000] if q else [10, 100, 1_000, 10_000, 100_000]
    print("4. ORDER BOOK DEPTH: microseconds per market order")
    prev = None
    for lv, us in book_depth_cost(levels, 100 if q else 500):
        note = f"  ({us / prev:.1f}x the row above)" if prev else ""
        print(f"   {lv:>8,} price levels: {us:>9.1f}{note}")
        prev = us


if __name__ == "__main__":
    main()