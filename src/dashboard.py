"""Builds one self-contained HTML page: python -m src.main writes output/report.html

No internet, no JavaScript, no extra libraries. Charts are plain SVG.
"""
import html
import math

CSS = """
:root{--bg:#fafaf7;--fg:#1c1c1a;--mute:#6b6b66;--card:#fff;--line:#e2e2dc;--grid:#eeeee8;
--base:#c0504d;--final:#1f7a8c;--band:rgba(31,122,140,.28);--pos:#1f7a4d;--neg:#b3382f;--hl:#eef6f7}
@media (prefers-color-scheme:dark){:root{--bg:#16171a;--fg:#ecece8;--mute:#9a9a94;--card:#1f2024;--line:#33343a;--grid:#2a2b30;
--base:#e07a77;--final:#4fb3c7;--band:rgba(79,179,199,.30);--pos:#58c08a;--neg:#ef7a70;--hl:#1b2a2e}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:56px}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,Segoe UI,Roboto,sans-serif}
nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px;
display:flex;gap:16px;flex-wrap:wrap;font-size:13px}
nav a{color:var(--mute);text-decoration:none} nav a:hover{color:var(--fg)}
main{max-width:980px;margin:0 auto;padding:24px 16px 70px}
h1{margin:0 0 4px;font-size:28px} h2{margin:40px 0 8px;font-size:19px} h3{margin:18px 0 6px;font-size:15px}
p{margin:6px 0} p.lead{color:var(--mute);margin:0 0 14px}
.summary{background:var(--hl);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:16px 0}
.summary ul{margin:6px 0 0;padding-left:20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:14px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.big{font-size:27px;font-weight:650;line-height:1.2} .cap{font-size:13px;margin-top:2px} .sub{font-size:12px;color:var(--mute)}
.flow{display:flex;flex-wrap:wrap;align-items:stretch;gap:6px;margin:12px 0}
.flow .box{flex:1 1 150px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:13px}
.flow .box b{display:block;margin-bottom:3px;font-size:13px}
.flow .arrow{align-self:center;color:var(--mute);font-size:20px}
table{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--line);font-size:14px}
caption{caption-side:top;text-align:left;color:var(--mute);font-size:12px;padding:0 0 4px}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}
tr.final td{background:var(--hl);font-weight:600}
td.pos{color:var(--pos)} td.neg{color:var(--neg)}
.wrap{overflow-x:auto}
svg{width:100%;height:auto;background:var(--card);border:1px solid var(--line);border-radius:10px}
.line{fill:none;stroke-width:1.7} .line.base{stroke:var(--base)} .line.final{stroke:var(--final)}
.band{fill:var(--band)} .axis{stroke:var(--mute);stroke-width:1} .grid{stroke:var(--grid);stroke-width:1}
.tick{stroke:var(--base);stroke-width:1.6} .lbl{fill:var(--mute);font-size:11px}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;margin:8px 0}
.sw{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.sw.tickm{width:3px;height:12px;border-radius:0}
.note{font-size:13px;color:var(--mute)}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
code,pre{font-family:ui-monospace,Consolas,monospace;font-size:13px}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;overflow-x:auto}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px;margin:8px 0}
summary{cursor:pointer;font-weight:600}
dt{font-weight:600;margin-top:8px} dd{margin:0 0 4px}
ul{padding-left:20px} li{margin:4px 0}
@media print{nav{display:none} body{background:#fff}}
"""

GLOSSARY = [
    ("Quote", "The two price tags the robot shows: what it will pay (bid) and what it will charge (ask), each with a size."),
    ("Spread", "The gap between the ask and the bid. This gap is how the robot earns money."),
    ("Stock (inventory)", "How many units the robot currently holds. Positive means it owns some, negative means it owes some."),
    ("Tick", "The smallest price step. Prices are whole numbers of ticks so there are no rounding errors."),
    ("Sneaky trader (toxic flow)", "A trader who knows the price is about to move and trades big right before it does."),
    ("Adverse selection", "Trading with someone who knows more than you, so the price tends to move against you after the trade."),
    ("Markout", "Judging a past trade by the true price some steps later. It shows what the trade was really worth."),
    ("Drawdown (dip)", "The biggest fall in profit from its best point so far."),
    ("Kill switch", "A rule that stops the robot taking new risk after losses pass a limit."),
]


# ---------- chart helpers ----------

def _nice_ticks(lo, hi, target=4):
    """Round, readable axis values between lo and hi."""
    span = (hi - lo) or 1
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), 10 * mag)
    ticks, v = [], math.ceil(lo / step) * step
    while v <= hi + 1e-9:
        ticks.append(v)
        v += step
    return ticks


