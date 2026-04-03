# executor.py -- CryptoMind Trade Execution Engine
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Full execution pipeline:
#   place_limit_buy() → wait_for_fill() → place_oco() → log + notify
#
# Always run with use_testnet=True until fully validated.

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import time
import json
from datetime import datetime
from config import (
    CURRENCY_SYMBOL,
    CURRENCY_TO_USDT_RATE,
    TRADING_CAPITAL,
)
from testnet_client import get_testnet_client, get_live_client
from trade_logger import log_open_trade, _load, _save
from telegram_bot import send_message

# ── PRECISION HELPER ─────────────────────────
def get_precision(client, symbol):
    """
    Returns the quantity and price decimal precision for a trading pair.
    Binance rejects orders with too many decimal places.
    """
    markets = client.load_markets()
    market  = markets[symbol]
    qty_precision   = market["precision"]["amount"]
    price_precision = market["precision"]["price"]
    return qty_precision, price_precision

# ── PLACE LIMIT BUY ──────────────────────────
def place_limit_buy(client, symbol, capital, entry_price):
    """
    Places a limit buy order.

    capital      : amount in local currency (converted to USDT internally)
    entry_price  : the limit price to buy at (in USDT)

    Returns the ccxt order dict.
    """
    usdt_capital = capital / CURRENCY_TO_USDT_RATE
    qty_precision, price_precision = get_precision(client, symbol)
    quantity = usdt_capital / entry_price
    quantity = float(client.amount_to_precision(symbol, quantity))
    price    = float(client.price_to_precision(symbol, entry_price))
    print(f"  Placing limit buy: {quantity} {symbol} @ {price} USDT "
          f"({CURRENCY_SYMBOL}{capital:,.0f} = {usdt_capital:.2f} USDT)")
    order = client.create_limit_buy_order(symbol, quantity, price)
    print(f"  Buy order placed. ID: {order['id']}  Status: {order['status']}")
    return order

# ── WAIT FOR FILL ────────────────────────────
def wait_for_fill(client, symbol, order_id, timeout_minutes=30):
    """
    Polls Binance every 30 seconds until the order is filled or timeout.

    Returns:
        'filled'   -- order fully filled
        'partial'  -- order partially filled at timeout
        'expired'  -- order still open at timeout
        'canceled' -- order was canceled externally
    """
    deadline = time.time() + (timeout_minutes * 60)
    print(f"  Waiting up to {timeout_minutes}m for order {order_id} to fill...")
    while time.time() < deadline:
        order = client.fetch_order(order_id, symbol)
        status   = order["status"]        # 'open', 'closed', 'canceled'
        filled   = order.get("filled", 0)
        amount   = order.get("amount", 0)
        if status == "closed":
            print(f"  Order {order_id} fully filled ({filled} units).")
            return "filled"
        if status == "canceled":
            print(f"  Order {order_id} was canceled externally.")
            return "canceled"
        if filled > 0:
            pct = (filled / amount * 100) if amount else 0
            print(f"  Partial fill: {filled}/{amount} ({pct:.1f}%). Waiting...")
        else:
            print(f"  Still open. Checking again in 30s...")
        time.sleep(30)
    # Timeout — check one more time for partial
    order  = client.fetch_order(order_id, symbol)
    filled = order.get("filled", 0)
    if filled > 0:
        print(f"  Timeout reached with partial fill ({filled} units).")
        return "partial"
    print(f"  Timeout reached. Order {order_id} not filled.")
    return "expired"

# ── PLACE OCO ────────────────────────────────
def place_oco(client, symbol, quantity, stop_price, target_price):
    """
    Places a One-Cancels-Other sell order:
      - Limit sell at target_price  (take profit)
      - Stop-limit sell at stop_price with 1% execution buffer below trigger

    Returns the ccxt order dict.
    """
    # 1% buffer: stop executes slightly below the trigger to avoid slippage gaps
    stop_limit_price = float(client.price_to_precision(
        symbol, stop_price * 0.99
    ))
    stop_trigger     = float(client.price_to_precision(symbol, stop_price))
    target           = float(client.price_to_precision(symbol, target_price))
    qty              = float(client.amount_to_precision(symbol, quantity))
    print(f"  Placing OCO: qty={qty}  target={target}  "
          f"stop_trigger={stop_trigger}  stop_limit={stop_limit_price}")
    order = client.create_order(
        symbol = symbol,
        type   = "oco",
        side   = "sell",
        amount = qty,
        price  = target,
        params = {
            "stopPrice"            : stop_trigger,
            "stopLimitPrice"       : stop_limit_price,
            "stopLimitTimeInForce" : "GTC",
        },
    )
    print(f"  OCO placed. Order list ID: {order.get('orderListId', order.get('id'))}")
    return order

