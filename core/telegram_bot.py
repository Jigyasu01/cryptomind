# telegram_bot.py -- CryptoMind Telegram Notification Sender
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from datetime import datetime
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

# ── SEND MESSAGE FUNCTION ────────────────────
def send_message(text):
    """Sends any text message to your Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"  # Allows bold and formatting
    }
    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code == 200:
            print("Telegram message sent successfully")
        else:
            print(f"Failed to send message: {response.text}")
    except Exception as e:
        print(f"Telegram error: {e}")

# ── MORNING BRIEFING FUNCTION ───────────────
def send_morning_briefing(movers, fear_greed):
    """Sends the daily morning market briefing"""
    timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")
    msg = (
        f"\U0001F916 <b>CryptoMind Morning Briefing</b>\n"
        f"{timestamp}\n\n"
        "<b>Top Movers (24hr):</b>\n"
    )
    for coin in movers[:5]:  # Show top 5 movers
        arrow = "\U0001F4C8" if coin["change"] >= 0 else "\U0001F4C9"
        msg += f"{arrow} {coin['symbol']}: {coin['change']:+.2f}%\n"

    msg += f"\n<b>Fear & Greed Index:</b> {fear_greed}\n"
    msg += "\nCryptoMind is watching the market. \U0001F440"

    send_message(msg)

# ── TEST FUNCTION ───────────────────────────
if __name__ == "__main__":
    # Run this file directly to send a test message
    send_message(
        "\U0001F916 <b>CryptoMind is online!</b>\n\n"
        "Your Telegram connection is working correctly.\n"
        "CryptoMind is ready to send alerts."
    )
