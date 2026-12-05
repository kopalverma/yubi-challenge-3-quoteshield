# QuoteShield

A market-making agent for Problem 3 of the Yubi Engineering Campus Challenge.

A market maker keeps a buy price and a sell price on the board and earns the gap between them. The risk is a trader who knows the price is about to move. Every trade with that person looks fine at the time and loses money a few steps later. QuoteShield quotes around a delayed public price, keeps its stock small, watches for unusually large one-sided trades, and steps out of the market when it sees them. A rule-based risk layer checks every quote before it leaves, and the strategy cannot override it.

The full write-up is in SUBMISSION.md.

## Run it

```
docker build -t quoteshield . && docker run --rm quoteshield
```

Windows PowerShell 5 does not support `&&`. Run the two commands on separate lines.

Without Docker, using Python 3.13:

```
pip install -r requirements.txt
python -m src.main
```

The run itself took about 20 to 25 seconds on a laptop, plus the Docker build time. `python -m src.main --quick` uses 6 markets and finishes in a few seconds.

## What you get

a table and a report, and writes a page

1. A table comparing four robots on 30 markets that were never used for tuning. Each robot runs once with only normal customers (calm) and once with clever and sneaky traders added (attacked).
2. An adverse selection report. For every trade it checks how the true price moved afterwards, split by who traded with us.
3. A page at `output/report.html` with the same numbers, charts of one attacked market, and a short glossary.

The page is written inside the container. To copy it to your machine:

```
docker run --rm -v "${PWD}/output:/app/output" quoteshield      # PowerShell
docker run --rm -v "$(pwd)/output:/app/output" quoteshield      # bash
```

## Layout

```
README.md          this file
SUBMISSION.md      the technical write-up
Dockerfile         pinned Python image, runs python -m src.main
requirements.txt   pinned dependencies
src/
  main.py          the one-command entry point
  benchmark.py     runs every robot on the same markets
  analysis.py      adverse selection and drawdown measures
  dashboard.py     writes output/report.html
  perf.py          latency and scaling checks
  explore.py       small experiments behind the design
  lab.py           the experiments that caught our mistakes
  core/            strategy, toxicity shield, risk kernel, runner
  sim/             order book, hidden price, customers, market
  adapters/        the venue interface and the simulated venue
tests/             unit, edge case and invariant tests
```

## How the agent decides

Every quote passes through the same stages, in this order.

The strategy (`core/smart.py`) quotes a small distance around a public price that arrives one step late. It moves both prices away from the side it holds too much of, and it widens the spread when recent price changes are large. The volatility estimate is a running average, so nothing about the market is hardcoded.

The toxicity shield (`core/shield.py`, `core/toxicity.py`) compares each trade with the usual trade size. A trade much larger than usual raises a score, and when the score passes a threshold the robot shows no quotes for a few steps. A market order that meets an empty board is thrown away, so the trader has nothing to hit.

The risk kernel (`core/risk.py`) wraps any strategy and checks each quote. Prices and sizes must be positive whole numbers, the price must be within 30 ticks of the public price, the size is capped so a full fill cannot push stock past 60 units, and crossed quotes are dropped. If equity falls 2,500 ticks from its peak, a kill switch turns on and the robot may only reduce what it holds. The kernel has no learning and no market opinions, which is why its guarantees can be tested thoroughly.

The venue (`adapters/`) is the only thing the robot talks to. It has four methods, and our fake market is one implementation.

## Design choices

Rules instead of reinforcement learning. A learned policy tends to memorise the market it was trained on, and the challenge disqualifies over-fitted solutions. Every behaviour here can be explained in one sentence.

A venue adapter. The exchange interface for the tournament was not documented, so the robot only sees an observation and returns a quote. A different exchange needs one new class:

```python
class MyExchange(Venue):
    def is_open(self): ...
    def observe(self): ...        # return an Observation
    def submit(self, quote): ...  # replace our current quotes
    def advance(self): ...        # wait for the next tick, read our fills
```

An exchange that pushes events over a websocket would need a small wrapper that buffers the events and answers on each tick.

Customers that react to prices. The first version of the simulator had customers who ignored prices, which made a wider spread look like free money. Customers now trade less often when the spread is wide and lean toward the cheaper side. `python -m src.lab 1` reproduces the original mistake.

## Tests

```
python -m pytest -q
```

The suite covers the order book, the simulator, each robot, the risk kernel, the venue, the report and the performance tools. The risk tests feed the kernel random hostile strategies, with huge sizes, crossed prices, decimals and crashes, and check after every step that stock never passes the limit. Other checked properties: the robot never receives the true price, the same seed always gives the same result, and the report page needs no internet.

## Reproducibility

Dependencies are pinned in `requirements.txt` and the Dockerfile pins the Python image. All randomness is seeded. Settings were chosen on markets 0 to 9, and every reported number comes from markets 100 to 129.

Extra scripts: `python -m src.explore` and `python -m src.lab 1` (design experiments), and `python -m src.perf` (latency and scaling).

## Limits

- The market is simulated. The clever and sneaky traders are our own design.
- The detector looks for large trades. An order split into many small pieces would get past it.
- The clever trader still costs money, because our quotes are slightly stale. A better estimate of the true price would help.
- The one-step delay of the public price is an assumption.