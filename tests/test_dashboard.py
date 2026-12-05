import re

from src.benchmark import START_PRICE, collect_markouts, run_comparison
from src.core.factory import build_agent
from src.core.strategy import FixedSpreadMaker
from src.dashboard import _bands, _line_chart, build_dashboard
from src.main import demo_market_results, main


def _inputs():
    seeds = range(100, 103)
    rows = run_comparison(seeds)
    mk = {"baseline": collect_markouts(lambda: FixedSpreadMaker(START_PRICE), seeds),
          "final robot": collect_markouts(lambda: build_agent(START_PRICE), seeds)}
    return rows, mk, demo_market_results()


def test_quiet_steps_are_grouped_into_bands():
    assert _bands([3, 4, 5, 9, 10, 20]) == [(3, 5), (9, 10), (20, 20)]
    assert _bands([]) == []


def test_chart_handles_a_flat_line_without_crashing():
    svg = _line_chart("flat", [("a", "base", [0] * 50)])
    assert svg.startswith("<svg") and svg.endswith("</svg>")


def test_page_has_every_section_and_works_offline():
    page = build_dashboard(*_inputs())
    for needle in ("QuoteShield", "All robots, same unseen markets",
                   "One attacked market", "Who costs us money", "How to read this page"):
        assert needle in page
    assert "http://" not in page and "https://" not in page    # nothing from the internet
    assert "<script" not in page                               # no JavaScript
    assert page.count("<svg") == page.count("</svg>") == 2


def test_page_is_the_same_every_time():
    inputs = _inputs()
    assert build_dashboard(*inputs) == build_dashboard(*inputs)


def test_main_writes_the_report_file(tmp_path):
    out = tmp_path / "nested" / "report.html"
    main(["--quick", "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert re.search(r"<h1>QuoteShield</h1>", text)