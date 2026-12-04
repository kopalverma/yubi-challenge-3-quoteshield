"""Small experiments you can run yourself:  python -m src.explore"""
import statistics as st

from src.core.backtest import run_backtest
from src.core.shield import QuoteShield
from src.core.smart import InventoryAwareMaker
from src.core.strategy import FixedSpreadMaker
from src.sim.market import Market, default_traders

STEPS = 2000


def make_market(seed, n_informed, n_toxic):
    traders = default_traders([seed, 2], 5, n_informed, n_toxic)
    return Market(seed, STEPS, traders=traders)


def experiment_1_compare_robots():
    print("EXPERIMENT 1: three robots, 30 markets they were never tuned on")
    print(f"{'robot':<10}{'market':<10}{'avg profit':>12}{'worst':>9}{'max stock':>11}")
    robots = [("baseline", lambda: FixedSpreadMaker(10_000)),
              ("step5", lambda: InventoryAwareMaker(10_000)),
              ("shield", lambda: QuoteShield(10_000))]
    for name, make in robots:
        for label, n_inf, n_tox in [("calm", 0, 0), ("attacked", 2, 1)]:
            rs = [run_backtest(make_market(s, n_inf, n_tox), make())
                  for s in range(100, 130)]
            pnl = [r.final_pnl for r in rs]
            stock = st.mean(r.max_abs_inventory for r in rs)
            print(f"{name:<10}{label:<10}{st.mean(pnl):>12.0f}{min(pnl):>9}{stock:>11.0f}")


class Recorder(InventoryAwareMaker):
    """Not a real robot: it only writes down the biggest trade of each step."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.log = []

    def quote(self, obs):
        self.log.append((obs.t, max((abs(s) for s, _ in obs.fills), default=0)))
        return super().quote(obs)


def experiment_2_what_attacks_look_like():
    print("\nEXPERIMENT 2: how big are the trades during an attack?")
    attack_sizes, calm_sizes = [], []
    for seed in range(8):
        market = make_market(seed, 2, 1)
        rec = Recorder(10_000)
        run_backtest(market, rec)
        path = market.path
        for t, biggest in rec.log[1:]:
            prev = t - 1                     # fills we see now happened last step
            under_attack = prev + 5 < len(path) and abs(path[prev + 5] - path[prev]) >= 8
            (attack_sizes if under_attack else calm_sizes).append(biggest)
    print(f"average biggest trade during attacks : {st.mean(attack_sizes):.2f}")
    print(f"average biggest trade in normal times: {st.mean(calm_sizes):.2f}")


if __name__ == "__main__":
    experiment_1_compare_robots()
    experiment_2_what_attacks_look_like()