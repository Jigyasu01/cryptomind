# pdf_processor.py -- CryptoMind PDF to Knowledge Base Ingestion Pipeline
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fitz  # This is PyMuPDF — imported as fitz
from knowledge_brain import add_knowledge, get_stats

# ── SETTINGS ─────────────────────────────────
CHUNK_SIZE = 500   # Words per chunk
CHUNK_OVERLAP = 50    # Words of overlap between chunks

# ── EXTRACT TEXT FROM PDF ────────────────────
def extract_text_from_pdf(pdf_path):
    """Reads all text from a PDF file page by page"""
    doc = fitz.open(pdf_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text() + "\n"
    doc.close()
    return full_text

# ── SPLIT INTO CHUNKS ────────────────────────
def split_into_chunks(text, chunk_size, overlap):
    """
    Splits long text into overlapping chunks.
    Overlap ensures important info is not cut off at chunk boundaries.
    """
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if len(chunk.strip()) > 100:  # Skip tiny chunks
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

# ── PROCESS AND STORE PDF ────────────────────
def process_pdf(pdf_path, source_name):
    """
    Full pipeline: read PDF → split → store in ChromaDB
    pdf_path: path to your PDF e.g. "knowledge/my_trading_book.pdf"
    source_name: short name e.g. "trading_book"
    """
    print(f"Processing: {pdf_path}")
    text = extract_text_from_pdf(pdf_path)
    chunks = split_into_chunks(text, CHUNK_SIZE, CHUNK_OVERLAP)
    print(f"Found {len(chunks)} chunks to store...")
    stored = 0
    for i, chunk in enumerate(chunks):
        chunk_id = f"{source_name}_{i:04d}"
        try:
            add_knowledge(chunk, source_name, chunk_id)
            stored += 1
        except Exception as e:
            print(f"Skipped chunk {i}: {e}")
    print(f"Done! Stored {stored}/{len(chunks)} chunks.")
    print(get_stats())

# ── RUN ─────────────────────────────────────
if __name__ == "__main__":
    # Change the filename below to match your PDF
    process_pdf(
        pdf_path="knowledge/bitcoin_whitepaper.pdf",
        source_name="bitcoin_whitepaper"
    )
