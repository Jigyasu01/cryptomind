# scanner.py -- CryptoMind Market Scanner and Indicator Engine
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ccxt
import time
import pandas as pd
import ta  # Technical analysis library
from datetime import datetime
from config import BINANCE_API_KEY, BINANCE_SECRET_KEY
from auto_recovery import with_retry

COINS_TO_WATCH = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT",
    "ADA/USDT", "AVAX/USDT", "DOT/USDT", "MATIC/USDT", "LINK/USDT",
    "UNI/USDT", "ATOM/USDT", "LTC/USDT", "NEAR/USDT", "INJ/USDT"
]

exchange = ccxt.binance({
    "apiKey": BINANCE_API_KEY,
    "secret": BINANCE_SECRET_KEY,
    "enableRateLimit": True
})

# ── FETCH CANDLES + COMPUTE INDICATORS ──────
@with_retry(max_attempts=5, base_delay=1)
def analyse_coin(symbol):
    """Fetches 200 candles and computes all indicators"""
    # Fetch 200 4-hour candles (each candle = 4 hours of price data)
    candles = exchange.fetch_ohlcv(symbol, timeframe="4h", limit=200)

    # Convert to a pandas DataFrame (like a spreadsheet)
    df = pd.DataFrame(candles, columns=["timestamp","open","high","low","close","volume"])

    # ── RSI CALCULATION ─────────────────
    # RSI uses the last 14 candles by default
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()

    # ── MACD CALCULATION ────────────────
    # MACD uses 12, 26, and 9 period settings (industry standard)
    macd_indicator = ta.trend.MACD(df["close"], window_fast=12, window_slow=26, window_sign=9)
    df["macd"]        = macd_indicator.macd()
    df["macd_signal"] = macd_indicator.macd_signal()
    df["macd_hist"  ] = macd_indicator.macd_diff()

    # ── EMA CALCULATION ─────────────────
    df["ema20"] = ta.trend.EMAIndicator(df["close"], window=20).ema_indicator()
    df["ema50"] = ta.trend.EMAIndicator(df["close"], window=50).ema_indicator()
    # ATR — measures average price movement per candle
    # Higher ATR = more volatile coin = wider stop-loss needed
    df["atr"] = ta.volatility.AverageTrueRange(
        df["high"], df["low"], df["close"], window=14
    ).average_true_range()

    # Get the LATEST values (last row of the dataframe)
    latest = df.iloc[-1]
    current_price = latest["close"]

    # ── DETERMINE SIGNALS ───────────────
    rsi_signal = "OVERSOLD" if latest["rsi"] < 35 else ("OVERBOUGHT" if latest["rsi"] > 70 else "NEUTRAL")
    macd_signal = "BULLISH" if latest["macd"] > latest["macd_signal"] else "BEARISH"
    trend = "UPTREND" if current_price > latest["ema20"] > latest["ema50"] else "DOWNTREND"

    return {
        "symbol"      : symbol,
        "price"       : current_price,
        "rsi"         : round(latest["rsi"], 1),
        "rsi_signal"  : rsi_signal,
        "macd_signal" : macd_signal,
        "trend"       : trend,
        "ema20"       : round(latest["ema20"], 4),
        "ema50"       : round(latest["ema50"], 4),
        "atr"         : round(latest["atr"], 4),
        "atr_pct"     : round((latest["atr"] / current_price) * 100, 2),
        "df"          : df,   # raw DataFrame — used by confidence_engine for Fibonacci
    }

# ── DISPLAY FUNCTION ────────────────────────
def display_analysis(results):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("\n" + "="*75)
    print(f"  CRYPTOMIND — {timestamp}")
    print("="*75)
    print(f"  {'COIN':<12}{'PRICE':>12}{'RSI':>8}{'RSI SIG':>10}{'MACD':>10}{'TREND':>10}")
    print("-"*75)
    for r in results:
        print(f"  {r['symbol']:<12}{r['price']:>12.4f}{r['rsi']:>8.1f}{r['rsi_signal']:>10}{r['macd_signal']:>10}{r['trend']:>10}")
    print("="*75)

# ── MAIN LOOP ───────────────────────────────
def run_scanner():
    print("CryptoMind Scanner with Indicators starting...")
    while True:
        results = []
        for coin in COINS_TO_WATCH:
            print(f"  Analysing {coin}...", end="",flush=True)
            result = analyse_coin(coin)
            if result:
                results.append(result)
                print("done")
        display_analysis(results)
        print("  Next scan in 4 hours. Press Ctrl+C to stop.")
        time.sleep(14400)  # 14400 seconds = 4 hours

if __name__ == "__main__":
    run_scanner()
