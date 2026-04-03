# CryptoMind 🤖

> An open-source AI-powered crypto swing trading system that learns from your books, explains every decision in plain English, and only trades when you approve.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows)

---

## What Makes CryptoMind Different

Most crypto bots give you a signal and say "trust me." CryptoMind tells you *why*.

Every trade alert includes the AI's full reasoning, grounded in your own knowledge base — the trading books and articles you feed it. You read the reasoning, you approve or skip, and only then does the system execute. The AI watches markets 24/7. You make the final call.

This is not a get-rich-quick bot. It is a structured, transparent trading framework that helps you build discipline and understand markets while automating the parts that benefit most from automation.

---

## How It Works

```
Your ebooks + trading blogs → ChromaDB Knowledge Base
                                        ↓
Binance market data → Scanner (RSI, MACD, EMA, ATR, Fibonacci)
                                        ↓
                          AI Confidence Engine (Claude API)
                          Scores signal 0-100 + plain English reasoning
                                        ↓
                    Telegram Alert → YOU approve or skip
                                        ↓
                    Execution Engine → Limit Buy + OCO (Stop + Target)
                                        ↓
                    WebSocket Monitor + Circuit Breaker + Trade Logger
```

---

## Features

- **RAG-powered reasoning** — Claude API queries your personal knowledge base before every trade decision
- **5-factor confidence scoring** — Technical + Volatility + Knowledge + Market Regime + Fibonacci
- **Human-in-the-loop** — Every trade requires your explicit approval via Telegram or dashboard
- **OCO order execution** — Stop-loss and take-profit placed simultaneously on Binance
- **Circuit breakers** — Auto-pauses on 3% daily loss, 20% drawdown, or 3 consecutive losses
- **Market regime detection** — Identifies trending vs sideways markets, reduces false signals
- **Streamlit dashboard** — 5-tab local web interface with live P&L, trade journal, and tax log
- **Configurable currency and tax** — Works for any country, any currency
- **Full trade logging** — Every trade recorded for tax reporting

---

## Architecture

```
cryptomind/
├── config.py              # Reads all settings from .env
├── requirements.txt       # All dependencies
├── .env.example           # Configuration template
│
├── core/                  # All bot modules
│   ├── main.py            # Master control — runs the full pipeline
│   ├── scanner.py         # Market scanner — RSI, MACD, EMA, ATR, Volume
│   ├── confidence_engine.py  # 5-factor confidence scoring
│   ├── risk_engine.py     # ATR stop-loss + position sizing
│   ├── fibonacci_engine.py   # Fibonacci retracement levels
│   ├── regime_detector.py    # Market regime classification
│   ├── rag_pipeline.py    # RAG query — knowledge base + Claude
│   ├── knowledge_brain.py # ChromaDB vector database
│   ├── claude_client.py   # Claude API interface
│   ├── pdf_processor.py   # PDF ebook ingestion
│   ├── scraper.py         # Daily blog auto-scraper
│   ├── scheduler.py       # Automated task runner
│   ├── executor.py        # Binance order execution
│   ├── telegram_bot.py    # Telegram alerts and commands
│   ├── dashboard.py       # Streamlit dashboard
│   ├── trade_logger.py    # Trade journal and tax log
│   ├── websocket_monitor.py  # Real-time trade monitoring
│   ├── circuit_breaker.py    # Capital protection
│   ├── backtester.py      # Strategy backtesting
│   └── ...
│
├── knowledge/             # Add your PDF ebooks here
├── logs/                  # Trade logs (auto-created)
└── docs/                  # Build guides and documentation
```

---

## Prerequisites

