# regime_detector.py -- CryptoMind Market Regime Detector
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Classifies the current market into one of 5 regimes using BTC as
# the market proxy. The regime gates all live trades: no longs in
# downtrends, no new positions in strong downtrends.
#
# Regimes: STRONG_UPTREND | WEAK_UPTREND | SIDEWAYS |
#           WEAK_DOWNTREND | STRONG_DOWNTREND

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ccxt
import pandas as pd
import ta
from config import BINANCE_API_KEY, BINANCE_SECRET_KEY

exchange = ccxt.binance({
    "apiKey" : BINANCE_API_KEY,
    "secret" : BINANCE_SECRET_KEY,
    "enableRateLimit": True,
})

# ── FETCH BTC DATA ───────────────────────────
def fetch_btc_data(limit=100):
    """
    Fetches the last `limit` 4H candles for BTC/USDT and adds indicators.

    Returns:
        DataFrame with columns: open, high, low, close, volume,
                                rsi, ema20, ema50, atr
    """
    candles = exchange.fetch_ohlcv("BTC/USDT", timeframe="4h", limit=limit)
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume"]
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")

    # Indicators
    df["rsi"]   = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    df["ema20"] = ta.trend.EMAIndicator(df["close"], window=20).ema_indicator()
    df["ema50"] = ta.trend.EMAIndicator(df["close"], window=50).ema_indicator()
    df["atr"]   = ta.volatility.AverageTrueRange(
        df["high"], df["low"], df["close"], window=14
    ).average_true_range()

    df.dropna(inplace=True)
    return df


# ── CLASSIFY REGIME ──────────────────────────
def classify_regime(df):
    """
    Analyses the latest candle's indicators and EMA slope to classify
    the current market regime.

    Classification logic:
        STRONG_UPTREND  — EMA20 > EMA50, positive EMA slope, RSI > 55
        WEAK_UPTREND    — EMA20 > EMA50, RSI 45-55 or slope flattening
        SIDEWAYS        — EMAs close together (< 1% gap), RSI 40-60
        WEAK_DOWNTREND  — EMA20 < EMA50, RSI 35-50
        STRONG_DOWNTREND— EMA20 < EMA50, negative slope, RSI < 40

    Returns:
        (regime_label, plain_english_description)
    """
    latest = df.iloc[-1]
    # Use 5 candles ago (20 hours) to measure EMA slope
    lookback_idx = max(0, len(df) - 6)
    prev    = df.iloc[lookback_idx]

    ema20  = latest["ema20"]
    ema50  = latest["ema50"]
    rsi    = latest["rsi"]
    price  = latest["close"]

    # EMA slope: % change in EMA20 over the lookback window
    ema20_slope = (ema20 - prev["ema20"]) / prev["ema20"]
    # EMA gap as % of EMA50
    ema_gap_pct = (ema20 - ema50) / ema50

    # ── Decision tree ──────────────────────────
    if ema20 > ema50 and ema20_slope > 0.002 and rsi > 55:
        return (
            "STRONG_UPTREND",
            "Market in strong uptrend. EMA20 rising above EMA50, RSI bullish. "
            "Favour long entries with full position sizing."
        )

    if ema20 > ema50 and rsi > 45:
        return (
            "WEAK_UPTREND",
            "Market in weak uptrend. Bullish structure intact but momentum is low. "
            "Be selective — only take high-confidence signals (score 75+)."
        )

    if abs(ema_gap_pct) < 0.01 and 40 <= rsi <= 60:
        return (
            "SIDEWAYS",
            "Market ranging sideways. No clear trend direction. "
            "Wait for a confirmed breakout above EMA50 before entering new longs."
        )

    if ema20 < ema50 and rsi >= 40:
        return (
            "WEAK_DOWNTREND",
            "Market in weak downtrend. Avoid new long entries. "
            "Hold existing positions with tighter stops, wait for trend change."
        )

    # Catch-all for strong downtrend
    return (
        "STRONG_DOWNTREND",
        "Market in strong downtrend. No new long trades. "
        "Capital preservation mode — stand aside until EMA20 reclaims EMA50."
    )


# ── MASTER FUNCTION ──────────────────────────
def get_market_regime():
    """
    Fetches live BTC data and returns the current market regime.

    Returns:
        (regime_label, description)
        e.g. ("STRONG_UPTREND", "Market in strong uptrend...")
    """
    df = fetch_btc_data()
    return classify_regime(df)


# ── TEST BLOCK ───────────────────────────────
if __name__ == "__main__":
    print("Market Regime Detector — live BTC/USDT analysis")
    print("-" * 55)

    df = fetch_btc_data()
    latest = df.iloc[-1]
    regime, description = classify_regime(df)

    prev = df.iloc[max(0, len(df) - 6)]
    slope = (latest["ema20"] - prev["ema20"]) / prev["ema20"] * 100

    print(f"  BTC Price : ${latest['close']:,.2f}")
    print(f"  EMA20     : ${latest['ema20']:,.2f}")
    print(f"  EMA50     : ${latest['ema50']:,.2f}")
    print(f"  RSI (14)  : {latest['rsi']:.1f}")
    print(f"  EMA slope : {slope:+.3f}%  (over last 5 candles)")
    print()
    print(f"  Regime    : {regime}")
    print(f"  Summary   : {description}")
