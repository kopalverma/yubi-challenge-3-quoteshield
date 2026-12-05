"""Lab experiments: the checks that shaped the design.

Run one at a time:   python -m src.lab 1      (then 2, 3, 4)
"""
import statistics as st
import sys

import numpy as np

from src.benchmark import make_market as new_market
from src.core.backtest import run_backtest
from src.core.shield import QuoteShield
from src.core.smart import InventoryAwareMaker
from src.core.toxicity import ToxicityDetector
from src.sim.market import Market
from src.sim.traders import InformedTrader, NoiseTrader, ToxicAttacker

SEEDS = range(10)


def old_style_market(seed, n_informed=0, n_toxic=0, steps=2000):
    """Customers that ignore prices completely (how my first simulator behaved)."""
    ss = np.random.SeedSequence([seed, 2]).spawn(5 + n_informed + n_toxic)
    traders = [NoiseTrader(f"noise{k}", ss[k], elasticity=1e9, side_scale=1e9)
               for k in range(5)]
    traders += [InformedTrader(f"informed{k}", ss[5 + k]) for k in range(n_informed)]
    traders += [ToxicAttacker(f"toxic{k}", ss[5 + n_informed + k]) for k in range(n_toxic)]
    return Market(seed, steps, traders=traders)


def avg(make_market, make_robot, n_inf=0, n_tox=0):
    rs = [run_backtest(make_market(s, n_inf, n_tox), make_robot()) for s in SEEDS]
    return st.mean(r.final_pnl for r in rs), max(r.max_abs_inventory for r in rs)


def lab1():
    print("LAB 1: a result that looked too good")
    print("Same robot, calm market. Only change: how much it widens when prices are jumpy.\n")
    print(f"{'customers':<26}{'no widening':>13}{'widen x2':>11}")
    for name, mk in [("ignore prices (old)", old_style_market),
                     ("react to prices (new)", new_market)]:
        a, _ = avg(mk, lambda: InventoryAwareMaker(10_000, base_half_spread=2, vol_weight=0))
        b, _ = avg(mk, lambda: InventoryAwareMaker(10_000, base_half_spread=2, vol_weight=2))
        print(f"{name:<26}{a:>13.0f}{b:>11.0f}")
    print("\nREAD IT: with price-blind customers, widening looks like free money.")
    print("A trick that gains this much from one line is a warning sign, not a win.")


def lab2():
    print("LAB 2: why would the stock never shrink?")
    print("Largest stock held, calm market, with and without the 'lean away' rule.\n")
    print(f"{'customers':<26}{'skew off':>10}{'skew on':>10}")
    for name, mk in [("ignore prices (old)", old_style_market),
                     ("react to prices (new)", new_market)]:
        _, off = avg(mk, lambda: InventoryAwareMaker(10_000, skew_per_unit=0.0))
        _, on = avg(mk, lambda: InventoryAwareMaker(10_000, skew_per_unit=0.06))
        print(f"{name:<26}{off:>10}{on:>10}")
    print("\nREAD IT: if customers pick buy or sell by coin toss, moving prices cannot")
    print("steer them. The robot was fine; the fake market was too simple.")


class _Recorder(InventoryAwareMaker):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows = []

    def quote(self, obs):
        self.rows.append((obs.t, obs.fills))
        return super().quote(obs)


def _auc(pos, neg):
    pos, neg = np.array(pos), np.array(neg)
    return float(np.mean([(p > neg).mean() + 0.5 * (p == neg).mean() for p in pos]))


def lab3():
    print("LAB 3: which clue separates attacks from normal trading?")
    print("0.50 = coin flip, 1.00 = perfect.\n")
    feats = {"net flow, this step": [], "net flow, last 3 steps": [], "biggest single trade": []}
    labels = []
    for seed in range(8):
        market = new_market(seed, 2, 1)
        rec = _Recorder(10_000)
        run_backtest(market, rec)
        path, flows = market.path, []
        for t, fills in rec.rows:
            flows.append(-sum(s for s, _ in fills))
            prev = t - 1
            labels.append(prev >= 0 and prev + 5 < len(path)
                          and abs(path[prev + 5] - path[prev]) >= 8)
            feats["net flow, this step"].append(abs(flows[-1]))
            feats["net flow, last 3 steps"].append(abs(sum(flows[-3:])))
            feats["biggest single trade"].append(max((abs(s) for s, _ in fills), default=0))
    labels = np.array(labels)
    for name, values in feats.items():
        v = np.array(values)
        print(f"{name:<26}{_auc(v[labels], v[~labels]):.2f}")
    print("\nREAD IT: pick the clue by measuring, not by feeling.")


def lab4():
    print("LAB 4: the detector that never fired, and the defenses compared\n")

    det = ToxicityDetector()
    for _ in range(50):
        det.update([(2, 10_000), (-2, 10_000)])
    det.update([(-5, 10_000)])
    old_scaled = (1 - det.decay) * (5 / det.typical_size - det.big_ratio)
    print(f"one size-5 trade, first (too small) scoring : {old_scaled:.2f}  -> alarm threshold 0.9 never reached")
    print(f"one size-5 trade, fixed scoring             : {det.score:.2f}  -> alarm fires\n")

    seeds = range(10)

    def run(make, n_inf, n_tox):
        rs = [run_backtest(new_market(s, n_inf, n_tox), make()) for s in seeds]
        return st.mean(r.final_pnl for r in rs)

    print(f"{'defense':<30}{'calm market':>12}{'attacked':>10}")
    for name, make in [
        ("none (inventory-aware robot)", lambda: InventoryAwareMaker(10_000)),
        ("widen the spread", lambda: QuoteShield(10_000, pull_score=99, widen=3.0)),
        ("lean the prices", lambda: QuoteShield(10_000, pull_score=99, lean=4.0)),
        ("cut the size in half", lambda: QuoteShield(10_000, pull_score=99, size_cut=0.5)),
        ("pull the quotes (final)", lambda: QuoteShield(10_000)),
    ]:
        print(f"{name:<30}{run(make, 0, 0):>12.0f}{run(make, 2, 1):>10.0f}")
    print("\nREAD IT: judge a defense on BOTH columns. Pulling quotes is the only one")
    print("that helps when attacked and costs nothing when calm.")


if __name__ == "__main__":
    labs = {"1": lab1, "2": lab2, "3": lab3, "4": lab4}
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    if which in labs:
        labs[which]()
    else:
        print("usage: python -m src.lab 1|2|3|4")