def _bands(steps):
    """[3,4,5,9,10] -> [(3,5),(9,10)]"""
    out = []
    for s in sorted(set(steps)):
        if out and s == out[-1][1] + 1:
            out[-1] = (out[-1][0], s)
        else:
            out.append((s, s))
    return out


def _line_chart(title, series, shade_bands=(), tick_steps=(), start=0, width=900, height=250):
    """series: list of (label, css_class, values). `start` is the absolute step of
    the first value, so bands and ticks (given in absolute steps) line up."""
    n = len(series[0][2])
    pad_l, pad_r, pad_t, pad_b = 60, 14, 14, 26
    w, h = width - pad_l - pad_r, height - pad_t - pad_b
    data = [v for _, _, vals in series for v in vals]
    lo, hi = min(data + [0]), max(data + [0])
    margin = (hi - lo) * 0.05 or 1
    lo, hi = lo - margin, hi + margin

    def x_of(step):
        return pad_l + (step - start) / max(n - 1, 1) * w

    def y_of(v):
        return pad_t + h - (v - lo) / ((hi - lo) or 1) * h

    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">',
             f"<title>{html.escape(title)}</title>"]
    for tick in _nice_ticks(lo, hi):
        y = y_of(tick)
        parts.append(f'<line x1="{pad_l}" x2="{pad_l + w}" y1="{y:.1f}" y2="{y:.1f}" '
                     f'class="{"axis" if tick == 0 else "grid"}"/>')
        parts.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" class="lbl" text-anchor="end">{tick:,.0f}</text>')

    for a, b in shade_bands:
        if b < start or a > start + n - 1:
            continue
        x1, x2 = x_of(max(a, start)), x_of(min(b, start + n - 1) + 1)
        parts.append(f'<rect x="{x1:.1f}" y="{pad_t}" width="{max(x2 - x1, 2.5):.1f}" '
                     f'height="{h}" class="band"/>')

    for t in tick_steps:
        if start <= t <= start + n - 1:
            x = x_of(t)
            parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{pad_t + h - 12}" y2="{pad_t + h}" class="tick"/>')

    for _label, css, vals in series:
        pts = " ".join(f"{x_of(start + i):.1f},{y_of(v):.1f}" for i, v in enumerate(vals))
        parts.append(f'<polyline points="{pts}" class="line {css}"/>')

    parts.append(f'<text x="{pad_l}" y="{height - 7}" class="lbl">step {start}</text>')
    parts.append(f'<text x="{pad_l + w}" y="{height - 7}" class="lbl" text-anchor="end">step {start + n - 1}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _legend(base=True, final=True, ticks=False, bands=False):
    items = []
    if base:
        items.append('<span><i class="sw" style="background:var(--base)"></i>baseline robot</span>')
    if final:
        items.append('<span><i class="sw" style="background:var(--final)"></i>final robot</span>')
    if ticks:
        items.append('<span><i class="sw tickm" style="background:var(--base)"></i>sneaky trader traded with the baseline</span>')
    if bands:
        items.append('<span><i class="sw" style="background:var(--band)"></i>final robot stepped out of the market</span>')
    return f'<div class="legend">{"".join(items)}</div>'


# ---------- page pieces ----------

def _find(rows, name_part, label):
    for name, lab, stats in rows:
        if name_part in name and lab == label:
            return stats
    return None


def _kpi(value, caption, sub=""):
    return (f'<div class="card"><div class="big">{value}</div>'
            f'<div class="cap">{html.escape(caption)}</div><div class="sub">{html.escape(sub)}</div></div>')


def _markout_table(merged, title, horizons=(0, 1, 5, 20)):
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
    return (f"<table><caption>{html.escape(title)}</caption><tr><th>who traded with us</th><th>units</th>"
            f"{head}</tr>{''.join(rows)}</table>")


def _flow():
    boxes = [
        ("Public price feed", "A price board that is one step late. The robot never sees the true price."),
        ("Strategy", "Quotes around that price, leans away from stock it holds, widens when prices are jumpy."),
        ("Toxicity shield", "A large one-sided trade raises an alarm and the robot steps out for a few steps."),
        ("Risk kernel", "Plain rules that check every quote: stock cap, price band, size cap, kill switch."),
        ("Venue (adapter)", "The exchange. Our fake market is one venue, a real one only needs four methods."),
    ]
    out = []
    for i, (title, text) in enumerate(boxes):
        if i:
            out.append('<div class="arrow" aria-hidden="true">&rarr;</div>')
        out.append(f'<div class="box"><b>{html.escape(title)}</b>{html.escape(text)}</div>')
    return f'<div class="flow">{"".join(out)}</div>'


def _zoom_window(demo, before=15, after=45):
    """Pick the attack that hurt the baseline most and return (start, end), or None."""
    steps = demo["toxic_steps"]
    if not steps:
        return None
    curve = demo["baseline"].pnl_curve
    n = len(curve)
    best = min(_bands(steps), key=lambda b: curve[min(b[0] + 25, n - 1)] - curve[max(b[0] - 1, 0)])
    return max(best[0] - before, 0), min(best[0] + after, n - 1)


def _summary(rows, markouts_by_robot, settings):
    base = _find(rows, "baseline", "attacked")
    final = _find(rows, "final", "attacked")
    bt = markouts_by_robot["baseline"].get("toxic", {"units": 0})
    ft = markouts_by_robot["final robot"].get("toxic", {"units": 0})
    cut = 100 * (1 - ft["units"] / bt["units"]) if bt["units"] else 0.0
    return [
        f"Across {settings['markets']} unseen attacked markets, the final robot averaged "
        f"{final['avg_profit']:,.0f} ticks of profit against {base['avg_profit']:,.0f} for the baseline.",
        f"It never held more than {final['max_stock']} units of stock, where the baseline reached {base['max_stock']}.",
        f"It traded {cut:.0f}% less with the sneaky trader, because it steps out of the market when large one-sided trades appear.",
    ], cut


def _safety_panel(settings, kernel):
    L = settings["limits"]
    items = [("Largest stock allowed", f"{L.max_inventory} units, long or short"),
             ("Kill switch", f"after a fall of {L.max_drawdown:,} ticks from the best profit, only reducing stock is allowed"),
             ("Price band", f"quotes more than {L.max_price_deviation} ticks from the public price are rejected"),
             ("Largest single quote", f"{L.max_quote_size} units")]
    rows = "".join(f"<tr><td>{html.escape(a)}</td><td style='text-align:left'>{html.escape(b)}</td></tr>"
                   for a, b in items)
    used = dict(kernel.interventions) if kernel is not None else {}
    used_text = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in used.items()) or "none needed"
    fired = "yes" if (kernel is not None and kernel.halted) else "no"
    return (f"<table><caption>Limits in force (fixed in code, not changed by the strategy)</caption>{rows}</table>"
            f"<p class='note'>In the market shown above: kernel interventions: {html.escape(used_text)}. "
            f"Kill switch fired: {fired}.</p>")


