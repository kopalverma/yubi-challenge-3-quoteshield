"""The Adverse Selection Report.

For every trade we made, look at what the TRUE price did afterwards.
This uses the hidden true price, which is fine because it is only for
reporting, never for deciding.

markout = how much we gained (+) or lost (-) on a trade if we judge it
          by the true price some steps later.
  h=0  : at the moment of the trade -> the spread we really captured
  h=20 : twenty steps later         -> what the trade was really worth
  drift = h20 - h0                  -> negative means the price moved
          against us after we traded: adverse selection.
"""
import re
from collections import defaultdict

HORIZONS = (0, 1, 5, 20)


def counterparty_kind(who):
    """'noise3' -> 'noise', 'toxic0' -> 'toxic'."""
    return re.sub(r"\d+$", "", who)


def markouts(fill_log, path, horizons=HORIZONS):
    """Sum markouts per counterparty kind.

    Returns {kind: {"fills": n, "units": u, "m0": total, "m1": total, ...}}
    where each m<h> is the total gain in ticks over all our trades with that kind.
    """
    last = len(path) - 1
    out = defaultdict(lambda: {"fills": 0, "units": 0, **{f"m{h}": 0 for h in horizons}})
    for t, signed_size, price, who in fill_log:
        sign = 1 if signed_size > 0 else -1      # we bought: price rising is good
        units = abs(signed_size)
        row = out[counterparty_kind(who)]
        row["fills"] += 1
        row["units"] += units
        for h in horizons:
            fair_later = int(path[min(t + h, last)])
            row[f"m{h}"] += sign * (fair_later - price) * units
    return dict(out)


def merge(many):
    """Add up several markouts() results (one per market)."""
    total = {}
    for result in many:
        for kind, row in result.items():
            acc = total.setdefault(kind, {k: 0 for k in row})
            for k, v in row.items():
                acc[k] += v
    return total


def print_report(title, merged, horizons=HORIZONS):
    print(title)
    head = f"{'who traded with us':<20}{'units':>8}" + "".join(f"{'h=' + str(h):>10}" for h in horizons)
    print(head + f"{'drift':>10}")
    print("-" * len(head) + "-" * 10)
    order = [k for k in ("noise", "informed", "toxic") if k in merged]
    total_row = {k: 0 for k in next(iter(merged.values()))} if merged else {}
    for kind in order + [k for k in merged if k not in order]:
        row = merged[kind]
        for k, v in row.items():
            total_row[k] += v
        _print_row(kind, row, horizons)
    if merged:
        _print_row("ALL", total_row, horizons)


def _print_row(name, row, horizons):
    units = max(row["units"], 1)
    cells = "".join(f"{row[f'm{h}'] / units:>10.2f}" for h in horizons)
    drift = (row[f"m{horizons[-1]}"] - row["m0"]) / units
    print(f"{name:<20}{row['units']:>8}{cells}{drift:>10.2f}")



def max_drawdown(curve):
    """Deepest fall from the best profit seen so far (start counts as 0).

    [0, 5, 3, 8, 2] -> 6  (from the peak of 8 down to 2)
    """
    peak, worst = 0, 0
    for value in curve:
        peak = max(peak, value)
        worst = max(worst, peak - value)
    return worst