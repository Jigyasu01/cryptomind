# websocket_monitor.py -- CryptoMind Real-Time Trade Monitor
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import json
import websockets
import requests
from datetime import datetime
from trade_logger import _load, close_trade
from telegram_bot import send_message
from risk_engine import update_trailing_stop
from auto_recovery import reconnect_loop

# ── SEND EMERGENCY ALERT ─────────────────────
def send_breach_alert(trade, current_price, breach_type):
    icon = "U0001F534" if breach_type == "STOP" else "U0001F7E2"
    msg = (
        f"{icon} <b>{breach_type} HIT: {trade['symbol']}</b>\n\n"
        f"U0001F4B5 Entry:   {trade['entry']}\n"
        f"U0001F4CA Current: {current_price:.4f}\n"
        f"Stop or Target breach level info\n\n"
        "CryptoMind has closed this trade in the logs.\n"
        "Go to Binance to confirm the order executed."
    )
    send_message(msg)

# ── MONITOR ONE COIN ─────────────────────────
async def monitor_symbol(symbol, trade):
    """Opens WebSocket for one coin and watches stop/target"""
    ws_symbol = symbol.replace("/USDT", "usdt").lower()
    url = f"wss://stream.binance.com:9443/ws/{ws_symbol}@ticker"
    print(f"Monitoring {symbol} via WebSocket...")
    async with websockets.connect(url) as ws:
        async for msg in ws:
            data = json.loads(msg)
            current_price = float(data["c"])  # "c" = current price in Binance ticker
            stop   = trade["stop"]
            target = trade["target"]
            entry  = trade["entry"]
            # Check stop-loss breach
            if current_price <= stop:
                send_breach_alert(trade, current_price, "STOP")
                close_trade(symbol, current_price, "LOSS")
                return  # Stop monitoring this coin
            # Check take-profit breach
            if current_price >= target:
                send_breach_alert(trade, current_price, "TARGET")
                close_trade(symbol, current_price, "WIN")
                return
            # Check trailing stop update
            trail = update_trailing_stop(entry, current_price, stop, target)
            if trail["action"] != "No change":
                send_message(f"U0001F4CA Trailing Stop: {symbol}\n{trail['action']}\nNew stop: {trail['new_stop']}")
                trade["stop"] = trail["new_stop"]  # Update local trade dict

# ── RUN ALL MONITORS ─────────────────────────
async def run_all_monitors():
    """Starts WebSocket monitor for every open trade"""
    trades = _load("open")
    if not trades:
        print("No open trades to monitor.")
        return
    print(f"Starting real-time monitor for {len(trades)} open trades...")
    send_message(f"U0001F440 Real-time monitoring active for {len(trades)} trades.")
    tasks = [monitor_symbol(t["symbol"], t) for t in trades]
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    reconnect_loop(lambda: asyncio.run(run_all_monitors()), interval=5)