# ── FULL EXECUTION FLOW ──────────────────────
def execute_trade(signal, use_testnet=True):
    """
    Runs the complete execution pipeline for one trade signal:
      1. Place limit buy
      2. Wait for fill
      3. Place OCO (stop + target)
      4. Log trade
      5. Send Telegram confirmation

    signal dict must contain:
        symbol, entry, stop_loss, take_profit,
        position_size, score, label
    Optional: ai_reasoning
    """
    client = get_testnet_client() if use_testnet else get_live_client()
    mode   = "TESTNET" if use_testnet else "LIVE"
    symbol     = signal["symbol"]
    entry      = signal["entry"]
    stop       = signal["stop_loss"]
    target     = signal["take_profit"]
    capital    = signal["position_size"]   # local currency
    confidence = signal["score"]
    label      = signal["label"]
    reasoning  = signal.get("ai_reasoning", "")
    print(f"\n[{mode}] Executing trade: {symbol}")
    print(f"  Entry={entry}  Stop={stop}  Target={target}  "
          f"Capital={CURRENCY_SYMBOL}{capital:,.0f}  Confidence={confidence}/100")

    # ── STEP 1: Limit buy ────────────────────
    try:
        buy_order = place_limit_buy(client, symbol, capital, entry)
    except Exception as e:
        print(f"  Buy order failed: {e}")
        send_message(
            f"\U0000274C <b>Execution failed: {symbol}</b>\n"
            f"Could not place buy order\n{e}"
        )
        return None

    buy_order_id = buy_order["id"]
    filled_qty   = buy_order.get("filled", 0) or buy_order.get("amount", 0)

    # ── STEP 2: Log the trade immediately ────
    log_open_trade(symbol, entry, stop, target, capital, confidence, reasoning)
    # Attach order IDs to the log record so order_manager can track them
    trades = _load("open")
    for trade in reversed(trades):  # Newest entry is last
        if trade["symbol"] == symbol and "buy_order_id" not in trade:
            trade["buy_order_id"] = buy_order_id
            trade["mode"]         = mode
            break
    _save("open", trades)

    # ── STEP 3: Wait for fill ─────────────────
    fill_result = wait_for_fill(client, symbol, buy_order_id)

    if fill_result == "expired":
        print("  Order not filled within timeout. Leaving open for order_manager.")
        send_message(
            f"\U000023F3 <b>Unfilled order: {symbol}</b>\n"
            f"Limit buy at {entry} has not filled after 30 minutes.\n"
            f"Order ID: <code>{buy_order_id}</code>"
        )
        return buy_order

    if fill_result == "canceled":
        return None

    # For partial fill, use actual filled quantity
    if fill_result == "partial":
        order    = client.fetch_order(buy_order_id, symbol)
        filled_qty = order.get("filled", 0)
    else:
        order    = client.fetch_order(buy_order_id, symbol)
        filled_qty = order.get("filled", filled_qty)

    if filled_qty <= 0:
        print("  No quantity filled. Aborting OCO placement.")
        return None

    # ── STEP 4: Place OCO ────────────────────
    try:
        oco_order = place_oco(client, symbol, filled_qty, stop, target)
        oco_id    = oco_order.get("orderListId", oco_order.get("id"))
        # Update log record with OCO ID
        trades = _load("open")
        for trade in trades:
            if trade["symbol"] == symbol and trade.get("buy_order_id") == buy_order_id:
                trade["oco_order_id"] = str(oco_id)
                break
        _save("open", trades)
    except Exception as e:
        print(f"  OCO placement failed: {e}")
        send_message(
            f"\U0001F534 <b>OCO failed: {symbol}</b>\n"
            f"Buy filled but could not place stop/target.\n"
            f"MANUALLY set stop at {stop} and target at {target}.\n"
            f"Error: {e}"
        )
        return buy_order

    # ── STEP 5: Telegram confirmation ────────
    rr = round((target - entry) / (entry - stop), 2) if (entry - stop) > 0 else 0
    send_message(
        f"\U0001F7E2 <b>Trade Entered [{mode}]: {symbol}</b>\n\n"
        f"\U0001F4B0 Capital:    {CURRENCY_SYMBOL}{capital:,.0f}\n"
        f"\U0001F4C8 Entry:      {entry}\n"
        f"\U0001F6D1 Stop-Loss:  {stop}\n"
        f"\U0001F3AF Target:     {target}\n"
        f"\U0001F522 R:R Ratio:  1:{rr}\n"
        f"\U0001F9E0 Confidence: {confidence}/100 ({label})\n\n"
        f"OCO order active. CryptoMind is monitoring."
    )
    print(f"  Trade execution complete for {symbol}.")
    return {"buy_order": buy_order, "oco_order": oco_order}

# ── TEST ─────────────────────────────────────
if __name__ == "__main__":
    print("Executor test — placing a limit buy on Testnet (20% below market)...")
    print("Order will be placed then immediately cancelled.\n")
    try:
        client  = get_testnet_client()
        ticker  = client.fetch_ticker("BTC/USDT")
        market_price = ticker["last"]
        test_price   = round(market_price * 0.80, 2)  # 20% below — will not fill
        print(f"  BTC/USDT market price: {market_price}")
        print(f"  Placing test limit buy at: {test_price} (20% below market)")
        qty_prec, _ = get_precision(client, "BTC/USDT")
        # Use 10 USDT worth for the test
        test_qty = float(client.amount_to_precision("BTC/USDT", 10 / test_price))
        order    = client.create_limit_buy_order("BTC/USDT", test_qty, test_price)
        print(f"  Order placed:  ID={order['id']}  qty={test_qty}  status={order['status']}")
        # Cancel immediately
        client.cancel_order(order["id"], "BTC/USDT")
        print(f"  Order cancelled. Executor test complete.")
    except Exception as e:
        print(f"  Test failed: {e}")
