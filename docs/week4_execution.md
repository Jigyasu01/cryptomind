# Week 4 — The Execution Engine

## What You Build This Week

Week 4 gives CryptoMind hands. You connect to Binance Testnet, build the OCO order execution engine, add circuit breakers for capital protection, and run a complete end-to-end test with paper money before any real capital is involved.

**This is the final coding week. After Week 4, the system is feature-complete.**

---

## New Files This Week

| File | Purpose |
|---|---|
| `core/testnet_client.py` | Binance Testnet connection (paper trading) |
| `core/executor.py` | Limit buy + OCO order placement |
| `core/order_manager.py` | Order status, cancel, partial fill handling |
| `core/circuit_breaker.py` | Auto-pause on loss thresholds |
| `core/health_check.py` | 7-point system verification |

---

## Day 22 — Fix Backtester + Wire main.py

### Backtester signal scoring

The original backtester required all 3 conditions simultaneously on the same candle — this rarely happens in real data. The fixed version uses scoring (2 of 3 conditions):

```python
score = 0
if row["rsi"] < 35:     score += 1   # Oversold
if row["macd"] > row["macd_s"]: score += 1   # Bullish momentum  
if row["close"] > row["ema50"]: score += 1   # Uptrend context
return score >= 2
```

### Trend filter (important)

A mandatory trend filter prevents entries during downtrends:

```python
if row["ema20"] < row["ema50"]:
    return False  # Don't enter longs in a downtrend
```

Run the backtester to confirm it now generates trades:

```bash
python core/backtester.py
```

---

## Day 23 — Binance Testnet Setup

### Register on Testnet

1. Go to [testnet.binance.vision](https://testnet.binance.vision)
2. Click "Log In with GitHub" — requires a free GitHub account
3. After login, click "Generate HMAC_SHA256 Key"
4. **Important:** Generate HMAC_SHA256 keys, not Ed25519
5. Copy both API Key and Secret Key immediately

### Add to .env

```
BINANCE_TESTNET_API_KEY=your_testnet_key_here
BINANCE_TESTNET_SECRET=your_testnet_secret_here
```

### Test the connection

```bash
python core/testnet_client.py
```

**Expected output:**
```
Testnet connection successful!
BTC: 1.0
ETH: 10.0
USDT: 10000.0
```

### Testnet notes

- Testnet accounts reset approximately once per month — balances restored to defaults
- API keys are preserved across resets
- These are not real assets — they cannot be withdrawn or transferred

---

## Day 24 — Order Execution Engine

### Order types used

| Order | Purpose |
|---|---|
| Limit BUY | Entry — only fills at your price or better |
| OCO (One Cancels the Other) | Stop-loss + take-profit simultaneously |

OCO is critical: when one fills, the other auto-cancels. This prevents both stop and target triggering on the same position.

### Test order execution on Testnet

```bash
python core/executor.py
```

**Expected output:**
```
Testing with BTC at 85234.5
Placing LIMIT BUY: 0.00008 BTC/USDT at 85234.5
Buy order ID: 123456789, Status: open
Buy order FILLED!
Placing OCO: Stop=82677.5, Target=90348.6
OCO placed successfully!
[TESTNET] Trade executed: BTC/USDT
```

Verify the orders appear in your [Testnet dashboard](https://testnet.binance.vision).

---

## Day 25 — Order Management

```bash
python core/order_manager.py
```

This checks all open trades against current Binance order status. If orders are no longer active (filled by SL or TP), it updates your trade log and sends a Telegram notification.

---

## Day 26 — Full End-to-End Test

Run all three components simultaneously:

```bash
# Terminal 1
python core/main.py

# Terminal 2  
python core/websocket_monitor.py

# Terminal 3
streamlit run core/dashboard.py
```

Approve a test signal from the dashboard and verify:

- Order appears on Testnet
- OCO placed after fill
- Trade logged in `logs/open_trades.json`
- Dashboard Tab 2 shows open trade with live P&L
- Telegram confirmation received

---

## Day 27 — Circuit Breaker

The circuit breaker auto-pauses trading when loss thresholds are hit.

| Trigger | Threshold | Default |
|---|---|---|
| Daily loss | % of capital in one day | 3% (configurable in .env) |
| Max drawdown | Total capital drop | 20% (configurable in .env) |
| Consecutive losses | Losing trades in a row | 3 (configurable in .env) |

```bash
python core/circuit_breaker.py
```

**Expected output:** `Circuit breaker status: ACTIVE`

To resume after a pause:

```bash
python core/circuit_breaker.py resume
```

---

## Day 28 — Health Check

Run all 7 verification checks:

```bash
python core/health_check.py
```

**All 7 must pass before Week 5:**

```
[PASS] Config keys
[PASS] Binance live connection
[PASS] Binance testnet connection
[PASS] Claude API
[PASS] ChromaDB knowledge base
[PASS] Log files
[PASS] Circuit breaker
=== All 7 checks passed. Ready for Week 5. ===
```

---

## Week 4 Complete Checklist

- [ ] Backtester generating trades (not zero)
- [ ] Testnet connected with paper USDT balance visible
- [ ] Limit buy order placed and filled on Testnet
- [ ] OCO order placed after fill
- [ ] Trade logged in open_trades.json
- [ ] Circuit breaker shows ACTIVE status
- [ ] All 7 health checks passing

---

## Common Errors

**`Invalid API-key` on Testnet**
Check `.env` has no spaces. Also confirm you generated HMAC_SHA256 keys (not Ed25519) at testnet.binance.vision.

**`404 Not Found` on Testnet**
The testnet_client.py uses `client.set_sandbox_mode(True)` — this routes to the correct Testnet URL automatically. If you see 404, check this is set.

**`Invalid quantity` when placing order**
Binance has minimum order sizes. Use at least the equivalent of $10 for test orders to safely clear the minimum.

**OCO fails after buy fills**
You now have an open position with no stop protection. Go to testnet.binance.vision immediately and manually place a stop-loss from the UI before investigating.

---

## Next: [Week 5 — Hardening and Go Live](week5_go_live.md)
