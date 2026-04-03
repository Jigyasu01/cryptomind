# testnet_client.py -- CryptoMind Binance Client Factory
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Provides two pre-configured ccxt clients:
#   get_testnet_client() -- Binance demo trading (demo-api.binance.com)
#   get_live_client()    -- Binance live trading (api.binance.com)
#
# Always develop and test with the testnet client first.

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ccxt
from config import (
    BINANCE_API_KEY,
    BINANCE_SECRET_KEY,
    BINANCE_TESTNET_API_KEY,
    BINANCE_TESTNET_SECRET,
)

# ── TESTNET CLIENT ───────────────────────────
def get_testnet_client():
    """
    Returns a ccxt Binance client pointed at testnet.binance.vision.
    Use this for all development and testing.
    """
    client = ccxt.binance({
        "apiKey"        : BINANCE_TESTNET_API_KEY,
        "secret"        : BINANCE_TESTNET_SECRET,
        "enableRateLimit": True,
        "options": {
            "defaultType"            : "spot",
            "fetchCurrencies"        : False,
            "fetchMargins"           : False,
            "fetchMarkets"           : ["spot"],
            "adjustForTimeDifference": True,
        },
    })
    # Use ccxt's built-in sandbox mode → routes to testnet.binance.vision
    client.set_sandbox_mode(True)
    return client

# ── LIVE CLIENT ──────────────────────────────
def get_live_client():
    """
    Returns a ccxt Binance client pointed at the live exchange.
    Only use this when fully tested and ready for real trading.
    """
    client = ccxt.binance({
        "apiKey"        : BINANCE_API_KEY,
        "secret"        : BINANCE_SECRET_KEY,
        "enableRateLimit": True,
        "options": {
            "adjustForTimeDifference": True,
            "defaultType"            : "spot",
        },
    })
    return client

# ── TEST ─────────────────────────────────────
if __name__ == "__main__":
    print("Connecting to Binance Testnet (testnet.binance.vision)...")
    try:
        client = get_testnet_client()
        balance = client.fetch_balance()
        usdt = balance["total"].get("USDT", 0)
        print(f"  Testnet connection: OK")
        print(f"  Testnet USDT balance: {usdt:.2f} USDT")
    except Exception as e:
        print(f"  Testnet connection FAILED: {e}")
