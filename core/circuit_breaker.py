# circuit_breaker.py -- CryptoMind Automated Risk Circuit Breaker
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Automatically halts trading when risk thresholds are breached.
# Thresholds are read from config (set in your .env file).
#
# CLI usage:
#   python core/circuit_breaker.py          -- show current status
#   python core/circuit_breaker.py resume   -- manually resume trading

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json
from datetime import datetime, date
from config import (
    TRADING_CAPITAL,
    CURRENCY_SYMBOL,
    DAILY_LOSS_LIMIT_PCT,
    MAX_DRAWDOWN_PCT,
    MAX_CONSECUTIVE_LOSSES,
)
from trade_logger import _load
from telegram_bot import send_message

PAUSE_FILE = "logs/circuit_breaker_paused.json"

# ── PAUSE / RESUME ───────────────────────────
def pause_system(reason):
    """
    Writes the pause file. While this file exists, the bot will not
    place new trades. Sends an emergency Telegram alert.
    """
    record = {
        "paused_at" : datetime.now().isoformat(),
        "reason"    : reason,
    }
    with open(PAUSE_FILE, "w") as f:
        json.dump(record, f, indent=2)
    print(f"[CIRCUIT BREAKER] PAUSED — {reason}")
    send_message(
        f"\U0001F6D1 <b>CryptoMind PAUSED — Circuit Breaker Triggered</b>\n\n"
        f"Reason: {reason}\n\n"
        f"No new trades will be placed until you manually resume.\n"
        f"To resume: <code>python core/circuit_breaker.py resume</code>"
    )

def resume_system():
    """
    Deletes the pause file and sends a Telegram confirmation.
    """
    if os.path.exists(PAUSE_FILE):
        os.remove(PAUSE_FILE)
        print("[CIRCUIT BREAKER] Resumed. Trading is now active.")
        send_message(
            "\U0001F7E2 <b>CryptoMind Resumed</b>\n\n"
            "Circuit breaker manually cleared. Trading is now active."
        )
    else:
        print("[CIRCUIT BREAKER] System was not paused.")

def is_paused():
    """Returns True if the circuit breaker pause file exists."""
    return os.path.exists(PAUSE_FILE)

# ── CHECK 1: DAILY LOSS ──────────────────────
def check_daily_loss():
    """
    Sums all losses closed today.
    Triggers pause if total daily loss exceeds DAILY_LOSS_LIMIT_PCT of capital.

    Returns (triggered: bool, message: str)
    """
    try:
        trades  = _load("completed")
    except Exception:
        return False, "No completed trades file."
    today       = date.today().isoformat()
    daily_loss  = sum(
        t.get("pnl_rs", 0)
        for t in trades
        if t.get("close_date", "")[:10] == today
        and t.get("pnl_rs", 0) < 0
    )
    limit       = TRADING_CAPITAL * DAILY_LOSS_LIMIT_PCT
    pct_lost    = abs(daily_loss) / TRADING_CAPITAL * 100 if TRADING_CAPITAL else 0
    msg = (f"Daily loss: {CURRENCY_SYMBOL}{abs(daily_loss):,.0f} "
           f"({pct_lost:.1f}%)  |  Limit: {DAILY_LOSS_LIMIT_PCT*100:.1f}%")
    if abs(daily_loss) >= limit:
        return True, f"Daily loss limit breached. {msg}"
    return False, msg

# ── CHECK 2: TOTAL DRAWDOWN ──────────────────
def check_drawdown():
    """
    Compares current total capital (start + all P&L) to starting capital.
    Triggers pause if drawdown exceeds MAX_DRAWDOWN_PCT.

    Returns (triggered: bool, message: str)
    """
    try:
        trades = _load("completed")
    except Exception:
        return False, "No completed trades file."
    total_pnl    = sum(t.get("pnl_rs", 0) for t in trades)
    current_cap  = TRADING_CAPITAL + total_pnl
    drawdown_pct = (TRADING_CAPITAL - current_cap) / TRADING_CAPITAL if TRADING_CAPITAL else 0
    drawdown_pct = max(0, drawdown_pct)  # Only count negative direction
    msg = (f"Capital: {CURRENCY_SYMBOL}{current_cap:,.0f}  |  "
           f"Drawdown: {drawdown_pct*100:.1f}%  |  "
           f"Limit: {MAX_DRAWDOWN_PCT*100:.1f}%")
    if drawdown_pct >= MAX_DRAWDOWN_PCT:
        return True, f"Max drawdown breached. {msg}"
    return False, msg

# ── CHECK 3: CONSECUTIVE LOSSES ──────────────
def check_consecutive_losses():
    """
    Inspects the last MAX_CONSECUTIVE_LOSSES completed trades.
    Triggers pause if all of them are losses.

    Returns (triggered: bool, message: str)
    """
    try:
        trades = _load("completed")
    except Exception:
        return False, "No completed trades file."
    if len(trades) < MAX_CONSECUTIVE_LOSSES:
        return False, (f"Not enough trades yet "
                       f"({len(trades)}/{MAX_CONSECUTIVE_LOSSES}).")
    recent  = trades[-MAX_CONSECUTIVE_LOSSES:]
    results = [t.get("result", "") for t in recent]
    all_losses = all(r == "LOSS" for r in results)
    msg = (f"Last {MAX_CONSECUTIVE_LOSSES} trades: "
           f"{', '.join(results)}  |  "
           f"Limit: {MAX_CONSECUTIVE_LOSSES} consecutive losses")
    if all_losses:
        return True, f"Consecutive loss limit reached. {msg}"
    return False, msg

# ── MASTER CHECK ─────────────────────────────
def check_circuit_breaker():
    """
    Runs all three checks. Pauses the system on the first breach found.
    Should be called before every trade attempt.

    Returns True if safe to trade, False if paused.
    """
    if is_paused():
        with open(PAUSE_FILE) as f:
            record = json.load(f)
        print(f"[CIRCUIT BREAKER] Already paused: {record['reason']}")
        return False
    checks = [
        ("Daily Loss",        check_daily_loss),
        ("Drawdown",          check_drawdown),
        ("Consecutive Losses",check_consecutive_losses),
    ]
    for name, fn in checks:
        triggered, msg = fn()
        if triggered:
            pause_system(msg)
            return False
        print(f"  [{name}] OK — {msg}")
    print("  Circuit breaker: all checks passed. Safe to trade.")
    return True

# ── CLI + TEST ───────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "resume":
        resume_system()
    else:
        print("=== CryptoMind Circuit Breaker Status ===\n")
        if is_paused():
            with open(PAUSE_FILE) as f:
                record = json.load(f)
            print(f"STATUS: PAUSED")
            print(f"  Reason:    {record['reason']}")
            print(f"  Paused at: {record['paused_at']}")
            print(f"\nTo resume: python core/circuit_breaker.py resume")
        else:
            print("STATUS: ACTIVE\n")
            check_circuit_breaker()