- Windows 10 or 11
- Python 3.9 or higher
- A [Binance](https://www.binance.com) account with API keys
- An [Anthropic](https://console.anthropic.com) account with API key
- A Telegram account (for alerts)

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/Jigyasu01/cryptomind.git
cd cryptomind
```

### 2. Create a virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your settings

```bash
copy .env.example .env
```

Open `.env` and fill in your API keys and settings. See [Configuration](#configuration) below.

### 5. Verify your setup

```bash
python config.py
```

Should print: `All required keys loaded successfully.`

### 6. Add your first ebook

Drop any trading PDF into the `knowledge/` folder, then run:

```bash
python core/pdf_processor.py
```

### 7. Run the backtester

```bash
python core/backtester.py
```

This validates your strategy on historical data before any real money is involved.

### 8. Start the system

Open three terminals and run one command in each:

```bash
# Terminal 1 — Main scanner and alerts
python core/main.py

# Terminal 2 — Real-time trade monitor
python core/websocket_monitor.py

# Terminal 3 — Dashboard
streamlit run core/dashboard.py
```

Open your browser at `http://localhost:8501` to see the dashboard.

---

## Configuration

Copy `.env.example` to `.env` and fill in your values:

```env
# API Keys
BINANCE_API_KEY=your_key_here
BINANCE_SECRET_KEY=your_secret_here
CLAUDE_API_KEY=your_claude_key_here
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Trading
TRADING_CAPITAL=10000
CURRENCY_SYMBOL=$
CURRENCY_CODE=USD
CURRENCY_TO_USDT_RATE=1.0

# Tax (set to 0.0 if not applicable in your country)
PROFIT_TAX_RATE=0.20
TAX_CESS_RATE=0.0
TDS_RATE=0.0
GST_ON_FEES_RATE=0.0
```

See `.env.example` for the full list of options and country-specific tax examples.

---

## Cost Guide

CryptoMind's running cost is almost entirely the Claude API for trade analysis.

| Component | Estimated Cost | Notes |
|---|---|---|
| Claude API (Sonnet) | ~$4–8/month | ~15–25 trade analyses/month at ~$0.30–0.50 each |
| Binance trading fees | 0.1% per trade | Both buy and sell side |
| All other tools | Free | Python, ChromaDB, Streamlit, Telegram |
| **Total** | **~$5–10/month** | Almost entirely Claude API |

**Cost by usage level:**

| Usage | Signals/month | Estimated Claude cost |
|---|---|---|
| Light (selective) | 10–15 | ~$3–5/month |
| Normal | 15–25 | ~$5–8/month |
| Active | 25–40 | ~$8–15/month |

*Costs are approximate and depend on signal frequency and Claude API pricing at time of use.*

---

## Build Guide

CryptoMind was built over 6 weeks. Full step-by-step guides are in the `docs/` folder:

| Week | Focus | Guide |
|---|---|---|
| Week 1 | Foundation — Scanner + Telegram | [docs/week1_setup.md](docs/week1_setup.md) |
| Week 2 | Knowledge Brain — RAG + ChromaDB | [docs/week2_knowledge_brain.md](docs/week2_knowledge_brain.md) |
| Week 3 | Decision Engine — Confidence + Dashboard | [docs/week3_decision_engine.md](docs/week3_decision_engine.md) |
| Week 4 | Execution Engine — Testnet + OCO orders | [docs/week4_execution.md](docs/week4_execution.md) |
| Week 5 | Hardening — Security + Go Live | [docs/week5_go_live.md](docs/week5_go_live.md) |
| Week 6 | Optimisation — Fibonacci + Regime + Metrics | [docs/week6_optimisation.md](docs/week6_optimisation.md) |

---

## Important Notes on Backtesting

CryptoMind uses a long-only swing trading strategy. Backtest results vary significantly by market conditions:

- **Bull markets** — Strategy performs well (validated: ETH/USDT profit factor 1.64 over 12 months)
- **Bear markets** — Strategy reduces activity due to trend filter; this is correct behaviour
- **The regime detector** (Week 6) prevents live trading during sustained downtrends

Always run the backtester and review results before going live. See [docs/backtesting_guide.md](docs/backtesting_guide.md) for interpretation guidance.

---

## Security

- Never enable **withdrawal permissions** on your Binance API key — trading permissions only
- Your `.env` file is gitignored and should never be committed
- Run `python core/security_check.py` before going live to verify no keys are hardcoded
- Enable 2FA on your Binance account

---

## Disclaimer

**Trading cryptocurrencies involves substantial risk of loss.** See [DISCLAIMER.md](DISCLAIMER.md) for the full risk disclosure. This software is for educational purposes. Past backtest results do not guarantee future performance.

---

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Acknowledgements

Built with [Claude API](https://anthropic.com) · [ccxt](https://github.com/ccxt/ccxt) · [ChromaDB](https://www.trychroma.com) · [Streamlit](https://streamlit.io) · [python-binance](https://github.com/sammchardy/python-binance)
