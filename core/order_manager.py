# order_manager.py -- CryptoMind Open Order Monitor and Manager
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Checks every open trade against Binance and handles:
#   - Stale unfilled limit buys (cancels after timeout)
#   - Partially filled entries
#   - OCO completion detection (stop or target hit)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from config import CURRENCY_SYMBOL
from testnet_client import get_testnet_client, get_live_client
from trade_logger import _load, _save, close_trade
from telegram_bot import send_message

# Unfilled limit buy is considered stale after this many minutes
STALE_ENTRY_TIMEOUT_MINUTES = 60

# ── CANCEL STALE ENTRY ───────────────────────
def cancel_stale_entry(client, symbol, order_id):
    """
    Cancels an unfilled limit buy and removes the trade from open logs.
    Sends a Telegram notification.
    """
    print(f"  Cancelling stale entry: {symbol}  order={order_id}")
    try:
        client.cancel_order(order_id, symbol)
        print(f"  Cancelled order {order_id}.")
    except Exception as e:
        print(f"  Cancel failed (may already be cancelled): {e}")
    # Remove from open trades log
    trades = _load("open")
    before = len(trades)
    trades = [t for t in trades if str(t.get("buy_order_id")) != str(order_id)]
    _save("open", trades)
    removed = before - len(trades)
    send_message(
        f"\U000023F3 <b>Stale entry cancelled: {symbol}</b>\n"
        f"Limit buy order {order_id} did not fill within "
        f"{STALE_ENTRY_TIMEOUT_MINUTES} minutes.\n"
        f"Capital returned to available pool."
    )
    print(f"  Removed {removed} trade record(s) from open log.")

# ── HANDLE PARTIAL FILL ──────────────────────
def handle_partial_fill(client, symbol, order_id):
    """
    Handles a partially filled limit buy:
      - Cancels the remaining unfilled portion
      - If >= 50% filled: places OCO for the filled quantity
      - If < 50% filled: cancels entirely and logs the negligible fill

    Returns the filled quantity (0 if entire order cancelled).
    """
    order  = client.fetch_order(order_id, symbol)
    filled = order.get("filled", 0)
    amount = order.get("amount", 1)
    pct    = (filled / amount * 100) if amount else 0
    print(f"  Partial fill detected: {filled}/{amount} ({pct:.1f}%)")
    # Cancel the unfilled remainder
    try:
        client.cancel_order(order_id, symbol)
        print(f"  Cancelled unfilled remainder of order {order_id}.")
    except Exception as e:
        print(f"  Could not cancel remainder (may already be closed): {e}")
    if pct < 50:
        print("  Fill < 50% — treating as negligible, removing from log.")
        trades = _load("open")
        trades = [t for t in trades if str(t.get("buy_order_id")) != str(order_id)]
        _save("open", trades)
        send_message(
            f"\U0001F7E1 <b>Partial fill discarded: {symbol}</b>\n"
            f"Only {pct:.1f}% filled ({filled} units). Trade cancelled."
        )
        return 0
    print(f"  Fill >= 50% ({pct:.1f}%) — proceeding with filled quantity {filled}.")
    send_message(
        f"\U0001F7E1 <b>Partial fill accepted: {symbol}</b>\n"
        f"{pct:.1f}% filled ({filled} units).\n"
        f"OCO will be placed for the filled portion."
    )
    return filled

# ── CHECK ALL ORDERS ─────────────────────────
def check_all_orders(use_testnet=True):
    """
    Iterates over every trade in open_trades.json and checks its
    current status on Binance.

    Handles four cases for each trade:
      1. buy_order still open and recent     → report, skip
      2. buy_order still open and stale      → cancel it
      3. buy_order partially filled          → handle partial fill
      4. oco_order exists and is closed      → mark trade as complete
    """
    client = get_testnet_client() if use_testnet else get_live_client()
    mode   = "TESTNET" if use_testnet else "LIVE"
    trades = _load("open")
    if not trades:
        print(f"[{mode}] No open trades to check.")
        return
    print(f"[{mode}] Checking {len(trades)} open trade(s)...\n")
    for trade in list(trades):  # list() so we can mutate trades inside
        symbol   = trade["symbol"]
        open_dt  = datetime.fromisoformat(trade["open_date"])
        age_mins = (datetime.now() - open_dt).total_seconds() / 60
        buy_id   = trade.get("buy_order_id")
        oco_id   = trade.get("oco_order_id")
        print(f"  {symbol}  (open {age_mins:.0f}m ago)")
        # ── Case A: OCO is active — check if it closed ────────────────────
        if oco_id:
            try:
                oco = client.fetch_order_trades(symbol)
                # Check if the oco order list is complete
                oco_status = client.fetch_order(int(oco_id), symbol)
                if oco_status["status"] in ("closed", "canceled"):
                    exit_price = oco_status.get("average") or oco_status.get("price")
                    result     = "WIN" if float(exit_price) >= trade["target"] else "LOSS"
                    print(f"    OCO closed → {result} at {exit_price}")
                    close_trade(symbol, float(exit_price), result)
                    send_message(
                        f"\U0001F3AF <b>Trade Closed: {symbol}</b>\n"
                        f"Result: <b>{result}</b>\n"
                        f"Exit price: {exit_price}"
                    )
                else:
                    print(f"    OCO still active ({oco_status['status']}). Holding.")
            except Exception as e:
                print(f"    Could not fetch OCO status: {e}")
            continue
        # ── Case B: Limit buy — check its status ──────────────────────────
        if not buy_id:
            print(f"    No order ID recorded. Skipping.")
            continue
        try:
            order  = client.fetch_order(buy_id, symbol)
        except Exception as e:
            print(f"    Could not fetch order {buy_id}: {e}")
            continue
        status = order["status"]
        filled = order.get("filled", 0)
        amount = order.get("amount", 0)
        print(f"    Buy order {buy_id}: status={status}  "
              f"filled={filled}/{amount}  age={age_mins:.0f}m")
        if status == "closed":
            print(f"    Fully filled but no OCO yet. "
                  f"Run executor to place OCO for {filled} units.")
        elif status == "open" and filled > 0:
            # Partially filled
            filled_qty = handle_partial_fill(client, symbol, buy_id)
            if filled_qty > 0:
                print(f"    Partial fill handled. "
                      f"Executor should now place OCO for {filled_qty} units.")
        elif status == "open" and age_mins >= STALE_ENTRY_TIMEOUT_MINUTES:
            cancel_stale_entry(client, symbol, buy_id)
        elif status == "canceled":
            print(f"    Order already cancelled externally. Removing from log.")
            trades = _load("open")
            trades = [t for t in trades
                      if str(t.get("buy_order_id")) != str(buy_id)]
            _save("open", trades)
        else:
            print(f"    Waiting for fill ({age_mins:.0f}m elapsed).")
    print("\nOrder check complete.")

# ── TEST ─────────────────────────────────────
if __name__ == "__main__":
    print("Order Manager — checking all open order statuses on Testnet...\n")
    check_all_orders(use_testnet=True)