LIMITS_TEXT = [
    "Everything runs on a fake market we built. The traders in it, including the sneaky one, are our own design, so a good result here does not prove a good result on a real exchange.",
    "The detector looks for unusually large one-sided trades. A trader who splits a big order into many small ones would get past it.",
    "The clever (informed) trader still costs money. Their trades are normal in size, so the shield does not see them. A better estimate of the true price would help.",
    "Settings were tuned on markets 0 to 9 and every number on this page comes from markets 100 to 129, which were never used for tuning.",
    "The one-step delay of the public price is an assumption. A real exchange may differ.",
]


def build_dashboard(rows, markouts_by_robot, demo, settings):
    base = _find(rows, "baseline", "attacked")
    final = _find(rows, "final", "attacked")
    bullets, cut = _summary(rows, markouts_by_robot, settings)

    cards = "".join([
        _kpi(f"{final['avg_profit']:,.0f}", "average profit when attacked", f"baseline: {base['avg_profit']:,.0f}"),
        _kpi(f"{final['max_stock']}", "largest stock ever held", f"baseline: {base['max_stock']}"),
        _kpi(f"{final['avg_dip']:,.0f}", "average deepest dip in profit", f"baseline: {base['avg_dip']:,.0f}"),
        _kpi(f"{final['worst']:,}", "worst market of the batch", f"baseline: {base['worst']:,}"),
        _kpi(f"{cut:.0f}%", "fewer trades with the sneaky trader", "the shield steps out of the market"),
    ])

    table_rows = "".join(
        f"<tr class='{'final' if 'final' in n else ''}'><td>{html.escape(n)}</td><td>{lab}</td>"
        f"<td>{s['avg_profit']:,.0f}</td><td>{s['std_profit']:,.0f}</td><td>{s['worst']:,}</td>"
        f"<td>{s['avg_dip']:,.0f}</td><td>{s['max_stock']}</td></tr>"
        for n, lab, s in rows)

    b, f = demo["baseline"], demo["final"]
    profit_chart = _line_chart(
        "Profit over time in one attacked market",
        [("baseline", "base", b.pnl_curve), ("final robot", "final", f.pnl_curve)],
        shade_bands=_bands(f.quiet_steps), tick_steps=demo["toxic_steps"])
    stock_chart = _line_chart(
        "Stock held over time in one attacked market",
        [("baseline", "base", b.inventory_curve), ("final robot", "final", f.inventory_curve)])

    win = _zoom_window(demo)
    if win:
        a, z = win
        base0, fin0 = b.pnl_curve[max(a - 1, 0)], f.pnl_curve[max(a - 1, 0)]
        zoom_chart = _line_chart(
            "Profit during the attack that hurt the baseline most (rebased to zero at the start)",
            [("baseline", "base", [v - base0 for v in b.pnl_curve[a:z + 1]]),
             ("final robot", "final", [v - fin0 for v in f.pnl_curve[a:z + 1]])],
            shade_bands=_bands(f.quiet_steps), tick_steps=demo["toxic_steps"], start=a)
        zoom_html = (f"<p class='lead'>Steps {a} to {z} of the same market, the attack that cost the baseline the most. "
                     f"Both lines start from zero so the change is easy to compare.</p>"
                     f"{_legend(ticks=True, bands=True)}{zoom_chart}")
    else:
        zoom_html = "<p class='lead'>The sneaky trader did not trade with the baseline in this market.</p>"

    bullets_html = "".join(f"<li>{html.escape(t)}</li>" for t in bullets)
    limits_html = "".join(f"<li>{html.escape(t)}</li>" for t in LIMITS_TEXT)
    gloss = "".join(f"<dt>{html.escape(a)}</dt><dd>{html.escape(b_)}</dd>" for a, b_ in GLOSSARY)
    seeds = settings["seeds"]

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>QuoteShield report</title>
<style>{CSS}</style></head><body>
<nav><a href="#top">Summary</a><a href="#how">How it works</a><a href="#results">Results</a>
<a href="#market">One market</a><a href="#zoom">Attack zoom</a><a href="#adverse">Who costs us money</a>
<a href="#safety">Safety</a><a href="#limits">Limits</a><a href="#run">Run it</a><a href="#glossary">Glossary</a></nav>
<main id="top">
<h1>QuoteShield</h1>
<p class="lead">A market-making robot. It earns the small gap between its buy and sell prices, and protects itself from traders who know more than it does.</p>

