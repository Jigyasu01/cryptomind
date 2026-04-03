# performance_review.py -- CryptoMind Monthly Performance Review
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Provides advanced performance metrics and generates the monthly
# report sent to Telegram and saved to logs/.
#
# Key metrics:
#   Recovery Factor — net profit / max drawdown (target: > 2.0)
#   Expectancy      — average profit per trade (target: > 0)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from collections import Counter
from trade_logger import _load
from knowledge_brain import get_stats
from config import CURRENCY_SYMBOL, TRADING_CAPITAL
from telegram_bot import send_message

LOGS_DIR = "logs"


# ── RECOVERY FACTOR ──────────────────────────
def get_recovery_factor():
    """
    Recovery Factor = Net Profit / Maximum Drawdown.
    Requires 5+ completed trades for a meaningful result.

    Target: > 2.0  (elite systems score 3.0+)

    Returns:
        (value, label_string)
        value is None if insufficient data.
    """
    trades = _load("completed")
    if len(trades) < 5:
        return None, f"Insufficient data ({len(trades)}/5 trades needed)"

    # Build cumulative equity curve in currency units
    equity = 0.0
    equity_curve = [0.0]
    for t in trades:
        equity += t.get("pnl_rs", 0)
        equity_curve.append(equity)

    # Max drawdown: largest peak-to-trough decline
    peak   = equity_curve[0]
    max_dd = 0.0
    for val in equity_curve:
        if val > peak:
            peak = val
        dd = peak - val
        if dd > max_dd:
            max_dd = dd

    net_profit = equity_curve[-1]

    if max_dd == 0:
        return None, "No drawdown recorded yet — trade more before scoring"

    rf = net_profit / max_dd
    return round(rf, 2), f"{rf:.2f}  (target: > 2.0)"


# ── EXPECTANCY ───────────────────────────────
def get_expectancy():
    """
    Expectancy = (Win Rate × Avg Win) − (Loss Rate × Avg Loss)
    Tells you the expected profit per trade in currency units.

    Target: positive expectancy at all times.

    Returns:
        (value, label_string)
        value is None if no trades.
    """
    trades = _load("completed")
    if not trades:
        return None, "No completed trades"

    wins   = [t for t in trades if t.get("result") == "WIN"]
    losses = [t for t in trades if t.get("result") == "LOSS"]

    win_rate  = len(wins)   / len(trades)
    loss_rate = len(losses) / len(trades)
    avg_win   = (sum(t.get("pnl_rs", 0) for t in wins)
                 / len(wins)) if wins else 0.0
    avg_loss  = (abs(sum(t.get("pnl_rs", 0) for t in losses))
                 / len(losses)) if losses else 0.0

    exp = (win_rate * avg_win) - (loss_rate * avg_loss)
    return (
        round(exp, 2),
        f"{CURRENCY_SYMBOL}{exp:+.2f} per trade  "
        f"({'positive' if exp > 0 else 'NEGATIVE — review strategy'})"
    )


# ── RECOMMENDATIONS ───────────────────────────
def get_next_month_recommendations(stats, rf_value, exp_value):
    """
    Generates plain English recommendations for next month based on
    the monthly performance metrics.

    Args:
        stats:     dict from get_portfolio_stats() or monthly breakdown
        rf_value:  float or None — recovery factor
        exp_value: float or None — expectancy per trade

    Returns:
        list of recommendation strings
    """
    recs = []

    win_rate = stats.get("win_rate", 0) if stats else 0
    total    = stats.get("total_trades", 0) if stats else 0

    # Win rate guidance
    if total == 0:
        recs.append("No trades this month — ensure scanner and alerts are running.")
    elif win_rate >= 60:
        recs.append("Win rate strong (\u2265 60%). Maintain current entry criteria.")
    elif win_rate >= 45:
        recs.append(
            "Win rate acceptable (45-60%). Review any LOSS trades for pattern — "
            "consider raising confidence threshold to 75+."
        )
    else:
        recs.append(
            "Win rate below 45%. Pause live trading and audit entry signals. "
            "Raise confidence threshold to 80 and tighten RSI entry to < 32."
        )

    # Recovery factor guidance
    if rf_value is None:
        recs.append("Need 5+ completed trades to compute recovery factor.")
    elif rf_value >= 2.0:
        recs.append(
            f"Recovery factor {rf_value:.2f} is excellent. "
            "Consider incrementally expanding watchlist by 2-3 coins."
        )
    elif rf_value >= 1.0:
        recs.append(
            f"Recovery factor {rf_value:.2f} is acceptable but below target of 2.0. "
            "Do not increase position sizes until RF improves."
        )
    else:
        recs.append(
            f"Recovery factor {rf_value:.2f} is below 1.0 — strategy losing more than it earns. "
            "Reduce position sizes to 50% and review stop-loss distances."
        )

    # Expectancy guidance
    if exp_value is None:
        recs.append("No expectancy data — complete more trades.")
    elif exp_value > 0:
        recs.append(
            f"Positive expectancy ({CURRENCY_SYMBOL}{exp_value:+.2f}/trade) — "
            "system is mathematically profitable. Continue current approach."
        )
    else:
        recs.append(
            f"Negative expectancy ({CURRENCY_SYMBOL}{exp_value:+.2f}/trade). "
            "Increase R:R target to 2.5 and only take trades with score \u2265 75."
        )

    return recs


