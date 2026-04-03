# Week 2 — The Knowledge Brain

## What You Build This Week

Week 2 gives CryptoMind a brain. You build a vector database (ChromaDB) that stores knowledge from your trading ebooks and auto-scraped blogs. When the AI evaluates a trade, it queries this database first — grounding its reasoning in your specific knowledge library rather than generic AI knowledge alone.

This is what separates CryptoMind from a generic signal bot.

---

## How the Knowledge Brain Works

```
Your PDF ebooks
      +              → ChromaDB Vector DB → Claude queries it → Trade reasoning
Auto-scraped blogs                           before every signal
```

Every chunk of text stored in ChromaDB gets converted into a vector — a mathematical representation of its meaning. When Claude evaluates a trade, it searches for the most relevant chunks and uses them as context. This is called RAG (Retrieval-Augmented Generation).

---

## Day 8 — Claude API Setup

### Get your API key

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Click API Keys → Create Key
3. Copy the key immediately — it's only shown once

### Add to .env

```
CLAUDE_API_KEY=your_key_here
```

### Test the connection

```bash
python core/claude_client.py
```

**Expected output:** Claude responds to a test prompt about trading.

### Cost awareness

Each trade analysis costs approximately $0.30–0.50. At 15–25 signals per month, expect $5–10/month in Claude API costs. See the [Cost Guide](../README.md#cost-guide) for full details.

---

## Day 9 — ChromaDB Setup

ChromaDB is a local vector database that runs entirely on your laptop — no cloud service needed.

```bash
python core/knowledge_brain.py
```

**Expected output:**
```
ChromaDB initialized successfully
Knowledge base contains 0 chunks
```

The database is empty until you add ebooks and articles.

---

## Day 10 — Add Your First Ebook

### Get a trading PDF

Place any trading-related PDF in the `knowledge/` folder. Good starting books:

- Technical Analysis of the Financial Markets — John Murphy
- Trade Your Way to Financial Freedom — Van Tharp
- The Bitcoin Standard — Saifedean Ammous

### Process the PDF

```bash
python core/pdf_processor.py
```

**Expected output:**
```
Processing: knowledge/your_book.pdf
Found 247 chunks to store...
Done! Stored 247/247 chunks.
Knowledge base contains 247 chunks
```

### How to add more ebooks later

Drop any PDF into the `knowledge/` folder and run `pdf_processor.py` again. It only processes new files — existing chunks are not duplicated.

---

## Day 11 — RAG Pipeline

Test that Claude can answer questions using your knowledge base:

```bash
python core/rag_pipeline.py
```

**Expected output:** Claude answers a trading question and cites specific passages from your ebook.

If Claude's answer references your book content, the RAG pipeline is working correctly.

---

## Day 12 — Blog Auto-Scraper

The scraper fetches daily articles from crypto news RSS feeds and adds them to your knowledge base automatically.

### Configure sources

The scraper is pre-configured with 4 sources in `core/scraper.py`:
- CoinDesk Analysis
- CoinTelegraph
- Decrypt
- CryptoSlate

### Test the scraper

```bash
python core/scraper.py
```

**Expected output:**
```
Scraping CoinDesk... 8 new articles added
Scraping CoinTelegraph... 5 new articles added
Total new chunks added: 47
```

---

## Day 13 — Automated Scheduling

The scheduler runs the scraper automatically every morning at 6 AM.

```bash
python core/scheduler.py
```

Leave this running in a terminal. It will trigger the scraper at 6 AM daily without any manual action.

To run the scraper immediately without waiting:

```bash
python core/scraper.py
```

---

## Day 14 — Connect Knowledge to Alerts

Update `main.py` to include AI reasoning in every Telegram alert. Run the full pipeline:

```bash
python core/main.py
```

Your Telegram alerts should now include an **AI Analysis** section explaining why the signal was generated, with reasoning drawn from your knowledge base.

---

## Week 2 Complete Checklist

- [ ] Claude API key working
- [ ] ChromaDB initialized and storing chunks
- [ ] At least one ebook processed (100+ chunks)
- [ ] Blog scraper fetching daily articles
- [ ] Telegram alerts now include AI reasoning from knowledge base

---

## Common Errors

**`chromadb not found`**
Run `pip install chromadb` then try again.

**`PDF has 0 chunks`**
Some PDFs are image-based (scanned) rather than text-based. Try a different PDF or use a text-based version.

**`Claude API AuthenticationError`**
Check your `CLAUDE_API_KEY` in `.env` — make sure there are no spaces and the key is complete.

**`Scraper returns 0 articles`**
RSS feeds occasionally change URLs. Check `core/scraper.py` and update any broken feed URLs.

---

## Next: [Week 3 — Decision Engine](week3_decision_engine.md)
