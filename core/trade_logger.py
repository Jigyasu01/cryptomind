# trade_logger.py -- CryptoMind Trade Record Keeper
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import json
import os
from datetime import datetime

LOGS = {
    "open"      : "logs/open_trades.json",
    "completed" : "logs/completed_trades.json",
    "signals"   : "logs/pending_signals.json",
}

def _load(key):
    with open(LOGS[key]) as f: return json.load(f)

def _save(key, data):
    with open(LOGS[key],"w") as f: json.dump(data, f, indent=2, default=str)

def log_open_trade(symbol, entry, stop, target, capital, confidence, ai_reasoning):
    """Records a newly approved trade"""
    trades = _load("open")
    trades.append({
        "symbol"       : symbol,
        "entry"        : entry,
        "stop"         : stop,
        "target"       : target,
        "capital"      : capital,
        "confidence"   : confidence,
        "ai_reasoning" : ai_reasoning,
        "open_date"    : datetime.now().isoformat(),
        "status"       : "OPEN"
    })
    _save("open", trades)

def close_trade(symbol, exit_price, result):
    """Moves a trade from open to completed"""
    open_trades = _load("open")
    completed = _load("completed")
    trade = next((t for t in open_trades if t["symbol"]==symbol), None)
    if trade:
        trade["exit_price"]  = exit_price
        trade["result"     ]  = result
        trade["close_date"] = datetime.now().isoformat()
        pnl = (exit_price - trade["entry"]) / trade["entry"] * 100
        trade["pnl_pct"   ]  = round(pnl, 2)
        trade["pnl_rs"    ]  = round(pnl * trade["capital"] / 100, 2)
        completed.append(trade)
        open_trades = [t for t in open_trades if t["symbol"]!=symbol]
        _save("open", open_trades)
        _save("completed", completed)

def get_portfolio_stats():
    """Returns key performance metrics from completed trades"""
    trades = _load("completed")
    if not trades: return None
    wins = [t for t in trades if t.get("result")=="WIN"]
    total_pnl_rs = sum(t.get("pnl_rs", 0) for t in trades)
    return {
        "total_trades" : len(trades),
        "wins"         : len(wins),
        "win_rate"     : round(len(wins)/len(trades)*100, 1) if trades else 0,
        "total_pnl_rs" : round(total_pnl_rs, 2),
    }
