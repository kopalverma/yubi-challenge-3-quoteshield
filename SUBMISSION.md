# Submission

Submission Header: Problem 3 - Adversarial Market-Making Agent (QuoteShield)
Candidate Name: Kopal Verma
Institution & Roll Identifier: Vellore Institute of Technology, Bhopal | 23BCE10222
GitHub Repository Link: https://github.com/kopalverma/yubi-challenge-3-quoteshield
Target Commit Hash: 792ffda4411bd902b99e024e7f0ad7287704db95

## 1. Problem Definition

A market maker shows a bid and an ask and earns the gap. Stock piling up hurts it, as do informed traders who hit its quotes just before the price moves (adverse selection). The task: quote profitably, stay within risk limits and survive toxic flow from unseen opponents. The tournament interface was not published, so the exchange sits behind an adapter.

## 2. Solution Approach with usecase

Use case: quoting with a delayed reference price while informed traders probe the book.

From the user's side: run one command. It builds 30 simulated markets, runs four robots on each, prints a comparison and an adverse selection report, and writes output/report.html.

Trade-offs. Explicit rules, not reinforcement learning: a learned policy tends to memorise its training market, and each rule fits in one sentence. Of four defences tested on tuning markets, pulling quotes won because it alone cost nothing in calm markets (18,223 calm, 16,007 attacked, against 18,214 and 14,583 undefended).

## 3. User Interface Design

One offline HTML page, no JavaScript, with light and dark mode: summary, headline cards, comparison table, charts of one median-case attacked market, safety limits and glossary.

## 4. System Architecture & Technical Approach

Prices are integer ticks. Reference price p is the true price one step earlier. Quote centre c = p - 0.06q, with q the stock. Half spread h = 1.5 + 0.25s, with s the root of a running average of squared price changes. Bid floor(c - h), ask ceil(c + h), size 5.

Toxicity score x = 0.6 x_previous + sum over trades of max(0, size / usual size - 1.4). From x of 0.9, the agent quotes nothing for 4 steps.

A rule-based risk kernel wraps the agent. The book maps each price to a queue of orders: price-time priority, exact integer arithmetic. The robot sees only a four-method Venue interface.

## 5. Invariants, Concurrency & Edge Conditions

Tested invariants: stock never passes the limit (default 60) against hostile test strategies; only positive whole-number quotes within 30 ticks of the reference leave the kernel; after the kill switch (2,500 ticks below peak equity) stock only shrinks; the book is never crossed after matching; fill totals equal stock held, so no double fills; the robot never sees the true price; equal seeds give equal results.

Single-threaded loop. Edge cases: empty book, partial fills, double cancel, strategy crash.

## 6. Empirical Benchmarks & Performance Metrics

Environment: Windows 11, Python 3.13.0rc2, numpy 2.5.5, 16 cores, one thread (Docker pins Python 3.13.0). Simulated markets, seeds 100 to 129, never used for tuning, 2,000 steps each.

Attacked, baseline against final: average profit 14,157 against 15,477, worst market 560 against 13,969, average deepest dip 6,329 against 359, largest stock 275 against 32. Calm: 18,075 against 17,847.

Trades with the sneaky trader fell from 11,275 to 3,861 units. Per unit they gain +1.94 at once and -12.92 after 20 steps for the baseline (+2.46 and -12.34 for the final agent): the defence cuts how often we trade with that trader, not what each trade costs. The clever trader still costs about -5 per unit.

One quote() call, 20,000 calls, microseconds: p50 12.8, p99 41.6, p99.9 184.9, max 2,270.6. Throughput: about 17,000 steps per second.

## 7. Trade-Off Analysis & Scalability Limits

The final agent gives up about 1% of calm profit for much lower risk, and stepping out loses 19% of normal-customer volume.

At 10x, steps scaled linearly (10.5 times longer) and customers sub-linearly (3.7 times). The bottleneck is book depth: best price comes from min and max over all levels, so cost is linear. One market order took 2.2 microseconds at 10 levels, 166.7 at 10,000, 2,134.3 at 100,000. Our runs hold one level per side. A heap or sorted container fixes it. Split orders beat the size-based detector, so a markout signal should be added.

## 8. AI Assistance Audit Log

Tool: Claude (Anthropic, Sonnet 5.5), in chat, for design and code generation. No other AI tool. I ran every step, reviewed the outputs and chose the problem and scope.

Flaws found:
1. The first simulator had price-blind customers, so widening the spread looked like free money (profit 24,627 to 54,444). Customers now react to prices.
2. The first toxicity score was 0.43 for a large trade against a 0.9 threshold, so the alarm never fired. No profit gain exposed it. Rescaled, it is 1.10.
3. The assistant said the other defences did not help. Leaning and size cutting helped when attacked but cost profit when calm.