"""Builds one self-contained HTML page: python -m src.main writes output/report.html

No internet, no JavaScript, no extra libraries. Charts are plain SVG.
"""
import html

DEMO_SEED = 101


def _scale(values, lo, hi, size):
    span = (hi - lo) or 1
    return [size - (v - lo) / span * size for v in values]


def _line_chart(title, series, shade_bands=(), tick_steps=(), width=900, height=230):
    """series: list of (label, css_class, values). Returns an SVG string."""
    n = len(series[0][2])
    pad_l, pad_r, pad_t, pad_b = 56, 12, 12, 24
    w, h = width - pad_l - pad_r, height - pad_t - pad_b
    all_vals = [v for _, _, vals in series for v in vals]
    lo, hi = min(all_vals + [0]), max(all_vals + [0])
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">']

    for a, b in shade_bands:                       # quiet periods of the final robot
        x1 = pad_l + a / max(n - 1, 1) * w
        x2 = pad_l + (b + 1) / max(n - 1, 1) * w
        parts.append(f'<rect x="{x1:.1f}" y="{pad_t}" width="{max(x2 - x1, 1):.1f}" '
                     f'height="{h}" class="band"/>')

    zero_y = pad_t + _scale([0], lo, hi, h)[0]
    parts.append(f'<line x1="{pad_l}" x2="{pad_l + w}" y1="{zero_y:.1f}" y2="{zero_y:.1f}" class="axis"/>')
    for frac in (0, 0.5, 1):
        val = lo + (hi - lo) * (1 - frac)
        y = pad_t + h * frac
        parts.append(f'<text x="{pad_l - 6}" y="{y + 4:.1f}" class="lbl" text-anchor="end">{val:,.0f}</text>')

    for t in tick_steps:                           # when the sneaky trader hit the baseline
        x = pad_l + t / max(n - 1, 1) * w
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{pad_t + h - 6}" y2="{pad_t + h}" class="tick"/>')

    for label, css, vals in series:
        ys = _scale(vals, lo, hi, h)
        pts = " ".join(f"{pad_l + i / max(n - 1, 1) * w:.1f},{pad_t + y:.1f}" for i, y in enumerate(ys))
        parts.append(f'<polyline points="{pts}" class="line {css}"/>')

    parts.append(f'<text x="{pad_l}" y="{height - 6}" class="lbl">step 0</text>')
    parts.append(f'<text x="{pad_l + w}" y="{height - 6}" class="lbl" text-anchor="end">step {n - 1}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _bands(steps):
    """[3,4,5,9,10] -> [(3,5),(9,10)]"""
    out = []
    for s in sorted(set(steps)):
        if out and s == out[-1][1] + 1:
            out[-1] = (out[-1][0], s)
        else:
            out.append((s, s))
    return out


def _find(rows, name_part, label):
    for name, lab, stats in rows:
        if name_part in name and lab == label:
            return stats
    return None


def _kpi(value, caption, sub=""):
    return (f'<div class="card"><div class="big">{value}</div>'
            f'<div class="cap">{html.escape(caption)}</div><div class="sub">{html.escape(sub)}</div></div>')


def _markout_table(merged, horizons=(0, 1, 5, 20)):
    head = "".join(f"<th>h={h}</th>" for h in horizons)
    rows = []
    for kind in ("noise", "informed", "toxic"):
        if kind not in merged:
            continue
        r = merged[kind]
        u = max(r["units"], 1)
        cells = "".join(f'<td class="{"neg" if r[f"m{h}"] < 0 else "pos"}">{r[f"m{h}"] / u:.2f}</td>'
                        for h in horizons)
        rows.append(f"<tr><td>{kind}</td><td>{r['units']:,}</td>{cells}</tr>")
    return f"<table><tr><th>who traded with us</th><th>units</th>{head}</tr>{''.join(rows)}</table>"


def build_dashboard(rows, markouts_by_robot, demo):
    """rows: run_comparison output. markouts_by_robot: {name: merged markouts}.
    demo: dict with baseline/final results for one market plus its toxic steps."""
    base = _find(rows, "baseline", "attacked")
    final = _find(rows, "final", "attacked")
    base_tox = markouts_by_robot["baseline"].get("toxic", {"units": 0})
    final_tox = markouts_by_robot["final robot"].get("toxic", {"units": 0})
    cut = 100 * (1 - final_tox["units"] / base_tox["units"]) if base_tox["units"] else 0.0

    cards = "".join([
        _kpi(f"{final['avg_profit']:,.0f}", "average profit when attacked",
             f"baseline: {base['avg_profit']:,.0f}"),
        _kpi(f"{final['max_stock']}", "largest stock ever held",
             f"baseline: {base['max_stock']}"),
        _kpi(f"{final['worst']:,}", "worst market of the batch",
             f"baseline: {base['worst']:,}"),
        _kpi(f"{cut:.0f}%", "fewer trades with the sneaky trader",
             "the defense steps out of the market"),
    ])

    table_rows = "".join(
        f"<tr><td>{html.escape(n)}</td><td>{lab}</td><td>{s['avg_profit']:,.0f}</td>"
        f"<td>{s['std_profit']:,.0f}</td><td>{s['worst']:,}</td><td>{s['max_stock']}</td></tr>"
        for n, lab, s in rows)

    b, f = demo["baseline"], demo["final"]
    profit_chart = _line_chart(
        "Profit over time", [("baseline", "base", b.pnl_curve), ("final robot", "final", f.pnl_curve)],
        shade_bands=_bands(f.quiet_steps), tick_steps=demo["toxic_steps"])
    stock_chart = _line_chart(
        "Stock held over time", [("baseline", "base", b.inventory_curve), ("final robot", "final", f.inventory_curve)])

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>QuoteShield report</title>
<style>
:root{{--bg:#fafaf7;--fg:#1c1c1a;--mute:#6b6b66;--card:#fff;--line:#e2e2dc;--base:#c0504d;--final:#1f7a8c;--band:rgba(31,122,140,.14);--pos:#1f7a4d;--neg:#b3382f}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16171a;--fg:#ecece8;--mute:#9a9a94;--card:#1f2024;--line:#33343a;--base:#e07a77;--final:#4fb3c7;--band:rgba(79,179,199,.18);--pos:#58c08a;--neg:#ef7a70}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,Segoe UI,Roboto,sans-serif}}
main{{max-width:960px;margin:0 auto;padding:28px 16px 60px}}
h1{{margin:0 0 4px;font-size:26px}} h2{{margin:34px 0 8px;font-size:18px}}
p.lead{{color:var(--mute);margin:0 0 20px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}}
.big{{font-size:28px;font-weight:650}} .cap{{font-size:13px}} .sub{{font-size:12px;color:var(--mute)}}
table{{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--line);font-size:14px}}
th,td{{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right}} th:first-child,td:first-child{{text-align:left}}
td.pos{{color:var(--pos)}} td.neg{{color:var(--neg)}}
.wrap{{overflow-x:auto}}
svg{{width:100%;height:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}}
.line{{fill:none;stroke-width:1.6}} .line.base{{stroke:var(--base)}} .line.final{{stroke:var(--final)}}
.band{{fill:var(--band)}} .axis{{stroke:var(--line)}} .tick{{stroke:var(--base);stroke-width:1.2;opacity:.8}}
.lbl{{fill:var(--mute);font-size:11px}}
.legend span{{display:inline-block;margin-right:16px;font-size:13px}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}}
ul{{padding-left:18px}} li{{margin:4px 0}}
</style></head><body><main>
<h1>QuoteShield</h1>
<p class="lead">A market-making robot that earns the small gap between buy and sell prices, and protects itself from traders who know more than it does.</p>

<div class="cards">{cards}</div>

<h2>All robots, same unseen markets</h2>
<div class="wrap"><table><tr><th>robot</th><th>market</th><th>avg profit</th><th>spread of results</th><th>worst</th><th>max stock</th></tr>{table_rows}</table></div>

<h2>One attacked market, step by step</h2>
<p class="lead">Market seed {DEMO_SEED}. Red marks along the bottom: moments the sneaky trader traded with the baseline. Blue bands: steps where the final robot stepped out of the market.</p>
<div class="legend"><span><i class="dot" style="background:var(--base)"></i>baseline</span><span><i class="dot" style="background:var(--final)"></i>final robot</span></div>
<h3>Profit</h3>{profit_chart}
<h3>Stock held</h3>{stock_chart}

<h2>Who costs us money (adverse selection)</h2>
<p class="lead">Gain per unit traded, in ticks, judged by the true price h steps after each trade. Negative means the price moved against us.</p>
<h3>Baseline</h3><div class="wrap">{_markout_table(markouts_by_robot["baseline"])}</div>
<h3>Final robot</h3><div class="wrap">{_markout_table(markouts_by_robot["final robot"])}</div>

<h2>How to read this page</h2>
<ul>
<li><b>Profit and stock</b> are measured in ticks and units on fake markets that the robot was never tuned on.</li>
<li><b>Spread of results</b> is how much the profit changes from one market to another. Smaller means steadier.</li>
<li>The robot never sees the true price. The report uses it only afterwards, to judge each trade.</li>
<li>All numbers come from fixed seeds, so running it again gives the same page.</li>
</ul>
</main></body></html>"""


def write_dashboard(path, rows, markouts_by_robot, demo):
    import os
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build_dashboard(rows, markouts_by_robot, demo))
    return path