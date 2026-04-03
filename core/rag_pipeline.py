# rag_pipeline.py -- CryptoMind RAG Engine
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from knowledge_brain import search_knowledge
from claude_client import ask_claude

# ── CORE RAG FUNCTION ───────────────────────
def ask_with_knowledge(question, context_query=None):
    """
    Answers a question using your knowledge base as context.
    question: what you want Claude to answer
    context_query: what to search in ChromaDB (defaults to question)
    """
    search_q = context_query if context_query else question
    knowledge = search_knowledge(search_q, n_results=3)
    prompt = (
        "Here are relevant passages from my trading library:\n\n"
        f"{knowledge}\n\n"
        "Based on the above knowledge, answer this question:\n"
        f"{question}\n\n"
        "Be specific and practical. Max 3 sentences."
    )
    system = "You are a crypto trading analyst. Use the provided knowledge passages to answer."
    return ask_claude(prompt, system)

# ── TRADE SETUP ANALYSIS ────────────────────
def analyse_trade_setup(coin, rsi, macd_signal, trend):
    """
    Full trade analysis using knowledge base.
    Used by main.py to enrich Telegram alerts with AI reasoning.
    """
    context_query = f"RSI {rsi} {macd_signal} MACD crypto swing trade setup"
    question = (
        f"For {coin}: RSI is {rsi}, MACD is {macd_signal}, trend is {trend}. "
        "Should a swing trader consider this setup? "
        "Give a confidence level (Low/Medium/High) and a one-line reason."
    )
    return ask_with_knowledge(question, context_query)

# ── TEST ────────────────────────────────────
if __name__ == "__main__":
    print("Testing RAG pipeline...")
    print("\nQ: What does an RSI below 35 suggest for swing trading?")
    print("\nA:")
    answer = ask_with_knowledge("What does RSI below 35 suggest for swing trading?")
    print(answer)
    print("\n--- Trade Setup Test ---")
    result = analyse_trade_setup("SOL/USDT", 33.5, "BULLISH", "UPTREND")
    print(result)
