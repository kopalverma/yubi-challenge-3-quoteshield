"""Builds one self-contained HTML page: python -m src.main writes output/report.html

No internet, no JavaScript, no extra libraries. Charts are plain SVG.
"""
import html
import math

CSS = """
:root{
  --bg:#ffffff; --panel:#f5f7fa; --card:#ffffff; --fg:#111827; --mute:#374151;
  --line:#c9d1dc; --grid:#e1e6ed; --accent:#1d4ed8; --tint:#eaf1ff;
  --base:#d9640a; --final:#1f5fd6; --sneaky:#c8102e; --quiet:#12805c; --band:rgba(18,128,92,.28);
  --pos:#0b7a4b; --neg:#c0152f; --code-bg:#0f172a; --code-fg:#e5e7eb;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0e1117; --panel:#151a22; --card:#171c25; --fg:#f1f4f9; --mute:#bcc5d3;
  --line:#2e3644; --grid:#252c38; --accent:#8ab4ff; --tint:#18253f;
  --base:#ff9a4d; --final:#6ea8ff; --sneaky:#ff6b81; --quiet:#3ddc97; --band:rgba(61,220,151,.30);
  --pos:#4fdc9b; --neg:#ff7b8c; --code-bg:#0a0d12; --code-fg:#e5e7eb;
}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:84px}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.65 system-ui,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}

nav{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--line)}
nav .inner{max-width:1040px;margin:0 auto;padding:12px 24px;display:flex;align-items:center;gap:8px;overflow-x:auto;white-space:nowrap}
nav .brand{font-weight:800;margin-right:16px;letter-spacing:-.01em}
nav a{color:var(--mute);text-decoration:none;font-size:14px;font-weight:550;padding:8px 14px;border-radius:999px}
nav a:hover{background:var(--panel);color:var(--fg)}

main{max-width:1040px;margin:0 auto;padding:48px 24px 96px}
section{margin-top:72px}
header.hero{margin-bottom:8px}
h1{margin:0 0 12px;font-size:40px;line-height:1.15;letter-spacing:-.02em}
.hero p{margin:0;max-width:720px;font-size:18px;color:var(--mute)}
h2{margin:0 0 6px;font-size:24px;letter-spacing:-.01em}
h3{margin:28px 0 10px;font-size:16px}
p.lead{margin:0 0 20px;color:var(--mute);max-width:760px}
.note{font-size:14px;color:var(--mute);margin-top:12px}

.summary{margin:32px 0 28px;padding:6px 0 6px 20px;border-left:5px solid var(--accent)}
.summary b{display:block;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin-bottom:6px}
.summary ul{margin:0;padding-left:20px} .summary li{margin:6px 0;font-size:17px}

.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px 18px 16px}
.card .cap{font-size:14px;color:var(--mute);font-weight:550;min-height:3.4em}
.card .big{font-size:34px;font-weight:750;line-height:1.2;margin:6px 0 4px;letter-spacing:-.02em}
.card .sub{font-size:14px;color:var(--mute)}

.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;counter-reset:step}
.flow .box{position:relative;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px 16px 16px;font-size:14.5px;color:var(--mute)}
.flow .box::before{counter-increment:step;content:counter(step);display:inline-flex;align-items:center;justify-content:center;
width:26px;height:26px;border-radius:50%;background:var(--accent);color:var(--bg);font-weight:700;font-size:13px;margin-bottom:10px}
.flow .box b{display:block;color:var(--fg);font-size:16px;margin-bottom:4px}

table{border-collapse:collapse;width:100%;font-size:15px;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
caption{caption-side:top;text-align:left;color:var(--mute);font-size:14px;padding:0 0 10px}
th{background:var(--panel);font-size:13.5px;font-weight:650;color:var(--mute);white-space:nowrap}
th,td{padding:12px 14px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}
tbody tr:last-child td{border-bottom:0}
tr.final td{background:var(--tint);font-weight:700}
.tag{display:inline-block;padding:2px 10px;border:1px solid var(--line);border-radius:999px;font-size:13px;color:var(--mute)}
td.pos{color:var(--pos);font-weight:600} td.neg{color:var(--neg);font-weight:600}
.wrap{overflow-x:auto}

svg{display:block;width:100%;height:auto;background:var(--card);border:1px solid var(--line);border-radius:14px}
.line{fill:none;stroke-width:2.2;stroke-linejoin:round} .line.base{stroke:var(--base)} .line.final{stroke:var(--final)}
.band{fill:var(--band)} .tick{stroke:var(--sneaky);stroke-width:2.4}
.axis{stroke:var(--mute);stroke-width:1.2} .grid{stroke:var(--grid);stroke-width:1}
.lbl{fill:var(--mute);font-size:12px}
.legend{display:flex;flex-wrap:wrap;gap:8px 28px;margin:4px 0 14px;font-size:14px;color:var(--fg)}
.legend span{display:inline-flex;align-items:center;gap:8px}
.sw-line{width:22px;height:5px;border-radius:3px}
.sw-tick{width:4px;height:16px;border-radius:1px;background:var(--sneaky)}
.sw-band{width:18px;height:16px;border-radius:3px;background:var(--band);border:1px solid var(--quiet)}

.two{display:grid;grid-template-columns:repeat(2,1fr);gap:20px}
.keys{width:100%}
.keys td:first-child{font-weight:650;width:230px}
.keys td:last-child{text-align:left;color:var(--mute)}
details{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 20px}
summary{cursor:pointer;font-weight:700}
details ul{margin:12px 0 4px;padding-left:20px} details li{margin:8px 0;color:var(--mute)}
dl{display:grid;grid-template-columns:repeat(2,1fr);gap:4px 32px;margin:14px 0 4px}
dt{font-weight:700;margin-top:10px} dd{margin:0;color:var(--mute)}
pre{background:var(--code-bg);color:var(--code-fg);border-radius:12px;padding:16px 20px;overflow-x:auto;font:14px/1.7 ui-monospace,Consolas,monospace;margin:0}
footer{margin-top:72px;padding-top:20px;border-top:1px solid var(--line);font-size:14px;color:var(--mute)}

@media (max-width:860px){
  main{padding:32px 18px 72px} section{margin-top:56px} h1{font-size:32px}
  .cards{grid-template-columns:repeat(2,1fr)} .flow{grid-template-columns:1fr}
  .two,dl{grid-template-columns:1fr}
}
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


def _line_chart(title, series, shade_bands=(), tick_steps=(), start=0, width=960, height=300):
    """series: list of (label, css_class, values). `start` is the absolute step of
    the first value, so bands and ticks (given in absolute steps) line up."""
    n = len(series[0][2])
    pad_l, pad_r, pad_t, pad_b = 64, 16, 16, 30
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
            parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{pad_t + h - 16}" y2="{pad_t + h}" class="tick"/>')

    for _label, css, vals in series:
        pts = " ".join(f"{x_of(start + i):.1f},{y_of(v):.1f}" for i, v in enumerate(vals))
        parts.append(f'<polyline points="{pts}" class="line {css}"/>')

    parts.append(f'<text x="{pad_l}" y="{height - 8}" class="lbl">step {start}</text>')
    parts.append(f'<text x="{pad_l + w}" y="{height - 8}" class="lbl" text-anchor="end">step {start + n - 1}</text>')
    parts.append("</svg>")
    return "".join(parts)


def _legend(base=True, final=True, ticks=False, bands=False):
    items = []
    if base:
        items.append('<span><i class="sw-line" style="background:var(--base)"></i>Baseline robot</span>')
    if final:
        items.append('<span><i class="sw-line" style="background:var(--final)"></i>Final robot</span>')
    if ticks:
        items.append('<span><i class="sw-tick"></i>Sneaky trader traded with the baseline</span>')
    if bands:
        items.append('<span><i class="sw-band"></i>Final robot stepped out of the market</span>')
    return f'<div class="legend">{"".join(items)}</div>'


# ---------- page pieces ----------

def _find(rows, name_part, label):
    for name, lab, stats in rows:
        if name_part in name and lab == label:
            return stats
    return None


def _kpi(caption, value, sub):
    return (f'<div class="card"><div class="cap">{html.escape(caption)}</div>'
            f'<div class="big">{value}</div><div class="sub">{html.escape(sub)}</div></div>')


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
    return (f"<table><caption>{html.escape(title)}</caption><thead><tr><th>Trader type</th>"
            f"<th>Units</th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def _flow():
    boxes = [
        ("Public price feed", "A price board that is one step late. The robot never sees the true price."),
        ("Strategy", "Quotes around that price, leans away from stock it holds, widens when prices are jumpy."),
        ("Toxicity shield", "A large one-sided trade raises an alarm and the robot steps out for a few steps."),
        ("Risk kernel", "Plain rules check every quote: stock cap, price band, size cap, kill switch."),
        ("Venue (adapter)", "The exchange. Our fake market is one venue. A real one needs only four methods."),
    ]
    inner = "".join(f'<div class="box"><b>{html.escape(t)}</b>{html.escape(x)}</div>' for t, x in boxes)
    return f'<div class="flow">{inner}</div>'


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
             ("Kill switch", f"after a fall of {L.max_drawdown:,} ticks from the best profit, the robot may only reduce stock"),
             ("Price band", f"quotes more than {L.max_price_deviation} ticks from the public price are rejected"),
             ("Largest single quote", f"{L.max_quote_size} units")]
    rows = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td></tr>" for a, b in items)
    used = dict(kernel.interventions) if kernel is not None else {}
    used_text = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in used.items()) or "none needed"
    fired = "yes" if (kernel is not None and kernel.halted) else "no"
    return (f'<table class="keys"><tbody>{rows}</tbody></table>'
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
        _kpi("Average profit when attacked", f"{final['avg_profit']:,.0f}", f"baseline: {base['avg_profit']:,.0f}"),
        _kpi("Largest stock ever held", f"{final['max_stock']}", f"baseline: {base['max_stock']}"),
        _kpi("Average deepest dip in profit", f"{final['avg_dip']:,.0f}", f"baseline: {base['avg_dip']:,.0f}"),
        _kpi("Fewer trades with the sneaky trader", f"{cut:.0f}%", "the shield steps out of the market"),
    ])

    table_rows = "".join(
        f"<tr class='{'final' if 'final' in n else ''}'><td>{html.escape(n)}</td>"
        f"<td style='text-align:left'><span class='tag'>{lab}</span></td>"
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
        zoom_html = (f"<p class='lead'>Steps {a} to {z} of the same market: the attack that cost the baseline the most. "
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
<nav><div class="inner">
<a href="#top">Summary</a><a href="#how">How it works</a><a href="#results">Results</a>
<a href="#market">Charts</a><a href="#adverse">Adverse selection</a>
<a href="#safety">Safety</a><a href="#limits">Limits</a><a href="#run">Run it</a><a href="#glossary">Glossary</a></div></nav>
<main id="top">
<header class="hero"><h1>QuoteShield</h1>
<p>A market-making robot. It earns the small gap between its buy and sell prices, and protects itself from traders who know more than it does.</p></header>

<div class="summary"><b>In three lines</b><ul>{bullets_html}</ul></div>
<div class="cards">{cards}</div>

<section id="how"><h2>How the robot works</h2>
<p class="lead">Every price the robot shows passes through these five stages, in order.</p>
{_flow()}</section>

<section id="results"><h2>Results on unseen markets</h2>
<p class="lead">Every robot ran on the same {settings['markets']} markets, which were never used for tuning. Calm markets have only normal shoppers. Attacked markets add two clever traders and one sneaky trader.</p>
<div class="wrap"><table><caption>Profit and stock are in ticks and units. Spread of results: smaller means steadier. Dip: the biggest fall from the best profit so far.</caption>
<thead><tr><th>Robot</th><th style="text-align:left">Market</th><th>Avg profit</th><th>Spread of results</th><th>Worst</th><th>Avg dip</th><th>Max stock</th></tr></thead>
<tbody>{table_rows}</tbody></table></div></section>

<section id="market"><h2>One attacked market, step by step</h2>
<p class="lead">Market seed {demo['seed']}, chosen as the market where the final robot beat the baseline by the median amount: not the best case and not the worst.</p>
{_legend(ticks=True, bands=True)}
<h3>Profit</h3>{profit_chart}
<h3>Stock held</h3>{stock_chart}</section>

<section id="zoom"><h2>Zoom on the worst attack</h2>
{zoom_html}</section>

<section id="adverse"><h2>Who costs us money</h2>
<p class="lead">Gain per unit traded, in ticks, judged by the true price h steps after each trade. Negative means the price moved against us. A sneaky trader looks fine at h=0 and loses later. This is called adverse selection.</p>
<div class="two"><div class="wrap">{_markout_table(markouts_by_robot["baseline"], "Baseline robot")}</div>
<div class="wrap">{_markout_table(markouts_by_robot["final robot"], "Final robot")}</div></div></section>

<section id="safety"><h2>Safety limits</h2>
<p class="lead">The risk kernel is plain code with no opinions. Whatever the strategy asks for, these limits hold.</p>
{_safety_panel(settings, demo.get("kernel"))}</section>

<section id="limits"><h2>Honest limits</h2>
<details open><summary>What these results do not show</summary><ul>{limits_html}</ul></details></section>

<section id="run"><h2>Run it yourself</h2>
<p class="lead">{settings['markets']} markets (seeds {seeds.start} to {seeds.stop - 1}), {settings['steps']:,} steps each, start price {settings['start_price']:,} ticks. Fixed seeds, so the numbers repeat exactly.</p>
<pre>docker build -t quoteshield .
docker run --rm quoteshield

python -m src.main          # same thing without Docker
python -m pytest -q         # the test suite</pre></section>

<section id="glossary"><h2>Glossary</h2>
<details><summary>Plain-English meanings</summary><dl>{gloss}</dl></details></section>

<footer>QuoteShield. All numbers come from fixed seeds, so running the program again gives the same page.</footer>
</main></body></html>"""


def write_dashboard(path, rows, markouts_by_robot, demo, settings):
    import os
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build_dashboard(rows, markouts_by_robot, demo, settings))
    return path