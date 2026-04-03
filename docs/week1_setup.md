# Week 1 — Foundation Setup

## What You Build This Week

By the end of Week 1 you have a working Python environment connected live to Binance, computing real technical indicators on real crypto prices, and sending automated market alerts to your phone via Telegram.

This is the foundation. Everything in Weeks 2–6 builds on top of what you set up here.

---

## Prerequisites

- Windows 10 or 11
- Python 3.9+ already installed (`python --version` to check)
- A Binance account with API keys (read-only is fine for Week 1)
- A Telegram account

---

## Day 1 — Environment Setup

### Create your project folder

```bash
mkdir cryptomind
cd cryptomind
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Verify everything installed

```bash
python -c "import ccxt, pandas, ta, requests, telegram, dotenv; print('All libraries ready')"
```

---

## Day 2 — API Keys

### Binance API keys

1. Log into Binance → Profile → API Management
2. Click Create API → name it `cryptomind`
3. Enable: Reading + Spot Trading
4. **Never enable Withdrawals on a trading bot key**
5. Copy both API Key and Secret Key

### Configure your .env file

```bash
copy .env.example .env
```

Open `.env` and fill in your Binance keys:

```
BINANCE_API_KEY=your_key_here
BINANCE_SECRET_KEY=your_secret_here
```

---

## Day 3 — Connect to Binance

Test your connection:

```bash
python -c "
import ccxt, os
from dotenv import load_dotenv
load_dotenv()
ex = ccxt.binance({'apiKey': os.getenv('BINANCE_API_KEY'), 'secret': os.getenv('BINANCE_SECRET_KEY')})
print('BTC price:', ex.fetch_ticker('BTC/USDT')['last'])
"
```

**Expected output:** `BTC price: 85234.5` (or current price)

---

## Day 4 — Technical Indicators

The scanner computes these indicators on 4-hour candles:

| Indicator | What It Measures |
|---|---|
| RSI (14) | Overbought / oversold momentum |
| MACD | Trend direction and momentum change |
| EMA 20, 50, 200 | Short, medium, long-term trend |
| ATR | Volatility — used for stop-loss sizing |
| Volume Ratio | Volume vs 20-candle average |

Run the scanner to verify indicators compute correctly:

```bash
python core/scanner.py
```

Cross-check RSI and MACD values against TradingView for 2-3 coins to confirm accuracy.

---

## Day 5 — Telegram Bot

### Create your bot

1. Open Telegram → search `@BotFather`
2. Send `/newbot`
3. Follow prompts → copy the token

### Get your Chat ID

1. Search `@userinfobot` on Telegram
2. Send any message → it replies with your Chat ID

### Add to .env

```
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### Test it

```bash
python core/telegram_bot.py
```

You should receive a test message on your phone within 5 seconds.

---

## Day 6 — First Market Alert

Run the full scanner with Telegram alerts:

```bash
python core/main.py
```

**Expected output:**
```
[21:34] Scanning 15 coins...
[21:38] Done. 2 alerts sent.
```

Check your Telegram — you should see formatted market alerts.

---

## Day 7 — Review and Cleanup

Run the health check to confirm Week 1 is complete:

```bash
python core/health_check.py
```

Checks 1 and 2 (Config keys, Binance connection) should pass. The others require Weeks 2–4 setup.

---

## Week 1 Complete Checklist

- [ ] Python environment and all libraries installed
- [ ] Binance API connected — live BTC price in terminal
- [ ] Technical indicators computing correctly
- [ ] Telegram bot sending messages to your phone
- [ ] Scanner generating alerts for coins meeting signal criteria

---

## Common Errors

**`python is not recognized`**
Use `python3` instead, or check your Python PATH setting.

**`ModuleNotFoundError`**
Run `pip install -r requirements.txt` again with your `.venv` activated.

**`Invalid API Key`**
Check `.env` has no spaces around the `=` sign. Format: `KEY=value` not `KEY = value`.

**Telegram bot not sending**
Confirm `TELEGRAM_CHAT_ID` is your personal chat ID, not a group ID. Start a conversation with your bot first by sending it any message.

---

## Next: [Week 2 — Knowledge Brain](week2_knowledge_brain.md)
