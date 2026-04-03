# Week 6 — Optimisation and Intelligence Upgrade

## What This Week Adds

Week 6 begins after your system has been live for its first week with real money. The foundation works. Now you make it smarter.

This week adds Fibonacci retracement as a 5th confidence factor, a market regime detector that knows when to be quiet, two professional performance metrics, automated monthly reporting, and a structured knowledge base audit system.

---

## Prerequisites

- Weeks 1–5 complete
- System live and trading
- At least a few completed trades in your logs

Some features (Recovery Factor, Expectancy) require completed trade data to compute meaningful results. They will show "Pending" until you have at least 5 completed trades.

---

## New Files This Week

| File | Purpose |
|---|---|
| `core/fibonacci_engine.py` | Fibonacci retracement level detection |
| `core/regime_detector.py` | Market regime classification (5 labels) |
| `core/performance_review.py` | Monthly auto-report + advanced metrics |
| `core/kb_audit.py` | Monthly knowledge base health audit |

---

## Day 36 — Fibonacci Retracement Engine

Fibonacci retracement identifies support and resistance zones by measuring price pullbacks from recent highs to lows. When your scanner detects a coin near a key Fibonacci level with other indicators also confirming, the probability of a successful trade is meaningfully higher.

### Key levels and bonus points

| Level | Meaning | Confidence Bonus |
|---|---|---|
| 23.6% | Shallow retracement | +3 points |
| 38.2% | Common in uptrend | +8 points |
| 50.0% | Psychological midpoint | +10 points |
| 61.8% | Golden ratio — strongest | +15 points |
| 78.6% | Deep retracement | +5 points |

These bonus points are added on top of the existing 0–100 confidence score. A setup at the 61.8% level can score up to 115.

### Test it

```bash
python core/fibonacci_engine.py
```

**Expected output:**
```
Fibonacci Analysis for SOL:
  Nearest Level: 61%
  Distance: 0.84%
  Bonus Points: 15
  Swing High: 142.8000
  Swing Low: 98.2000
```

Your Telegram alerts now show the Fibonacci level and bonus points for each signal.

---

## Day 37 — Market Regime Detector

60–70% of crypto market time is sideways or ranging rather than trending. Without regime detection, you can't tell the difference between a broken system and a quiet market.

### 5 regime labels

| Regime | Market Condition | System Behaviour |
|---|---|---|
| STRONG_UPTREND | BTC well above EMAs, RSI 50–70 | Normal operation, full position sizes |
| WEAK_UPTREND | BTC slightly above EMAs | Normal operation, slight caution |
| SIDEWAYS | EMAs flat, low ATR | Reduced signals — this is correct |
| WEAK_DOWNTREND | BTC below EMAs | Avoid new longs |
| STRONG_DOWNTREND | BTC significantly below EMAs | No new signals |

### Test it

```bash
python core/regime_detector.py
```

**Expected output:**
```
Market Regime: WEAK_UPTREND
Description: BTC in a mild uptrend. Proceed with normal caution.
```

The regime is now included in every morning briefing on Telegram.

---

## Day 38 — Advanced Performance Metrics

Two metrics are added to Dashboard Tab 4 that are more meaningful than raw win rate alone.

### Recovery Factor

```
Recovery Factor = Net Profit / Maximum Drawdown
```

| Value | Interpretation |
|---|---|
| Above 3.0 | Excellent |
| Above 2.0 | Good |
| 1.0–2.0 | Acceptable |
| Below 1.0 | Losses exceeding drawdown |

### Expectancy

```
Expectancy = (Win Rate × Avg Win) - (Loss Rate × Avg Loss)
```

A positive expectancy means the strategy makes money per trade on average, regardless of win rate. This is the number that truly matters.

A system with 40% win rate and 3:1 reward-to-risk has positive expectancy. A system with 70% win rate and 0.5:1 reward-to-risk has negative expectancy and loses money over time.

Both metrics show as "Pending" until you have at least 5 completed trades.

---

## Day 39 — Monthly Performance Review

On the 1st of every month at 8:00 AM, a full performance report is automatically sent to your Telegram and saved to `logs/`.

### What the report covers

