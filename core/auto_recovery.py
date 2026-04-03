# auto_recovery.py -- CryptoMind Auto-Recovery and Retry Utilities
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Provides three utilities:
#   with_retry      -- decorator: retries a function with exponential backoff
#   safe_scan       -- wraps a scan function, returns [] on unrecoverable error
#   reconnect_loop  -- keeps a WebSocket monitor alive by re-running on crash

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import time
import functools

# ── WITH_RETRY DECORATOR ─────────────────────
def with_retry(max_attempts=5, base_delay=1, max_delay=60, alert_on_fail=True):
    """
    Retries the decorated function on exception using exponential backoff.

    Delays between attempts (base_delay=1): 1s, 2s, 4s, 8s, 16s … capped at max_delay.
    On final failure, sends a Telegram alert if alert_on_fail=True.
    Returns None if all attempts are exhausted.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exc = e
                    if attempt == max_attempts:
                        break
                    delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
                    print(
                        f"[with_retry] {func.__name__} attempt {attempt}/{max_attempts} "
                        f"failed: {e}. Retrying in {delay}s..."
                    )
                    time.sleep(delay)

            # All attempts exhausted
            print(f"[with_retry] {func.__name__} failed after {max_attempts} attempts: {last_exc}")
            if alert_on_fail:
                try:
                    from telegram_bot import send_message
                    send_message(
                        f"\u26a0\ufe0f <b>CryptoMind Alert</b>\n"
                        f"<b>{func.__name__}</b> failed after {max_attempts} attempts.\n"
                        f"Last error: {last_exc}"
                    )
                except Exception:
                    pass
            return None
        return wrapper
    return decorator


# ── SAFE_SCAN WRAPPER ────────────────────────
def safe_scan(scan_function):
    """
    Wraps a scan function with a top-level error handler.
    Returns the function's result on success, or [] on unrecoverable error.
    Sends a Telegram alert if the scan crashes entirely.
    """
    name = getattr(scan_function, "__name__", "scan_function")
    try:
        return scan_function()
    except Exception as e:
        print(f"[safe_scan] {name} crashed: {e}")
        try:
            from telegram_bot import send_message
            send_message(
                f"\u26a0\ufe0f <b>CryptoMind Alert</b>\n"
                f"Scan <b>{name}</b> crashed with unrecoverable error:\n{e}"
            )
        except Exception:
            pass
        return []


# ── RECONNECT_LOOP ───────────────────────────
def reconnect_loop(monitor_function, interval=5):
    """
    Keeps a monitor function running indefinitely.
    If it raises an exception (e.g. WebSocket disconnect), waits `interval`
    seconds then calls it again. Stops cleanly on KeyboardInterrupt.
    """
    name = getattr(monitor_function, "__name__", "monitor")
    print(f"[reconnect_loop] Starting {name}. Auto-reconnect interval: {interval}s.")
    while True:
        try:
            monitor_function()
        except KeyboardInterrupt:
            print(f"[reconnect_loop] {name} stopped by user.")
            break
        except Exception as e:
            print(f"[reconnect_loop] {name} disconnected: {e}. Reconnecting in {interval}s...")
            try:
                from telegram_bot import send_message
                send_message(
                    f"\U0001f504 <b>CryptoMind</b>\n"
                    f"WebSocket monitor <b>{name}</b> disconnected:\n{e}\n"
                    f"Reconnecting in {interval}s..."
                )
            except Exception:
                pass
            time.sleep(interval)


# ── TEST BLOCK ───────────────────────────────
if __name__ == "__main__":
    print("Testing with_retry: simulates 3 failures then success")
    print("-" * 50)

    _call_count = 0

    @with_retry(max_attempts=5, base_delay=1, alert_on_fail=False)
    def flaky_function():
        global _call_count
        _call_count += 1
        if _call_count < 4:
            raise ValueError(f"Simulated failure #{_call_count}")
        return f"Success on attempt #{_call_count}!"

    result = flaky_function()
    print(f"Result: {result}")
    print("-" * 50)
    print("with_retry test complete.")
