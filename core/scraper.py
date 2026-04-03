# scraper.py -- CryptoMind Crypto News RSS Scraper
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import feedparser
import requests
import hashlib
import re
from datetime import datetime
from knowledge_brain import add_knowledge, get_stats

# ── RSS FEED SOURCES ────────────────────────
SOURCES = [
    {"name": "coindesk",     "url": "https://www.coindesk.com/arc/outboundfeeds/rss/"},
    {"name": "cointelegraph", "url": "https://cointelegraph.com/rss"},
    {"name": "decrypt",      "url": "https://decrypt.co/feed"},
    {"name": "cryptoslate",  "url": "https://cryptoslate.com/feed/"},
]

# ── CLEAN HTML FROM ARTICLE TEXT ────────────
def clean_text(text):
    """Removes HTML tags and extra whitespace"""
    text = re.sub(r'<[^>]+>', " ", text)
    text = re.sub(r'\s+', " ", text)
    return text.strip()

# ── FETCH ARTICLES FROM ONE SOURCE ──────────
def fetch_source(source):
    """Fetches latest 5 articles from one RSS feed"""
    try:
        feed = feedparser.parse(source["url"])
        articles = []
        for entry in feed.entries[:5]:  # Latest 5 articles
            title = entry.get("title", "")
            summary = entry.get("summary", entry.get("description", ""))
            text = clean_text(f"{title}. {summary}")
            if len(text) > 100:  # Skip empty/very short articles
                articles.append({
                    "text": text,
                    "source": source["name"],
                    "id": hashlib.md5(text.encode()).hexdigest()[:16]
                })
        return articles
    except Exception as e:
        print(f"Failed to fetch {source['name']}: {e}")
        return []

# ── RUN FULL SCRAPE ─────────────────────────
def run_scraper():
    """Scrapes all sources and stores articles in ChromaDB"""
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"Starting scrape for {today}...")
    total_stored = 0
    for source in SOURCES:
        articles = fetch_source(source)
        for article in articles:
            chunk_id = f"{today}_{article['id']}"
            try:
                add_knowledge(article["text"], article["source"], chunk_id)
                total_stored += 1
            except:
                pass  # Skip duplicates silently
    print(f"Scrape complete. {total_stored} new articles stored.")
    print(get_stats())

if __name__ == "__main__":
    run_scraper()