- Total trades this month and all-time
- Win rate and total P&L
- Recovery Factor and Expectancy
- Top performing coins
- Knowledge base statistics
- Recommendations for next month based on your metrics

### Run manually to test

```bash
python core/performance_review.py
```

The report is also saved to `logs/monthly_report_YYYY_MM.txt` for your records.

---

## Day 40 — Knowledge Base Monthly Audit

On the 1st of every month at 8:30 AM, the KB audit checks:

- Which RSS feeds are still working
- How many chunks came from each source
- Which ebooks are loaded and their file sizes
- Which book to add this month (from a 12-month reading plan)

### Run manually to test

```bash
python core/kb_audit.py
```

### Monthly ebook reading plan

The audit includes a built-in 12-month ebook plan. Adding one new book per month keeps your knowledge base growing and the AI's reasoning improving over time.

### Fix broken RSS feeds

If the audit shows any feeds as FAILED, update the URLs in `core/kb_audit.py`. RSS feed URLs change occasionally — run the audit monthly to catch these early.

---

## Day 41 — Re-Backtest with Fibonacci

Run the backtester with the Fibonacci factor now integrated:

```bash
python core/backtester.py BTC/USDT ETH/USDT SOL/USDT AVAX/USDT LINK/USDT
```

**Expected result:** Fewer trades than before (Fibonacci filters weaker entries) but higher win rate and improved profit factor. Quality over quantity is the goal.

Compare against your Week 4 baseline results saved in your notes file.

---

## Day 42 — System Snapshot and Month 2 Priorities

Run the final health check to confirm everything still works after all Week 6 changes:

```bash
python core/health_check.py
```

All 7 checks must still pass.

### Month 2 priorities

1. Run `performance_review.py` on the 1st of each month — do not skip it
2. Add one new ebook from the monthly plan in `kb_audit.py`
3. Review win rate monthly — if below 45% for two consecutive months, adjust `CONFIDENCE_THRESHOLD` in `.env`
4. Run the backtester on 3 coins monthly to verify strategy remains valid
5. If capital grows significantly from profits, increase position sizes proportionally

### When to add new features

**Do not add new features until the current system is stable and profitable for at least 2 months.**

A system that works consistently for 3 months with real money is worth more than any new feature. Build new features only when you have a solid baseline to compare against.

---

## Week 6 Complete Checklist

- [ ] Fibonacci engine computing levels and bonuses correctly
- [ ] Regime detector classifying current market correctly
- [ ] Dashboard Tab 4 showing Recovery Factor and Expectancy
- [ ] Monthly performance review runs and sends to Telegram
- [ ] Knowledge base audit runs and shows source health
- [ ] Re-backtest shows improved profit factor vs Week 4 baseline
- [ ] All 7 health checks still passing after all changes

---

## CryptoMind is Complete

You have built a personal AI crypto trading agent from scratch:

- Watches markets 24/7 via WebSocket
- Reasons from your personal knowledge base
- Scores signals with 5 factors including Fibonacci
- Detects market regime and adjusts accordingly
- Requires your approval before every trade
- Places OCO orders (stop + target) simultaneously
- Monitors in real-time and alerts on stop proximity
- Protects capital with 3-layer circuit breakers
- Logs every trade for tax reporting
- Reports performance monthly automatically
- Audits and grows its knowledge base over time

**The most important question to ask every day:**

*Did I understand WHY the system made that call — win or lose?*

That understanding compounds over time. The system teaches you markets by showing you real reasoning on real money every day.

---

## Troubleshooting

**Fibonacci bonus always 0**
Increase `PROXIMITY_THRESHOLD` in `fibonacci_engine.py` from 0.015 to 0.025 for more volatile altcoins.

**Regime always shows SIDEWAYS**
Check that BTC OHLCV data is fetching correctly. Print `df.tail(5)` before `classify_regime()` to verify candles have real price data.

**Recovery Factor shows None with 10+ trades**
Check that `completed_trades.json` has `pnl_rs` field in each trade. The `close_trade()` function in `trade_logger.py` sets this — verify it was called correctly when trades closed.

**Monthly report not arriving**
Check that `scheduler.py` is running on the 1st of the month. If your laptop was off, the scheduled task will not fire. Run `python core/performance_review.py` manually to generate the report.
