# Week 3 — The Decision Engine

## What You Build This Week

Week 3 is the most important week. You build the intelligence layer that turns raw market data into structured trade decisions. This includes a multi-factor confidence scoring engine, ATR-based risk calculation, a backtesting engine to validate the strategy, a Streamlit dashboard, and real-time WebSocket monitoring.

---

## System Flow After Week 3

```
Scanner output (RSI, MACD, EMA, ATR, Volume)
              ↓
   4-Factor Confidence Engine (0-100 score)
              ↓
        Score above 60?
       /              \
     YES               NO → Discarded silently
      ↓
  Risk Engine (ATR stop-loss + position size)
      ↓
  Telegram alert + Dashboard display
      ↓
  You approve or skip
```

---

## Day 15 — Security Upgrade + ATR

### Move to .env (if not done in Week 1)

All API keys must be in `.env`, never in Python files directly. Run:

```bash
python config.py
```

Should print: `All required keys loaded successfully.`

### ATR added to scanner

ATR (Average True Range) measures volatility. It's used to set stop-losses that adapt to each coin's actual price movement rather than fixed percentages.

---

## Day 16 — Confidence Scoring Engine

The confidence engine scores every signal on 4 factors:

| Factor | Max Points | What It Measures |
|---|---|---|
| Technical | 40 | RSI, MACD, EMA alignment |
| Volatility | 20 | ATR relative to price |
| Knowledge | 25 | RAG query match quality |
| Market | 15 | BTC dominance, Fear & Greed |
| **Total** | **100** | **Overall signal quality** |

Signals below 60 are discarded and never reach your Telegram.

```bash
python core/confidence_engine.py
```

---

## Day 17 — Backtesting Engine

**Always backtest before trading real money.**

The backtester downloads 6 months of historical data from Binance and replays your strategy against it.

```bash
python core/backtester.py
```

### Interpreting results

| Metric | Target | What It Means |
|---|---|---|
| Profit Factor | Above 1.3 | Total wins / total losses |
| Win Rate | Above 35% | % of trades that hit target |
| Avg Trade Days | 2–8 days | Confirms swing trading (not day trading) |

### Important note on bear markets

This is a long-only strategy. Backtest results will be lower during sustained downtrends — this is correct behaviour, not a bug. The regime detector (Week 6) prevents live trading during downtrends.

Run the backtest during a trending market period for the most meaningful results.

---

## Day 18 — ATR Stop-Loss Engine

ATR-based stop-losses adapt to each coin's volatility:

```
Stop Loss = Entry Price - (ATR × 1.5)
Take Profit = Entry Price + (ATR × 1.5 × 2.0)  ← 2:1 R:R
```

A volatile coin like SOL gets a wider stop than a less volatile coin. This prevents being stopped out by normal price noise.

```bash
python core/risk_engine.py
```

---

## Day 19 — Streamlit Dashboard (Part 1)

The dashboard is your daily command centre. It runs locally in your browser.

```bash
streamlit run core/dashboard.py
```

Open `http://localhost:8501` in your browser.

**Tab 1 — Live Opportunities:** All current trade signals with full AI reasoning, confidence scores, entry/stop/target levels, and Approve/Skip buttons.

**Tab 2 — Open Trades:** Active positions with live P&L, stop-loss proximity, and manual close option.

---

## Day 20 — Dashboard (Part 2)

**Tab 3 — Trade Journal:** Every historical trade with entry reasoning, outcome, and what the AI got right or wrong.

**Tab 4 — Portfolio:** Total capital, deployed amount, win rate, average R:R achieved, Recovery Factor, and Expectancy.

**Tab 5 — Tax Log:** Every transaction with timestamps, cost basis, and gain/loss calculation. Configurable for your country's tax rates via `.env`.

---

## Day 21 — WebSocket Real-Time Monitor

The WebSocket monitor watches all open trades every second rather than every 15 minutes. This means you get an emergency Telegram alert if a trade approaches its stop-loss level while you're away from your laptop.

```bash
python core/websocket_monitor.py
```

Leave this running alongside `main.py` during live trading.

---

## Week 3 Complete Checklist

- [ ] Confidence engine scoring signals 0–100
- [ ] Backtester generates trades with profit factor result
- [ ] Risk engine computing ATR stop-losses correctly
- [ ] Dashboard running at localhost:8501 with all 5 tabs
- [ ] WebSocket monitor running and watching open trades
- [ ] Trade logger writing to logs/ folder

---

## Common Errors

**`streamlit not found`**
Run `pip install streamlit plotly` then try again.

**Backtester produces zero trades**
The trend filter (`EMA20 > EMA50`) is blocking entries because the market is in a downtrend. This is correct. Try a longer lookback period: `run_backtest('BTC/USDT', months=12)`.

**Confidence score always 0**
Check that `volume_ratio` is being computed in `scanner.py`. It was added in Week 4 Day 22 — if you're following the build order, add it now.

**Dashboard shows no data**
Make sure `main.py` has run at least once to generate `logs/pending_signals.json`.

---

## Next: [Week 4 — Execution Engine](week4_execution.md)