<div class="summary"><b>In three lines</b><ul>{bullets_html}</ul></div>
<div class="cards">{cards}</div>

<h2 id="how">How the robot works</h2>
<p class="lead">Every price the robot shows passes through these five stages, left to right.</p>
{_flow()}

<h2 id="results">Results on unseen markets</h2>
<p class="lead">Every robot ran on the same {settings['markets']} markets, which were never used for tuning. Calm markets have only normal shoppers. Attacked markets add two clever traders and one sneaky trader.</p>
<div class="wrap"><table><caption>Profit and stock are in ticks and units. Spread of results: smaller means steadier. Dip: biggest fall from the best profit so far.</caption>
<tr><th>robot</th><th>market</th><th>avg profit</th><th>spread of results</th><th>worst</th><th>avg dip</th><th>max stock</th></tr>{table_rows}</table></div>

<h2 id="market">One attacked market, step by step</h2>
<p class="lead">Market seed {demo['seed']}, chosen as the market where the final robot beat the baseline by the median amount: not the best case and not the worst.</p>
{_legend(ticks=True, bands=True)}
<h3>Profit</h3>{profit_chart}
<h3>Stock held</h3>{stock_chart}

<h2 id="zoom">Zoom on the worst attack</h2>
{zoom_html}

<h2 id="adverse">Who costs us money (adverse selection)</h2>
<p class="lead">Gain per unit traded, in ticks, judged by the true price h steps after each trade. Negative means the price moved against us. A sneaky trader looks fine at h=0 and loses later.</p>
<div class="two"><div class="wrap">{_markout_table(markouts_by_robot["baseline"], "Baseline robot")}</div>
<div class="wrap">{_markout_table(markouts_by_robot["final robot"], "Final robot")}</div></div>

<h2 id="safety">Safety limits</h2>
<p class="lead">The risk kernel is plain code with no opinions. Whatever the strategy asks for, these limits hold.</p>
{_safety_panel(settings, demo.get("kernel"))}

<h2 id="limits">Honest limits</h2>
<details open><summary>What these results do not show</summary><ul>{limits_html}</ul></details>

<h2 id="run">Run it yourself</h2>
<p class="lead">{settings['markets']} markets (seeds {seeds.start} to {seeds.stop - 1}), {settings['steps']:,} steps each, start price {settings['start_price']:,} ticks. Fixed seeds, so the numbers repeat exactly.</p>
<pre>docker build -t quoteshield .
docker run --rm quoteshield

python -m src.main          # same thing without Docker
python -m pytest -q         # the test suite</pre>

<h2 id="glossary">Glossary</h2>
<details><summary>Plain-English meanings</summary><dl>{gloss}</dl></details>
</main></body></html>"""


def write_dashboard(path, rows, markouts_by_robot, demo, settings):
    import os
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build_dashboard(rows, markouts_by_robot, demo, settings))
    return path