# risk_engine.py -- CryptoMind Risk and Position Manager
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import TRADING_CAPITAL

# ── ATR STOP-LOSS MULTIPLIERS ────────────────
# Lower confidence = wider stop (more conservative)
ATR_MULTIPLIERS = {
    "EXCEPTIONAL": 1.2,  # Tighter stop for high confidence
    "HIGH"       : 1.5,
    "MEDIUM"     : 1.8,
    "LOW"       : 2.2   # Wider stop for low confidence
}

# ── CALCULATE TRADE LEVELS ───────────────────
def calculate_trade_levels(entry_price, atr, confidence_label, rr_target=2.0):
    """
    Calculates stop-loss and take-profit using ATR.
    entry_price: price you plan to buy at
    atr: Average True Range value from scanner
    confidence_label: HIGH / MEDIUM / LOW from confidence engine
    rr_target: reward-to-risk ratio (default 2.0)
    """
    multiplier = ATR_MULTIPLIERS.get(confidence_label, 1.8)
    stop_distance = atr * multiplier
    stop_loss   = entry_price - stop_distance
    take_profit  = entry_price + (stop_distance * rr_target)
    risk_per_unit = entry_price - stop_loss
    return {
        "entry"       : round(entry_price, 4),
        "stop_loss"   : round(stop_loss, 4),
        "take_profit" : round(take_profit, 4),
        "risk_per_unit": round(risk_per_unit, 4),
        "rr_ratio"    : rr_target,
        "atr_mult"    : multiplier,
    }

# ── CALCULATE POSITION SIZE ──────────────────
def calculate_position_size(entry_price, stop_loss, confidence_pct):
    """
    How many units to buy based on capital and risk.
    confidence_pct: percentage of capital to deploy (from confidence engine)
    """
    capital_to_deploy = TRADING_CAPITAL * confidence_pct
    risk_per_unit = entry_price - stop_loss
    units = capital_to_deploy / entry_price
    total_risk = units * risk_per_unit
    return {
        "capital_deployed" : round(capital_to_deploy, 2),
        "units"           : round(units, 6),
        "max_loss"        : round(total_risk, 2),
    }

# ── TRAILING STOP TRACKER ────────────────────
def update_trailing_stop(entry, current_price, stop_loss, take_profit):
    """
    Moves stop-loss upward as price approaches target.
    Once 50% of the way to target, stop moves to breakeven.
    Once 75% of the way to target, stop moves to lock in 50% of gains.
    """
    total_move = take_profit - entry
    current_move = current_price - entry
    progress = current_move / total_move if total_move > 0 else 0
    new_stop = stop_loss
    action = "No change"
    if progress >= 0.75:
        new_stop = entry + (total_move * 0.5)  # Lock in 50% gain
        action = "TRAIL: Stop moved to lock in 50% profit"
    elif progress >= 0.5:
        new_stop = entry  # Move to breakeven
        action = "TRAIL: Stop moved to breakeven"
    return {
        "new_stop" : round(new_stop, 4),
        "action"   : action,
        "progress" : round(progress * 100, 1),
    }

# ── TEST ────────────────────────────────────
if __name__ == "__main__":
    levels = calculate_trade_levels(
        entry_price=10840, atr=420, confidence_label="HIGH"
    )
    print("Trade Levels:")
    print(f"  Entry:       {levels['entry']}")
    print(f"  Stop-Loss:   {levels['stop_loss']}")
    print(f"  Take-Profit: {levels['take_profit']}")
    print(f"  R:R Ratio:   {levels['rr_ratio']}")
    trail = update_trailing_stop(10840, 11520, 10210, 12100)
    print(f"Trailing Stop Update: {trail['action']} — Progress: {trail['progress']}%")
