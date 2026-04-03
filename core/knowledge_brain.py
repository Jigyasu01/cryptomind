# knowledge_brain.py -- CryptoMind ChromaDB Knowledge Base Interface
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import chromadb
import os
from chromadb.utils import embedding_functions

# ── SETTINGS ─────────────────────────────────
DB_PATH = "./knowledge/chromadb"  # Where database files are stored
COLLECTION_NAME = "cryptomind_knowledge"

# ── SETUP EMBEDDING FUNCTION ─────────────────
# This converts text into numbers (vectors) for similarity search
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"  # Small, fast, good quality model
)

# ── CONNECT TO DATABASE ──────────────────────
def get_collection():
    """Opens or creates the ChromaDB collection"""
    os.makedirs(DB_PATH, exist_ok=True)
    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn
    )
    return collection

# ── ADD KNOWLEDGE ────────────────────────────
def add_knowledge(text, source, chunk_id):
    """
    Stores a chunk of text in the knowledge base.
    text: the actual content (paragraph from ebook or article)
    source: where it came from e.g. "Technical_Analysis_Ch3"
    chunk_id: unique ID e.g. "ta_ch3_001"
    """
    collection = get_collection()
    collection.add(
        documents=[text],
        metadatas=[{"source": source}],
        ids=[chunk_id]
    )

# ── SEARCH KNOWLEDGE ────────────────────────
def search_knowledge(query, n_results=3):
    """
    Finds the most relevant knowledge chunks for a query.
    query: what you are looking for e.g. "RSI oversold reversal"
    n_results: how many chunks to return (3 is a good default)
    """
    collection = get_collection()
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )
    if results["documents"][0]:
        chunks = results["documents"][0]
        sources = [m["source"] for m in results["metadatas"][0]]
        return "\n\n".join([
            f"[Source: {s}] {c}" for c, s in zip(chunks, sources)
        ])
    return "No relevant knowledge found."

# ── GET STATS ────────────────────────────────
def get_stats():
    """Returns how many knowledge chunks are stored"""
    collection = get_collection()
    count = collection.count()
    return f"Knowledge base contains {count} chunks"

# ── TEST ────────────────────────────────────
if __name__ == "__main__":
    print("Testing ChromaDB...")
    add_knowledge(
        text="RSI below 30 indicates extreme oversold conditions. This often precedes a reversal.",
        source="test_entry",
        chunk_id="test_001"
    )
    result = search_knowledge("oversold RSI reversal signal")
    print("Search result:")
    print(result)
    print(get_stats())
