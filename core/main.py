# main.py -- CryptoMind Master Control Loop
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import time
from datetime import datetime
from scanner import analyse_coin, COINS_TO_WATCH
from telegram_bot import send_message
from rag_pipeline import analyse_trade_setup
from regime_detector import get_market_regime
from fibonacci_engine import analyse_fibonacci

# ── SIGNAL DETECTION ────────────────────────
def check_signals(result):
    signals = []
    if result["rsi"] < 35:
        signals.append({"type":"RSI_OVERSOLD","msg":f"RSI = {result['rsi']} — oversold"})
    if result["macd_signal"] == "BULLISH" and result["rsi"] < 60:
        signals.append({"type":"MACD_BULLISH","msg":"MACD bullish momentum"})
    if result["trend"] == "UPTREND" and result["rsi"] < 65:
        signals.append({"type":"UPTREND","msg":"Confirmed uptrend"})
    return signals

# ── FORMAT ENRICHED ALERT ───────────────────
def format_enriched_alert(result, signals, ai_analysis):
    """Builds the full Telegram message with AI reasoning, regime, and Fibonacci data"""
    icon = "\U0001f7e2" if len(signals) >= 2 else "\U0001f7e1"

    # Fibonacci line — only shown when near a level
    fib_bonus   = result.get("fib_bonus", 0)
    fib_level   = result.get("fib_level")
    fib_line    = ""
    if fib_bonus and fib_level:
        fib_line = f"\U0001f4cf Fib:    near {fib_level:.3f} level  (+{fib_bonus} pts)\n"

    msg = (
        f"{icon} <b>SIGNAL: {result['symbol']}</b>\n\n"
        f"\U0001f4b0 Price:  {result['price']:.4f} USDT\n"
        f"\U0001f4ca RSI:    {result['rsi']} ({result['rsi_signal']})\n"
        f"\U0001f4c8 MACD:   {result['macd_signal']}\n"
        f"\U0001f4c9 Trend:  {result['trend']}\n"
        f"{fib_line}"
        f"\U0001f30d Regime: {result.get('regime', 'Unknown')}\n\n"
        "<b>Signals:</b>\n"
    )
    for s in signals:
        msg += f"• {s['msg']}\n"
    msg += (
        "\n\U0001f9e0 <b>AI Analysis (from your knowledge base):</b>\n"
        f"{ai_analysis}\n\n"
        "<i>Alert only — configure trade execution in your settings.</i>"
    )
    return msg

# ── MAIN SCAN FUNCTION ──────────────────────
def run_scan():
    timestamp = datetime.now().strftime("%H:%M")
    print(f"[{timestamp}] Scanning {len(COINS_TO_WATCH)} coins...")

    # Get market regime once per scan cycle (BTC is the market proxy)
    try:
        regime, regime_desc = get_market_regime()
        print(f"  Market regime: {regime}")
    except Exception:
        regime, regime_desc = "UNKNOWN", ""

    alerts_sent = 0
    for coin in COINS_TO_WATCH:
        result = analyse_coin(coin)
        if not result:
            continue

        # Attach regime and Fibonacci data to result for alert formatting
        result["regime"] = regime
        df = result.get("df")
        if df is not None:
            try:
                fib = analyse_fibonacci(df, result["price"])
                result["fib_bonus"] = fib["bonus"]
                result["fib_level"] = fib["level"]
            except Exception:
                result["fib_bonus"] = 0
                result["fib_level"] = None

        signals = check_signals(result)
        if signals:
            print(f"  Signal found for {coin} — getting AI analysis...")
            ai_analysis = analyse_trade_setup(
                coin, result["rsi"], result["macd_signal"], result["trend"]
            )
            msg = format_enriched_alert(result, signals, ai_analysis)
            send_message(msg)
            alerts_sent += 1
            time.sleep(3)  # Pause between alerts

    print(f"[{timestamp}] Done. {alerts_sent} AI-enriched alerts sent.")

if __name__ == "__main__":
    print("CryptoMind — AI-powered scanner starting...")
    try:
        regime, regime_desc = get_market_regime()
    except Exception:
        regime, regime_desc = "UNKNOWN", "Regime check failed"
    send_message(
        "\U0001f916 <b>CryptoMind active.</b>\n"
        "Alerts include AI reasoning, regime filter, and Fibonacci levels.\n\n"
        f"\U0001f30d <b>Current market regime:</b> {regime}\n"
        f"{regime_desc}"
    )
    while True:
        run_scan()
        time.sleep(14400)  # Every 4 hours
