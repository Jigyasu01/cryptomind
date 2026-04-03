# health_check.py -- CryptoMind System Health Check
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Runs 7 checks and reports [PASS] / [FAIL] for each.
# Exit code 0 if all pass, 1 if any fail.
#
# Usage:
#   python core/health_check.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── RESULT HELPERS ───────────────────────────
_results = []

def _pass(name, detail=""):
    msg = f"  [PASS] {name}"
    if detail: msg += f"  ({detail})"
    print(msg)
    _results.append((name, True))

def _fail(name, detail=""):
    msg = f"  [FAIL] {name}"
    if detail: msg += f"  — {detail}"
    print(msg)
    _results.append((name, False))

# ── CHECK 1: CONFIG KEYS ─────────────────────
def check_config():
    """All required API keys are present in .env"""
    try:
        from config import (
            BINANCE_API_KEY, BINANCE_SECRET_KEY,
            TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
            CLAUDE_API_KEY,
        )
        required = {
            "BINANCE_API_KEY"   : BINANCE_API_KEY,
            "BINANCE_SECRET_KEY": BINANCE_SECRET_KEY,
            "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
            "TELEGRAM_CHAT_ID"  : TELEGRAM_CHAT_ID,
            "CLAUDE_API_KEY"    : CLAUDE_API_KEY,
        }
        missing = [k for k, v in required.items() if not v]
        if missing:
            _fail("Config keys", f"Missing: {', '.join(missing)}")
        else:
            _pass("Config keys", f"All {len(required)} keys loaded")
    except Exception as e:
        _fail("Config keys", str(e))

# ── CHECK 2: BINANCE LIVE CONNECTION ─────────
def check_binance_live():
    """Can connect to Binance live API"""
    try:
        from testnet_client import get_live_client
        client = get_live_client()
        server_time = client.fetch_time()
        _pass("Binance live connection", f"Server time received")
    except Exception as e:
        _fail("Binance live connection", str(e))

# ── CHECK 3: BINANCE TESTNET CONNECTION ──────
def check_binance_testnet():
    """Can connect to Binance demo-api.binance.com"""
    try:
        from testnet_client import get_testnet_client
        client  = get_testnet_client()
        balance = client.fetch_balance()
        usdt    = balance["total"].get("USDT", 0)
        _pass("Binance testnet connection",
              f"testnet.binance.vision OK  |  USDT balance: {usdt:.2f}")
    except Exception as e:
        _fail("Binance testnet connection", str(e))

# ── CHECK 4: CLAUDE API ──────────────────────
def check_claude():
    """Claude API key is valid and reachable"""
    try:
        import anthropic
        from config import CLAUDE_API_KEY
        client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
        response = client.messages.create(
            model    = "claude-haiku-4-5-20251001",
            max_tokens = 10,
            messages = [{"role": "user", "content": "ping"}],
        )
        _pass("Claude API", f"Model responded OK")
    except Exception as e:
        _fail("Claude API", str(e))

# ── CHECK 5: CHROMADB KNOWLEDGE BASE ─────────
def check_chromadb():
    """ChromaDB collection is accessible and contains at least one chunk"""
    try:
        from knowledge_brain import get_collection, get_stats
        collection = get_collection()
        count      = collection.count()
        stats      = get_stats()
        if count == 0:
            _fail("ChromaDB knowledge base",
                  "Collection is empty — run pdf_processor.py or scraper.py")
        else:
            _pass("ChromaDB knowledge base", stats)
    except Exception as e:
        _fail("ChromaDB knowledge base", str(e))

# ── CHECK 6: LOG FILES ───────────────────────
def check_log_files():
    """All three JSON log files exist and contain valid JSON"""
    log_files = {
        "open_trades"      : "logs/open_trades.json",
        "completed_trades" : "logs/completed_trades.json",
        "pending_signals"  : "logs/pending_signals.json",
    }
    missing  = []
    invalid  = []
    for name, path in log_files.items():
        if not os.path.exists(path):
            missing.append(name)
            continue
        try:
            import json
            with open(path) as f:
                json.load(f)
        except Exception:
            invalid.append(name)
    if missing:
        _fail("Log files", f"Missing: {', '.join(missing)}")
    elif invalid:
        _fail("Log files", f"Invalid JSON in: {', '.join(invalid)}")
    else:
        _pass("Log files", f"All {len(log_files)} files present and valid")

# ── CHECK 7: CIRCUIT BREAKER ─────────────────
def check_circuit_breaker_status():
    """Circuit breaker is not currently paused"""
    try:
        from circuit_breaker import is_paused, PAUSE_FILE
        import json
        if is_paused():
            with open(PAUSE_FILE) as f:
                record = json.load(f)
            _fail("Circuit breaker",
                  f"PAUSED — {record.get('reason', 'unknown reason')}")
        else:
            _pass("Circuit breaker", "Not paused — safe to trade")
    except Exception as e:
        _fail("Circuit breaker", str(e))

# ── MAIN ─────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  CryptoMind Health Check")
    print("=" * 55)
    check_config()
    check_binance_live()
    check_binance_testnet()
    check_claude()
    check_chromadb()
    check_log_files()
    check_circuit_breaker_status()
    print("=" * 55)
    passed = sum(1 for _, ok in _results if ok)
    total  = len(_results)
    failed = [name for name, ok in _results if not ok]
    if not failed:
        print(f"  All {total}/{total} checks passed. System ready.")
        sys.exit(0)
    else:
        print(f"  {passed}/{total} checks passed.")
        print(f"  Failed: {', '.join(failed)}")
        sys.exit(1)
