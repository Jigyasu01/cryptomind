# fibonacci_engine.py -- CryptoMind Fibonacci Retracement Engine
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Fibonacci retracement levels identify price zones where reversals often occur.
# When a coin's current price sits near a key Fibonacci level, it adds confidence
# to an entry signal. Classic levels: 0.236, 0.382, 0.500, 0.618, 0.786.

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ccxt
import pandas as pd
import ta
from config import BINANCE_API_KEY, BINANCE_SECRET_KEY

# ── FIBONACCI SETTINGS ───────────────────────
# Keys: Fibonacci ratio. Values: bonus points awarded when price is near that level.
# 0.618 (Golden Ratio) is the highest-conviction level — most reversals happen here.
FIB_LEVELS = {
    0.236: 3,
    0.382: 8,
    0.500: 10,
    0.618: 15,
    0.786: 5,
}

# Price must be within 1.5% of a Fibonacci level to earn bonus points
PROXIMITY_THRESHOLD = 0.015

# ── FIND SWING POINTS ────────────────────────
def find_swing_points(df, lookback=30):
    """
    Finds the significant swing high and swing low from the last `lookback` candles.

    Args:
        df:       OHLCV DataFrame (must have 'high' and 'low' columns)
        lookback: Number of recent candles to scan (default 30 = ~5 days on 4H)

    Returns:
        (swing_high, swing_low) — float prices
    """
    subset = df.tail(lookback)
    swing_high = float(subset["high"].max())
    swing_low  = float(subset["low"].min())
    return swing_high, swing_low


# ── COMPUTE FIBONACCI LEVELS ─────────────────
def compute_fib_levels(swing_high, swing_low):
    """
    Computes the price at each Fibonacci retracement ratio.
    Retracement runs from swing_high down to swing_low.

    Formula: level_price = swing_high - (range * ratio)

    Returns:
        dict mapping ratio → price (e.g. {0.618: 42150.5, ...})
    """
    price_range = swing_high - swing_low
    return {
        ratio: round(swing_high - price_range * ratio, 6)
        for ratio in FIB_LEVELS
    }


# ── CHECK FIBONACCI PROXIMITY ─────────────────
def check_fib_proximity(current_price, fib_levels):
    """
    Finds the nearest Fibonacci level to current_price and returns bonus points.

    Args:
        current_price: float — live price of the coin
        fib_levels:    dict — output of compute_fib_levels()

    Returns:
        (nearest_ratio, distance_pct, bonus_points)
        distance_pct: how far away as % of current price
        bonus_points: 0 if outside PROXIMITY_THRESHOLD, else FIB_LEVELS[ratio]
    """
    nearest_ratio = None
    min_distance  = float("inf")

    for ratio, level_price in fib_levels.items():
        distance = abs(current_price - level_price) / current_price
        if distance < min_distance:
            min_distance  = distance
            nearest_ratio = ratio

    bonus_points = FIB_LEVELS[nearest_ratio] if min_distance <= PROXIMITY_THRESHOLD else 0
    return nearest_ratio, round(min_distance * 100, 3), bonus_points


# ── MASTER ANALYSE FUNCTION ──────────────────
def analyse_fibonacci(df, current_price, lookback=30):
    """
    Full Fibonacci analysis in one call.

    Args:
        df:            OHLCV DataFrame from scanner or backtester
        current_price: current close price of the coin
        lookback:      swing-point window in candles (default 30)

    Returns:
        dict with keys:
            bonus       — bonus points earned (0 if not near a level)
            level       — nearest Fibonacci ratio (e.g. 0.618)
            distance    — distance to nearest level as %
            swing_high  — detected swing high price
            swing_low   — detected swing low price
            fib_levels  — all computed level prices
            active      — True if within PROXIMITY_THRESHOLD
    """
    swing_high, swing_low = find_swing_points(df, lookback)
    fib_levels            = compute_fib_levels(swing_high, swing_low)
    nearest_ratio, distance_pct, bonus = check_fib_proximity(current_price, fib_levels)

    return {
        "bonus"      : bonus,
        "level"      : nearest_ratio,
        "distance"   : distance_pct,
        "swing_high" : swing_high,
        "swing_low"  : swing_low,
        "fib_levels" : fib_levels,
        "active"     : bonus > 0,
    }


# ── TEST BLOCK ───────────────────────────────
if __name__ == "__main__":
    print("Fibonacci Engine — live test on BTC/USDT (4H, last 60 candles)")
    print("-" * 60)

    exchange = ccxt.binance({
        "apiKey" : BINANCE_API_KEY,
        "secret" : BINANCE_SECRET_KEY,
        "enableRateLimit": True,
    })

    candles = exchange.fetch_ohlcv("BTC/USDT", timeframe="4h", limit=60)
    df = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])

    current_price = float(df.iloc[-1]["close"])
    result        = analyse_fibonacci(df, current_price)

    print(f"  Current BTC price : ${current_price:,.2f}")
    print(f"  Swing high        : ${result['swing_high']:,.2f}")
    print(f"  Swing low         : ${result['swing_low']:,.2f}")
    print()
    print("  Fibonacci levels:")
    for ratio, price in sorted(result["fib_levels"].items()):
        marker = " <-- nearest" if ratio == result["level"] else ""
        print(f"    {ratio:.3f}  →  ${price:,.2f}{marker}")
    print()
    print(f"  Nearest level  : {result['level']:.3f}")
    print(f"  Distance       : {result['distance']:.2f}%  (threshold: {PROXIMITY_THRESHOLD*100:.1f}%)")
    print(f"  Bonus points   : {result['bonus']}")
    print(f"  Active signal  : {result['active']}")
