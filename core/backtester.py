# backtester.py -- CryptoMind Strategy Backtesting Engine
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Tests your strategy against historical Binance data before risking real capital.
#
# Usage:
#   python core/backtester.py                        (runs default 3 coins)
#   python core/backtester.py BTC/USDT ETH/USDT      (run specific coins)
#
# What it does:
#   - Downloads up to 6 months of 4-hour candles from Binance
#   - Replays your RSI + MACD + EMA scoring logic against that data
#   - Reports win rate, profit factor, average R:R, and implied capital gain
#
# Signal scoring logic:
#   - Each condition (RSI, MACD, EMA) scores 0 or 1 point
#   - Entry triggered when score >= 2 (matches live confidence engine behaviour)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ccxt
import pandas as pd
import ta
from datetime import datetime, timedelta
from config import (
    BINANCE_API_KEY,
    BINANCE_SECRET_KEY,
    TRADING_CAPITAL,
    CURRENCY_SYMBOL,
    CURRENCY_CODE,
)
from fibonacci_engine import analyse_fibonacci

# -- EXCHANGE CONNECTION ------------------------------------------------

exchange = ccxt.binance({
    "apiKey": BINANCE_API_KEY,
    "secret": BINANCE_SECRET_KEY,
    "enableRateLimit": True,
    "options": {
        "recvWindow": 10000,
        "adjustForTimeDifference": True,
    }
})

# -- FETCH HISTORICAL DATA ---------------------------------------------

def fetch_history(symbol: str, months: int = 6) -> pd.DataFrame:
    """
    Downloads up to `months` months of 4-hour OHLCV candles from Binance.

    Args:
        symbol: Trading pair, e.g. "BTC/USDT"
        months: How many months of history to fetch (default 6)

    Returns:
        DataFrame with columns: open, high, low, close, volume
        Index: datetime (UTC)
    """
    print(f"Downloading {months} months of {symbol} history...")

    since = exchange.parse8601(
        (datetime.now() - timedelta(days=months * 30)).strftime("%Y-%m-%dT00:00:00Z")
    )

    all_candles = []
    while True:
        candles = exchange.fetch_ohlcv(symbol, "4h", since=since, limit=500)
        if not candles:
            break
        all_candles.extend(candles)
        since = candles[-1][0] + 1
        if len(candles) < 500:
            break

    df = pd.DataFrame(
        all_candles,
        columns=["ts", "open", "high", "low", "close", "volume"]
    )
    df["ts"] = pd.to_datetime(df["ts"], unit="ms")
    df.set_index("ts", inplace=True)
    df.drop_duplicates(inplace=True)

    print(f"Downloaded {len(df)} candles")
    return df