# ── GENERATE MONTHLY REPORT ──────────────────
def generate_monthly_report():
    """
    Builds the full monthly performance report:
    - Filters this month's trades
    - Computes win rate, P&L, recovery factor, expectancy
    - Identifies top performing coins
    - Generates recommendations
    - Sends to Telegram and saves to logs/

    Safe to call with zero trades — sends a brief status report.
    """
    now         = datetime.now()
    month_label = now.strftime("%B %Y")
    all_trades  = _load("completed")

    # Filter to current month
    monthly = [
        t for t in all_trades
        if t.get("close_date", "")[:7] == now.strftime("%Y-%m")
    ]

    # ── Monthly stats ──────────────────────────
    wins   = [t for t in monthly if t.get("result") == "WIN"]
    losses = [t for t in monthly if t.get("result") == "LOSS"]
    pnl    = sum(t.get("pnl_rs", 0) for t in monthly)
    win_rt = round(len(wins) / len(monthly) * 100, 1) if monthly else 0

    monthly_stats = {
        "total_trades": len(monthly),
        "win_rate"    : win_rt,
        "total_pnl_rs": round(pnl, 2),
    }

    # ── Advanced metrics ──────────────────────
    rf_value, rf_label   = get_recovery_factor()
    exp_value, exp_label = get_expectancy()

    # ── Top coins ────────────────────────────
    coin_pnl = {}
    for t in monthly:
        sym = t.get("symbol", "?")
        coin_pnl[sym] = coin_pnl.get(sym, 0) + t.get("pnl_rs", 0)
    top_coins = sorted(coin_pnl.items(), key=lambda x: x[1], reverse=True)[:3]

    # ── Recommendations ───────────────────────
    recs = get_next_month_recommendations(monthly_stats, rf_value, exp_value)
    kb   = get_stats()

    # ── Build report text ─────────────────────
    lines = [
        f"=== CryptoMind Monthly Report: {month_label} ===",
        "",
        f"Trades this month : {len(monthly)}",
        f"Win rate          : {win_rt}%",
        f"Monthly P&L       : {CURRENCY_SYMBOL}{pnl:+,.2f}",
        "",
        f"Recovery Factor   : {rf_label}",
        f"Expectancy        : {exp_label}",
        "",
        "Top coins this month:",
    ]
    if top_coins:
        for sym, sym_pnl in top_coins:
            lines.append(f"  {sym:<12} {CURRENCY_SYMBOL}{sym_pnl:+,.2f}")
    else:
        lines.append("  No trades this month")
    lines += [
        "",
        f"Knowledge base    : {kb}",
        "",
        "Recommendations for next month:",
    ]
    for i, rec in enumerate(recs, 1):
        lines.append(f"  {i}. {rec}")
    lines.append("")
    lines.append(f"Generated: {now:%d %b %Y %H:%M}")

    report_text = "\n".join(lines)

    # ── Save to logs/ ──────────────────────────
    os.makedirs(LOGS_DIR, exist_ok=True)
    filename   = os.path.join(LOGS_DIR, f"monthly_report_{now:%Y_%m}.txt")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(report_text)
    print(f"[performance_review] Report saved to {filename}")

    # ── Send to Telegram ──────────────────────
    tg_msg = (
        f"\U0001f4c5 <b>CryptoMind Monthly Report — {month_label}</b>\n\n"
        f"Trades:    {len(monthly)}  |  Win rate: {win_rt}%\n"
        f"P&L:       {CURRENCY_SYMBOL}{pnl:+,.2f}\n"
        f"Rec. Factor: {rf_label}\n"
        f"Expectancy:  {exp_label}\n\n"
        "<b>Next month recommendations:</b>\n"
    )
    for i, rec in enumerate(recs, 1):
        tg_msg += f"{i}. {rec}\n"

    send_message(tg_msg)
    print("[performance_review] Monthly report sent to Telegram.")
    return report_text


# ── TEST BLOCK ───────────────────────────────
if __name__ == "__main__":
    print("Performance Review — generating sample report")
    print("=" * 55)

    rf_value, rf_label   = get_recovery_factor()
    exp_value, exp_label = get_expectancy()

    print(f"Recovery Factor : {rf_label}")
    print(f"Expectancy      : {exp_label}")
    print()

    report = generate_monthly_report()
    print()
    print(report)
