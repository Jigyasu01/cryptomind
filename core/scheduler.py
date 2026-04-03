# scheduler.py -- CryptoMind Daily Task Scheduler
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import schedule
import time
import requests
from datetime import datetime
from scraper import run_scraper
from telegram_bot import send_message
from knowledge_brain import get_stats
from dashboard import daily_summary
from performance_review import generate_monthly_report
from kb_audit import run_audit

# ── MORNING ROUTINE ─────────────────────────
def morning_routine():
    """Runs every morning at 6 AM"""
    print(f"[{datetime.now():%H:%M}] Running morning routine...")
    run_scraper()  # Fetch latest articles
    fear_greed = get_fear_greed()
    stats = get_stats()
    msg = (
        f"\U0001F305 <b>Good morning! CryptoMind Daily Briefing</b>\n"
        f"{datetime.now():%d %b %Y}\n\n"
        f"\U0001F4DA {stats}\n"
        f"\U0001F4CA Fear & Greed: {fear_greed}\n\n"
        "Market scanner will run in 2 hours. \U0001F440"
    )
    send_message(msg)

# ── FEAR & GREED HELPER ──────────────────────
def get_fear_greed():
    try:
        r = requests.get("https://api.alternative.me/fng/", timeout=10)
        d = r.json()["data"][0]
        return f"{d['value']} ({d['value_classification']})"
    except:
        return "Unavailable"

# ── SCHEDULE SETUP ──────────────────────────
schedule.every().day.at("06:00").do(morning_routine)
schedule.every().day.at("20:00").do(daily_summary)
schedule.every().month.at("08:00").do(generate_monthly_report)
schedule.every().month.at("08:30").do(run_audit)

# ── MAIN LOOP ───────────────────────────────
if __name__ == "__main__":
    print("Scheduler started. Morning routine runs at 06:00.")
    send_message("\U000023F0 CryptoMind scheduler is running. Morning briefing at 6 AM daily.")
    morning_routine()  # Run once immediately on start
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute
