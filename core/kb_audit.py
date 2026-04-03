# kb_audit.py -- CryptoMind Knowledge Base Audit
# Part of the CryptoMind open source project
# https://github.com/[to be added]
#
# Monthly audit of the knowledge base:
#   - RSS feed health check (4 sources)
#   - Chunk count per source in ChromaDB
#   - PDF ebook inventory in knowledge/
#   - Monthly reading plan recommendation
#
# Usage:
#   python core/kb_audit.py

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from datetime import datetime
from knowledge_brain import get_collection
from telegram_bot import send_message

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWLEDGE_DIR = os.path.join(PROJECT_ROOT, "knowledge")

# ── RSS SOURCES ──────────────────────────────
SOURCES = {
    "CoinDesk"       : "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "CoinTelegraph"  : "https://cointelegraph.com/rss",
    "Bitcoin Magazine": "https://bitcoinmagazine.com/.rss/full/",
    "Decrypt"        : "https://decrypt.co/feed",
}

# ── MONTHLY READING PLAN ─────────────────────
MONTHLY_EBOOK_PLAN = {
    1 : "Technical Analysis of the Financial Markets — John Murphy",
    2 : "Trading in the Zone — Mark Douglas",
    3 : "The Intelligent Investor — Benjamin Graham",
    4 : "Market Wizards — Jack Schwager",
    5 : "Reminiscences of a Stock Operator — Edwin Lef\u00e8vre",
    6 : "How to Make Money in Stocks — William O'Neil",
    7 : "Cryptoassets — Chris Burniske & Jack Tatar",
    8 : "The Bitcoin Standard — Saifedean Ammous",
    9 : "Flash Boys — Michael Lewis",
    10: "One Good Trade — Mike Bellafiore",
    11: "The Art and Science of Technical Analysis — Adam Grimes",
    12: "Trading Systems and Methods — Perry Kaufman",
}


# ── SOURCE HEALTH CHECK ──────────────────────
def check_source_health():
    """
    Checks each RSS feed is reachable (HTTP 200 and non-empty body).

    Returns:
        dict mapping source_name → (is_healthy: bool, status: str)
    """
    results = {}
    for name, url in SOURCES.items():
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": "CryptoMind/1.0"})
            if r.status_code == 200 and len(r.content) > 500:
                results[name] = (True, f"OK  ({r.status_code})")
            else:
                results[name] = (False, f"Empty response ({r.status_code})")
        except requests.exceptions.Timeout:
            results[name] = (False, "Timeout after 10s")
        except Exception as e:
            results[name] = (False, str(e)[:60])
    return results


# ── CHUNK COUNTS PER SOURCE ──────────────────
def get_chunk_counts():
    """
    Queries ChromaDB and returns the number of knowledge chunks
    stored from each source.

    Returns:
        dict mapping source_name → chunk_count
        Total chunk count is in result["__total__"]
    """
    try:
        collection = get_collection()
        all_items  = collection.get(include=["metadatas"])
        counts     = {}
        for meta in all_items.get("metadatas", []):
            src = meta.get("source", "unknown")
            counts[src] = counts.get(src, 0) + 1
        counts["__total__"] = sum(counts.values())
        return counts
    except Exception as e:
        return {"__error__": str(e), "__total__": 0}


# ── EBOOK INVENTORY ──────────────────────────
def check_ebooks():
    """
    Lists all PDF files in the knowledge/ folder with their sizes.

    Returns:
        list of dicts: {name, size_kb}
        Empty list if knowledge/ does not exist or has no PDFs.
    """
    ebooks = []
    if not os.path.exists(KNOWLEDGE_DIR):
        return ebooks
    for fname in sorted(os.listdir(KNOWLEDGE_DIR)):
        if fname.lower().endswith(".pdf"):
            fpath = os.path.join(KNOWLEDGE_DIR, fname)
            size_kb = os.path.getsize(fpath) / 1024
            ebooks.append({"name": fname, "size_kb": round(size_kb, 1)})
    return ebooks


# ── FULL AUDIT ───────────────────────────────
def run_audit():
    """
    Runs the full knowledge base audit:
    1. RSS source health
    2. ChromaDB chunk counts
    3. PDF ebook inventory
    4. Monthly reading recommendation

    Sends a summary to Telegram and prints results.
    """
    now          = datetime.now()
    month_book   = MONTHLY_EBOOK_PLAN.get(now.month, "No recommendation for this month")

    # ── Run checks ────────────────────────────
    health       = check_source_health()
    chunk_counts = get_chunk_counts()
    ebooks       = check_ebooks()

    total_chunks = chunk_counts.get("__total__", 0)
    healthy      = sum(1 for ok, _ in health.values() if ok)

    # ── Print report ──────────────────────────
    print("=" * 55)
    print("  CryptoMind Knowledge Base Audit")
    print(f"  {now:%d %b %Y %H:%M}")
    print("=" * 55)

    print("\n  RSS Feed Health:")
    for name, (ok, status) in health.items():
        tag = "[OK]   " if ok else "[WARN] "
        print(f"    {tag} {name:<20} {status}")

    print(f"\n  ChromaDB Chunks: {total_chunks} total")
    for src, count in chunk_counts.items():
        if src.startswith("__"):
            continue
        print(f"    {count:>4}  {src}")

    print(f"\n  PDFs in knowledge/: {len(ebooks)} file(s)")
    for eb in ebooks:
        print(f"    {eb['name']}  ({eb['size_kb']:.0f} KB)")

    print(f"\n  This month's recommended reading:")
    print(f"    {month_book}")
    print("=" * 55)

    # ── Send Telegram summary ──────────────────
    rss_line    = f"{healthy}/{len(SOURCES)} sources healthy"
    ebook_names = ", ".join(eb["name"] for eb in ebooks) if ebooks else "none"

    tg_msg = (
        f"\U0001f4da <b>CryptoMind KB Audit — {now:%B %Y}</b>\n\n"
        f"RSS sources : {rss_line}\n"
        f"KB chunks   : {total_chunks}\n"
        f"PDFs        : {len(ebooks)} ({ebook_names})\n\n"
        f"\U0001f4d6 <b>This month's book:</b>\n{month_book}"
    )
    send_message(tg_msg)

    return {
        "source_health" : health,
        "chunk_counts"  : chunk_counts,
        "ebooks"        : ebooks,
        "month_book"    : month_book,
    }


# ── TEST BLOCK ───────────────────────────────
if __name__ == "__main__":
    run_audit()
