# Backtesting Guide

## What Backtesting Tells You

Backtesting replays your strategy against historical price data as if it were running live. It answers the question: "If CryptoMind had been running for the last 6 months, how would it have performed?"

This is how you know whether your strategy is worth trading before risking real capital.

---

## Running the Backtester

```bash
# Default — tests BTC, ETH, SOL over 6 months
python core/backtester.py

# Custom coins
python core/backtester.py BTC/USDT ETH/USDT AVAX/USDT

# Longer period
python -c "from core.backtester import run_backtest; run_backtest('ETH/USDT', months=12)"
```

---

## Understanding the Results

| Metric | Target | What It Means |
|---|---|---|
| **Profit Factor** | Above 1.3 | Total wins ÷ total losses. Above 1.0 = profitable |
| **Win Rate** | Above 35% | % of trades that hit take-profit before stop-loss |
| **Avg Win** | Higher than Avg Loss | Reward-to-risk ratio |
| **Total Return** | Positive | Overall % gain or loss over the test period |
| **Avg Trade Days** | 2–8 days | Confirms swing trading behaviour |

### The key insight on win rate

At a 1:2 reward-to-risk ratio, you only need to win **34% of trades** to break even. At 40% win rate, you are profitable. The math is on your side if you respect stop-losses every single time.

---

## Interpreting Results by Market Condition

### Bull market (trending upward)

Expect: Higher win rates (40–55%), profit factor above 1.5, positive total return.

### Sideways market (ranging)

Expect: Moderate win rates (35–45%), profit factor around 1.0–1.3, mixed results. The regime detector reduces live signal frequency during sideways markets.

### Bear market (trending downward)

Expect: Lower win rates (25–35%), profit factor below 1.3, negative or marginal total return. **This is correct behaviour, not a broken strategy.** The trend filter (`EMA20 > EMA50`) blocks most entries during downtrends. The regime detector prevents live trading entirely during strong downtrends.

---

## The Trend Filter Explained

CryptoMind uses a mandatory trend filter before entering any trade:

```python
if row["ema20"] < row["ema50"]:
    return False  # Don't enter longs in a downtrend
```

This single filter prevents entering long positions when the market is in a downtrend. It significantly reduces false entries during bear markets and is standard practice for long-only swing trading strategies.

**Effect on backtests:** Fewer trades, higher win rate, better risk-adjusted returns. The filter works exactly as intended.

---

## What to Do if Results Are Poor

### Profit factor below 1.0 on all coins

1. Check the test period — are you testing during a sustained bear market?
2. Try a longer period: `run_backtest('BTC/USDT', months=12)` to include bull market data
3. Review signal thresholds in `core/backtester.py` — RSI threshold of 35 is conservative

### Zero trades generated

The trend filter is blocking all entries because the market is in a downtrend for the entire test period. This is correct. Try:

```python
run_backtest('BTC/USDT', months=12)  # Longer period, likely includes uptrend
```

### Too many trades (50+)

Lower the RSI threshold from 35 to 30 to only enter deeper oversold conditions.

---

## Out-of-Sample Testing

Before going live, test on coins you did not use during development:

```bash
# Original development coins
python core/backtester.py BTC/USDT ETH/USDT SOL/USDT

# Out-of-sample coins — should also show positive results
python core/backtester.py AVAX/USDT LINK/USDT BNB/USDT
```

If original coins pass but out-of-sample coins consistently fail, the strategy may be overfit to those specific coins. Widen the signal criteria and re-test.

**Target:** At least 4 of 6 total coins (including 2+ out-of-sample) showing positive total return.

---

## Important Limitations

Backtesting has inherent limitations that all traders should understand:

- **No slippage** — Real orders fill at slightly worse prices than the signal price
- **No fees** — Trading fees (typically 0.1%) reduce real returns
- **No market impact** — Large orders move the market slightly
- **Hindsight bias** — Indicators are computed on complete candles; live trading uses incomplete candles
- **Past ≠ future** — Market regimes change; a strategy that worked for 2 years may not work for the next 2

Treat backtest results as directional guidance, not guarantees. Always paper trade on Testnet before deploying real capital.

---

## Monthly Backtest Routine

Run the backtester monthly to verify the strategy remains valid as market conditions evolve:

```bash
python core/backtester.py BTC/USDT ETH/USDT SOL/USDT
```

If results deteriorate significantly from your baseline, review whether market conditions have changed and whether signal thresholds need adjustment.
