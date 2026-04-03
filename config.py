# config.py -- CryptoMind Configuration Reader
# Reads all settings from the .env file.
# Never store API keys or sensitive values directly in this file.
#
# Setup:
#   1. Copy .env.example to .env
#   2. Fill in your API keys and settings
#   3. Run: python config.py  -- to verify all required keys are loaded

import os
from dotenv import load_dotenv

# Load .env file into environment variables
load_dotenv()

# -- API KEYS ----------------------------------------------------------

BINANCE_API_KEY    = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET_KEY = os.getenv("BINANCE_SECRET_KEY")

# Testnet keys -- used in Week 4 for paper trading before going live
BINANCE_TESTNET_API_KEY = os.getenv("BINANCE_TESTNET_API_KEY")
BINANCE_TESTNET_SECRET  = os.getenv("BINANCE_TESTNET_SECRET")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID")

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")

# -- TRADING SETTINGS --------------------------------------------------

# Your starting capital in your local currency
TRADING_CAPITAL = float(os.getenv("TRADING_CAPITAL", "10000"))

# Maximum number of open trades allowed simultaneously
MAX_OPEN_TRADES = int(os.getenv("MAX_OPEN_TRADES", "2"))

# Minimum confidence score (0-100) required to generate a trade alert
CONFIDENCE_THRESHOLD = int(os.getenv("CONFIDENCE_THRESHOLD", "60"))

# Maximum % of capital deployed across all open trades at once
MAX_CAPITAL_DEPLOYED_PCT = float(os.getenv("MAX_CAPITAL_DEPLOYED_PCT", "0.30"))

# -- CURRENCY SETTINGS -------------------------------------------------
# Set these to match your local currency.
# The system uses USDT on Binance for trading -- these settings control
# how your capital and P&L are displayed and calculated.

# Symbol shown in all output (e.g. "$", "£", "€", "₹")
CURRENCY_SYMBOL = os.getenv("CURRENCY_SYMBOL", "$")

# 3-letter currency code (e.g. USD, GBP, EUR, INR)
CURRENCY_CODE = os.getenv("CURRENCY_CODE", "USD")

# Approximate conversion rate from your currency to 1 USDT.
# Used only for position size calculations and P&L display.
# Update this periodically to reflect current exchange rates.
# Examples: USD=1.0, GBP=0.79, EUR=0.92, INR=83.0
CURRENCY_TO_USDT_RATE = float(os.getenv("CURRENCY_TO_USDT_RATE", "1.0"))

# -- TAX SETTINGS ------------------------------------------------------
# Set these according to your country's crypto tax laws.
# All rates are decimals (e.g. 0.30 = 30%).
# Set any rate to 0.0 if it does not apply in your country.
#
# Examples by country:
#   India:  PROFIT_TAX_RATE=0.30, TAX_CESS_RATE=0.04, TDS_RATE=0.01, GST_ON_FEES_RATE=0.18
#   USA:    PROFIT_TAX_RATE=0.20 (long-term) or 0.37 (short-term), others=0.0
#   UK:     PROFIT_TAX_RATE=0.20, others=0.0
#   EU:     Varies by country -- check your local rules

# Flat tax rate on crypto profits
PROFIT_TAX_RATE = float(os.getenv("PROFIT_TAX_RATE", "0.20"))

# Surcharge on the tax amount (e.g. India's 4% education cess)
TAX_CESS_RATE = float(os.getenv("TAX_CESS_RATE", "0.0"))

# Tax deducted at source on each sale (e.g. India's 1% TDS)
TDS_RATE = float(os.getenv("TDS_RATE", "0.0"))

# GST or VAT on platform trading fees (e.g. India's 18% GST)
GST_ON_FEES_RATE = float(os.getenv("GST_ON_FEES_RATE", "0.0"))

# Effective total tax rate on profits (auto-calculated)
# e.g. India: 0.30 * (1 + 0.04) = 0.312
EFFECTIVE_TAX_RATE = PROFIT_TAX_RATE * (1 + TAX_CESS_RATE)

# -- RISK SETTINGS -----------------------------------------------------

# Circuit breaker thresholds
DAILY_LOSS_LIMIT_PCT    = float(os.getenv("DAILY_LOSS_LIMIT_PCT", "0.03"))   # 3%
MAX_DRAWDOWN_PCT        = float(os.getenv("MAX_DRAWDOWN_PCT", "0.20"))        # 20%
MAX_CONSECUTIVE_LOSSES  = int(os.getenv("MAX_CONSECUTIVE_LOSSES", "3"))

# -- REQUIRED KEYS CHECK -----------------------------------------------

REQUIRED_KEYS = {
    "BINANCE_API_KEY":    BINANCE_API_KEY,
    "BINANCE_SECRET_KEY": BINANCE_SECRET_KEY,
    "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
    "TELEGRAM_CHAT_ID":   TELEGRAM_CHAT_ID,
    "CLAUDE_API_KEY":     CLAUDE_API_KEY,
}

def verify_config() -> bool:
    """
    Checks all required API keys are present.
    Returns True if all keys loaded, False if any are missing.
    """
    missing = [k for k, v in REQUIRED_KEYS.items() if not v]
    if missing:
        print("ERROR: The following keys are missing from your .env file:")
        for key in missing:
            print(f"  - {key}")
        print("\nCopy .env.example to .env and fill in your keys.")
        return False
    print("All required keys loaded successfully.")
    print(f"Currency: {CURRENCY_SYMBOL} ({CURRENCY_CODE})")
    print(f"Capital:  {CURRENCY_SYMBOL}{TRADING_CAPITAL:,.0f}")
    print(f"Tax rate: {EFFECTIVE_TAX_RATE*100:.1f}% effective")
    return True

if __name__ == "__main__":
    verify_config()