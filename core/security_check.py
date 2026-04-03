# security_check.py -- CryptoMind Security Audit
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Checks:
#   1. .env file exists
#   2. No API keys hardcoded in any .py files
#   3. logs/ folder contains no API keys
#
# Usage:
#   python core/security_check.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import re

# Root of the project (one level above core/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Patterns that indicate a hardcoded secret
HARDCODED_PATTERNS = [
    r"sk-ant-api",      # Anthropic/Claude API keys
    r"BNTEST",          # Binance testnet key fragment
    r"paste_your",      # Common placeholder left in source
]

_results = []

def _ok(name, detail=""):
    msg = f"  [OK]      {name}"
    if detail:
        msg += f"  ({detail})"
    print(msg)
    _results.append(True)

def _warn(name, detail=""):
    msg = f"  [WARNING] {name}"
    if detail:
        msg += f"  — {detail}"
    print(msg)
    _results.append(False)


# ── CHECK 1: .env FILE EXISTS ────────────────
def check_env_file():
    env_path = os.path.join(PROJECT_ROOT, ".env")
    if os.path.exists(env_path):
        _ok(".env file", "found at project root")
    else:
        _warn(".env file", f"not found at {env_path} — copy .env.example and fill in your keys")


# ── CHECK 2: NO HARDCODED KEYS IN .py FILES ──
def check_no_hardcoded_keys():
    """Scans every .py file in the project (excluding .venv) for key patterns."""
    hits = []
    this_file = os.path.abspath(__file__)
    for dirpath, dirnames, filenames in os.walk(PROJECT_ROOT):
        # Skip virtual environment and __pycache__
        dirnames[:] = [
            d for d in dirnames
            if d not in (".venv", "__pycache__", ".git", "node_modules")
        ]
        for filename in filenames:
            if not filename.endswith(".py"):
                continue
            filepath = os.path.join(dirpath, filename)
            # Skip this file — it contains the patterns by design
            if os.path.abspath(filepath) == this_file:
                continue
            try:
                with open(filepath, encoding="utf-8", errors="ignore") as f:
                    for lineno, line in enumerate(f, 1):
                        for pattern in HARDCODED_PATTERNS:
                            if re.search(pattern, line):
                                rel = os.path.relpath(filepath, PROJECT_ROOT)
                                hits.append(f"{rel}:{lineno} matches '{pattern}'")
            except Exception:
                pass

    if hits:
        _warn("No hardcoded API keys in .py files",
              f"{len(hits)} match(es) found: " + "; ".join(hits[:3])
              + (" ..." if len(hits) > 3 else ""))
    else:
        _ok("No hardcoded API keys in .py files",
            f"scanned patterns: {', '.join(HARDCODED_PATTERNS)}")


# ── CHECK 3: logs/ FOLDER CLEAN ──────────────
def check_logs_clean():
    """Checks that no log file contains any of the key patterns."""
    logs_dir = os.path.join(PROJECT_ROOT, "logs")
    if not os.path.exists(logs_dir):
        _ok("logs/ folder clean", "logs/ directory does not exist yet")
        return

    hits = []
    for filename in os.listdir(logs_dir):
        filepath = os.path.join(logs_dir, filename)
        if not os.path.isfile(filepath):
            continue
        try:
            with open(filepath, encoding="utf-8", errors="ignore") as f:
                content = f.read()
            for pattern in HARDCODED_PATTERNS:
                if re.search(pattern, content):
                    hits.append(f"{filename} matches '{pattern}'")
        except Exception:
            pass

    if hits:
        _warn("logs/ folder clean",
              f"{len(hits)} match(es): " + "; ".join(hits))
    else:
        _ok("logs/ folder clean", "no key patterns found in log files")


# ── MAIN ─────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("  CryptoMind Security Check")
    print("=" * 50)
    check_env_file()
    check_no_hardcoded_keys()
    check_logs_clean()
    print("=" * 50)
    warnings = _results.count(False)
    if warnings == 0:
        print("  Security check complete. All checks passed.")
    else:
        print(f"  Security check complete. {warnings} warning(s) found.")
    sys.exit(0 if warnings == 0 else 1)
