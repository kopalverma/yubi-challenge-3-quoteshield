import re

from src.benchmark import START_PRICE, STEPS, collect_markouts, run_comparison
from src.core.factory import build_agent
from src.core.risk import RiskLimits
from src.core.strategy import FixedSpreadMaker
from src.dashboard import _bands, _line_chart, _nice_ticks, build_dashboard
from src.main import demo_market_results, main, pick_median_index

SEEDS = range(100, 104)


def _inputs():
    rows = run_comparison(SEEDS)
    mk = {"baseline": collect_markouts(lambda: FixedSpreadMaker(START_PRICE), SEEDS),
          "final robot": collect_markouts(lambda: build_agent(START_PRICE), SEEDS)}
    settings = {"markets": len(SEEDS), "steps": STEPS, "start_price": START_PRICE,
                "seeds": SEEDS, "limits": RiskLimits()}
    return rows, mk, demo_market_results(SEEDS), settings


def test_quiet_steps_are_grouped_into_bands():
    assert _bands([3, 4, 5, 9, 10, 20]) == [(3, 5), (9, 10), (20, 20)]
    assert _bands([]) == []


def test_axis_ticks_are_round_and_inside_the_range():
    ticks = _nice_ticks(-101, 38)
    assert ticks == sorted(ticks) and all(-101 <= t <= 38 for t in ticks)
    assert 0 in ticks and len(ticks) >= 3
    assert _nice_ticks(5, 5)            # a flat range must not crash


def test_chart_handles_a_flat_line_without_crashing():
    svg = _line_chart("flat", [("a", "base", [0] * 50)])
    assert svg.startswith("<svg") and svg.endswith("</svg>")


def test_zoomed_chart_keeps_bands_and_ticks_inside_its_window():
    svg = _line_chart("zoom", [("a", "base", [0, 1, 2, 3, 4])], start=100,
                      shade_bands=[(0, 5), (102, 103), (900, 901)], tick_steps=[50, 101, 999])
    assert svg.count('class="band"') == 1       # only the band inside steps 100 to 104
    assert svg.count('class="tick"') == 1


def test_median_pick_is_neither_best_nor_worst():
    diffs = [500, -300, 120, 900, 40]
    assert diffs[pick_median_index(diffs)] == 120
    assert pick_median_index([7]) == 0


def test_page_has_every_section_and_works_offline():
    page = build_dashboard(*_inputs())
    for needle in ("In three lines", "How the robot works", "Results on unseen markets",
                   "One attacked market", "Zoom on the worst attack", "Who costs us money",
                   "Safety limits", "Honest limits", "Run it yourself", "Glossary"):
        assert needle in page
    assert "http://" not in page and "https://" not in page    # nothing from the internet
    assert "<script" not in page                               # no JavaScript
    assert page.count("<svg") == page.count("</svg>") >= 2


def test_every_navigation_link_points_to_a_real_section():
    page = build_dashboard(*_inputs())
    for target in re.findall(r'<a href="#([a-z]+)">', page):
        assert f'id="{target}"' in page


def test_page_is_the_same_every_time():
    inputs = _inputs()
    assert build_dashboard(*inputs) == build_dashboard(*inputs)


def test_main_writes_the_report_file(tmp_path):
    out = tmp_path / "nested" / "report.html"
    main(["--quick", "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert re.search(r"<h1>QuoteShield</h1>", text)