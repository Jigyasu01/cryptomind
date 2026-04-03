# Week 5 — Hardening and Go Live

## What This Week Is

The coding phase is complete after Week 4. Week 5 is about proving the system works reliably before real money is involved. You run extended Testnet paper trading, add production-grade error handling, conduct a security audit, and on Day 34 you switch to live trading for the first time.

**Do not skip this week. It is the difference between a controlled launch and a costly mistake.**

---

## Prerequisites

All 7 health checks must pass before starting Week 5:

```bash
python core/health_check.py
```

Do not proceed until you see: `All 7 checks passed.`

---

## Day 29 — 48-Hour Testnet Paper Trading

Run the full system on Testnet for 48 hours before touching real money. This catches problems that never appear in short tests.

### Start all components

```bash
# Terminal 1
python core/main.py

# Terminal 2
python core/websocket_monitor.py

# Terminal 3
python core/scheduler.py
```

**Keep your laptop on and plugged in for 48 hours.**

Windows settings: Power → Screen and Sleep → "When plugged in, put my PC to sleep after" → Never.

### What to observe

Record these in a notes file during the 48-hour run:

- How many signals were generated?
- What coins triggered the most signals?
- Average confidence score of signals?
- Did any Testnet trades execute correctly?
- Any unexpected errors in any terminal?

You will compare these observations against live trading behaviour on Day 35.

---

## Day 30 — Auto-Recovery

Production systems need automatic recovery from API failures. The `auto_recovery.py` module provides exponential backoff retry logic.

### How it works

```
Attempt 1 fails → wait 1s → retry
Attempt 2 fails → wait 2s → retry
Attempt 3 fails → wait 4s → retry
Attempt 4 fails → wait 8s → retry
Attempt 5 fails → send Telegram alert → raise error
```

This handles temporary Binance API outages, rate limits, and brief internet drops without manual intervention.

### Verify it's applied

The `@with_retry` decorator is already applied to `analyse_coin` in `scanner.py` and `reconnect_loop` is applied to `websocket_monitor.py`. Run both to confirm they start without errors:

```bash
python core/scanner.py
python core/websocket_monitor.py
```

---

## Day 31 — Final Backtest Validation

Run the backtester on both your original 3 coins and 3 new ones you haven't tested:

```bash
python core/backtester.py BTC/USDT ETH/USDT SOL/USDT AVAX/USDT LINK/USDT BNB/USDT
```

**Target:** At least 4 of 6 coins show positive total return.

If fewer than 4 pass, review the signal thresholds before going live. The regime detector will handle bear market conditions automatically, but the base strategy should show positive results over a 12-month period.

---

## Day 32 — Security Audit

Run the security check:

```bash
python core/security_check.py
```

All checks must pass.

### Manual security checklist

**Binance API permissions — verify in Binance API Management:**

| Permission | Should Be |
|---|---|
| Enable Reading | ON |
| Enable Spot Trading | ON |
| Enable Withdrawals | **OFF — CRITICAL** |
| Enable Futures | OFF |

**A leaked API key with Withdrawals enabled can empty your account instantly. A leaked key with only Reading + Trading cannot steal funds.**

### Rotate your API keys before going live

1. Binance → API Management → Create new key named `cryptomind_live`
2. Set permissions (no withdrawals)
3. Update `.env` with new keys
4. Delete the old key
5. Run `python core/health_check.py` to confirm still working

### Verify 2FA

Confirm Google Authenticator is active on your Binance account. Save your backup codes somewhere safe offline.

---

## Day 33 — Capital Allocation

Configure your position sizes in `.env`:

```
TRADING_CAPITAL=10000        # Your starting capital
MAX_OPEN_TRADES=2            # Maximum simultaneous positions
MAX_CAPITAL_DEPLOYED_PCT=0.30  # Max 30% deployed at once
```

**Default position sizing by confidence:**

| Confidence | Capital Per Trade |
|---|---|
| 90–100 (Exceptional) | 15% of capital |
| 75–89 (High) | 12% of capital |
| 60–74 (Medium) | 6% of capital |
| Below 60 | Discarded |

With `MAX_CAPITAL_DEPLOYED_PCT=0.30`, at least 70% of your capital stays available as a buffer at all times.

### Tax configuration

Set your country's tax rates in `.env`. Examples:

```
# India
PROFIT_TAX_RATE=0.30
TAX_CESS_RATE=0.04
TDS_RATE=0.01
GST_ON_FEES_RATE=0.18

# USA (short-term)
PROFIT_TAX_RATE=0.37
TAX_CESS_RATE=0.0
TDS_RATE=0.0
GST_ON_FEES_RATE=0.0

# UK
PROFIT_TAX_RATE=0.20
TAX_CESS_RATE=0.0
TDS_RATE=0.0
GST_ON_FEES_RATE=0.0
```

---

## Day 34 — Go Live

### Pre-launch checklist

Do not skip any item:

- [ ] All 7 health checks passing
- [ ] 48-hour Testnet run completed without crashes
- [ ] Security audit passed — Withdrawals permission OFF
- [ ] API keys rotated
- [ ] 2FA confirmed active
- [ ] Capital allocation configured in .env
- [ ] Funds available in Binance Spot wallet

### Switch to live

Only one change needed in your code. In `executor.py`, the `execute_trade` function defaults to `use_testnet=True`. For your first live trade, call it explicitly with:

```python
execute_trade(signal, use_testnet=False)
```

### First live trade protocol

1. Start all 3 terminals (main.py, websocket_monitor.py, scheduler.py)
2. Wait for a real signal
3. Read the full Telegram alert carefully
4. **For your first trade only — reduce capital to the minimum ($10 equivalent)**
5. Approve from dashboard
6. Verify order appears on live Binance under Open Orders
7. Confirm OCO placed after fill
8. Observe for 30 minutes — does it behave like Testnet?
9. If yes — scale up to normal capital on next trade

---

## Day 35 — First Live Week Review

Compare your Day 29 Testnet observations against live behaviour:

| Question | Expected |
|---|---|
| Signal frequency similar to Testnet? | Within 20% |
| Confidence scores in same range? | Yes |
| Fill prices close to signal entry? | Within 0.5% |
| OCO orders placed after every fill? | Yes — critical |
| Circuit breaker remained ACTIVE? | Yes |

If OCO ever fails to place after a fill — stop trading immediately and investigate `executor.py` before placing another trade.

---

## Week 5 Complete Checklist

- [ ] 48-hour Testnet run completed without crashes
- [ ] Auto-recovery decorator applied to scanner and WebSocket
- [ ] Final backtest validated on 6 coins
- [ ] Security audit passed — all checks green
- [ ] Withdrawals permission confirmed OFF on Binance
- [ ] API keys rotated
- [ ] Capital allocation configured
- [ ] First live trade placed and executing correctly

---

## Common Issues After Going Live

**Fills are far from signal price**
Normal slippage is 0.1–0.5%. If consistently higher, reduce position size to reduce market impact.

**Fewer signals than Testnet**
The regime detector may be blocking signals due to current market conditions. Check `python core/regime_detector.py` to see current market regime.

**Circuit breaker triggers on day 1**
Your loss thresholds may be too tight. Review `DAILY_LOSS_LIMIT_PCT` in `.env` — 3% is the default. Do not force-resume without understanding why it triggered.

---

## Next: [Week 6 — Optimisation](week6_optimisation.md)