# -- ADD INDICATORS ----------------------------------------------------

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds RSI, MACD, EMA20, EMA50, and ATR to the DataFrame.
    Rows with NaN values (start of series) are dropped.
    """
    df["rsi"]    = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    macd         = ta.trend.MACD(df["close"])
    df["macd"]   = macd.macd()
    df["macd_s"] = macd.macd_signal()
    df["ema20"]  = ta.trend.EMAIndicator(df["close"], 20).ema_indicator()
    df["ema50"]  = ta.trend.EMAIndicator(df["close"], 50).ema_indicator()
    df["atr"]    = ta.volatility.AverageTrueRange(
        df["high"], df["low"], df["close"]
    ).average_true_range()
    df.dropna(inplace=True)
    return df

# -- SIGNAL DETECTION --------------------------------------------------

def is_entry_signal(row: pd.Series, df: pd.DataFrame = None, idx: int = None) -> bool:
    """
    Returns True when the row meets the entry criteria.

    Args:
        row: Current candle as a Series
        df:  Full DataFrame — when provided, Fibonacci proximity is checked
             as a bonus point (optional filter)
        idx: Row index within df — used to build the lookback window for Fibonacci
    """
    # Trend filter -- only look for longs in an uptrend
    if row["ema20"] < row["ema50"]:
        return False

    score = 0
    if row["rsi"] < 35:
        score += 1
    if row["macd"] > row["macd_s"]:
        score += 1
    if row["close"] > row["ema50"]:
        score += 1

    # Fibonacci proximity bonus (optional — adds 1 point if near a key level)
    if df is not None and idx is not None:
        try:
            # Use the last 50 candles relative to current position for swing points
            start   = max(0, idx - 49)
            df_slice = df.iloc[start : idx + 1]
            if len(df_slice) >= 30:
                fib = analyse_fibonacci(df_slice, float(row["close"]))
                if fib["active"]:
                    score += 1
        except Exception:
            pass

    return score >= 2

# -- RUN BACKTEST ------------------------------------------------------

def run_backtest(
    symbol: str,
    months: int = 6,
    rr_target: float = 2.0,
    atr_mult: float = 1.5,
) -> dict:
    """
    Runs a full backtest simulation for a given trading pair.

    Args:
        symbol:     Trading pair, e.g. "BTC/USDT"
        months:     Months of history to test against (default 6)
        rr_target:  Reward-to-risk ratio for take-profit (default 2.0)
        atr_mult:   ATR multiplier for stop-loss distance (default 1.5)

    Returns:
        dict with keys: total_trades, win_rate, avg_win, avg_loss,
                        profit_factor, avg_days, total_return_pct,
                        implied_gain
        Returns empty dict if no trades were generated.

    Tuning tips:
        - If zero trades: loosen RSI threshold in is_entry_signal (45 -> 50)
        - If profit factor < 1.3: increase rr_target from 2.0 to 2.5
        - If too many trades (>50): tighten RSI threshold (45 -> 40)
    """
    df = fetch_history(symbol, months)
    df = add_indicators(df)

    trades    = []
    in_trade  = False
    entry = stop = target = 0
    entry_date = None

    for i in range(len(df)):
        row = df.iloc[i]

        if not in_trade:
            if is_entry_signal(row, df, i):
                entry      = row["close"]
                stop       = entry - (row["atr"] * atr_mult)
                target     = entry + (entry - stop) * rr_target
                entry_date = df.index[i]
                in_trade   = True

        else:
            if row["high"] >= target:
                trades.append({
                    "result":  "WIN",
                    "pnl_pct": (target - entry) / entry * 100,
                    "days":    (df.index[i] - entry_date).days,
                })
                in_trade = False

            elif row["low"] <= stop:
                trades.append({
                    "result":  "LOSS",
                    "pnl_pct": (stop - entry) / entry * 100,
                    "days":    (df.index[i] - entry_date).days,
                })
                in_trade = False

    # -- Results -----------------------------------------------------------

    if not trades:
        print(f"\n[{symbol}] No trades generated.")
        print("  Try: loosen RSI threshold in is_entry_signal() from 45 to 50")
        print("  Or:  increase months parameter to test a longer period")
        return {}

    wins   = [t for t in trades if t["result"] == "WIN"]
    losses = [t for t in trades if t["result"] == "LOSS"]

    win_rate   = len(wins) / len(trades) * 100
    avg_win    = sum(t["pnl_pct"] for t in wins)   / len(wins)   if wins   else 0.0
    avg_loss   = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0.0
    pf         = abs(avg_win * len(wins) / (avg_loss * len(losses) + 1e-9))
    avg_days   = sum(t["days"] for t in trades) / len(trades)
    total_ret  = sum(t["pnl_pct"] for t in trades)
    implied    = TRADING_CAPITAL * total_ret / 100

    result = {
        "total_trades":      len(trades),
        "win_rate":          win_rate,
        "avg_win":           avg_win,
        "avg_loss":          avg_loss,
        "profit_factor":     pf,
        "avg_days":          avg_days,
        "total_return_pct":  total_ret,
        "implied_gain":      implied,
    }

    # -- Print summary -----------------------------------------------------

    print(f"\n=== BACKTEST RESULTS: {symbol} ({months} months) ===")
    print(f"Total Trades:   {len(trades)}")
    print(f"Win Rate:       {win_rate:.1f}%")
    print(f"Avg Win:        {avg_win:.2f}%")
    print(f"Avg Loss:       {avg_loss:.2f}%")
    print(f"Profit Factor:  {pf:.2f}  (target: above 1.3)")
    print(f"Avg Trade Days: {avg_days:.1f}")
    print(f"Total Return:   {total_ret:.2f}%")
    print(f"Implied Gain:   {CURRENCY_SYMBOL}{implied:,.0f} {CURRENCY_CODE}")

    if pf < 1.0:
        print("  [WARNING] Profit factor below 1.0 -- strategy losing money on this coin.")
        print("  Action: increase rr_target to 2.5 or review signal thresholds.")
    elif pf < 1.3:
        print("  [CAUTION] Profit factor below 1.3 -- marginal. Increase rr_target to 2.5.")
    else:
        print("  [PASS] Profit factor above 1.3 -- strategy viable on this coin.")

    return result

# -- ENTRY POINT -------------------------------------------------------

if __name__ == "__main__":
    coins = sys.argv[1:] if len(sys.argv) > 1 else ["BTC/USDT", "ETH/USDT", "SOL/USDT"]

    print(f"Running backtest on: {', '.join(coins)}")
    print("This fetches live data from Binance -- takes 2-5 minutes per coin.\n")
    print("NOTE: Results reflect current market conditions.")
    print("Long-only strategies underperform in bear markets by design.")
    print("The regime detector (Week 6) prevents live trading in downtrends.\n")

    results = {}
    for coin in coins:
        results[coin] = run_backtest(coin, months=6, rr_target=2.0, atr_mult=1.5)

    passed = [c for c, r in results.items() if r.get("profit_factor", 0) >= 1.3]
    failed = [c for c, r in results.items() if r and r.get("profit_factor", 0) < 1.3]
    empty  = [c for c, r in results.items() if not r]

    print(f"\n{'='*50}")
    print(f"SUMMARY: {len(passed)}/{len(coins)} coins passed (profit factor >= 1.3)")
    if passed: print(f"  Passed:        {', '.join(passed)}")
    if failed: print(f"  Below target:  {', '.join(failed)}")
    if empty:  print(f"  No trades:     {', '.join(empty)}")

    if len(passed) >= 2:
        print("\n[GO] Strategy viable. Proceed to execution engine.")
    else:
        print("\n[HOLD] Results reflect current market conditions.")
        print("       Run again during a trending market for better validation.")
        print("       See docs/backtesting_guide.md for interpretation help.")
