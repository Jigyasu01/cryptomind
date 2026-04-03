# claude_client.py -- CryptoMind Claude AI API Client
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import anthropic
from config import CLAUDE_API_KEY

# Create one client — reused for all calls
client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)

# ── BASIC ASK FUNCTION ──────────────────────
def ask_claude(prompt, system_prompt=None):
    """
    Send any question to Claude and get a text response back.
    system_prompt: optional instructions for how Claude should behave
    """
    try:
        message = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=system_prompt if system_prompt else "You are a helpful crypto trading assistant.",
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
    except Exception as e:
        print(f"Claude API error: {e}")
        return "Claude unavailable right now."

# ── TRADING ANALYSIS FUNCTION ───────────────
def analyse_with_context(coin, indicators, knowledge_context):
    """
    Asks Claude to analyse a coin using knowledge base context.
    """
    prompt = (
        f"Analyse this crypto setup for {coin}:\n\n"
        f"Technical Data:\n"
        f"- RSI: {indicators['rsi']} ({indicators['rsi_signal']})\n"
        f"- MACD: {indicators['macd_signal']}\n"
        f"- Trend: {indicators['trend']}\n\n"
        f"Relevant knowledge from my trading library:\n{knowledge_context}\n\n"
        "Give a confidence score 0-100, entry/stop/target suggestion, "
        "and 2-3 sentence plain English reasoning. Be concise."
    )
    system = "You are a crypto swing trading analyst. Be direct and specific."
    return ask_claude(prompt, system)

# ── TEST ────────────────────────────────────
if __name__ == "__main__":
    response = ask_claude("What does RSI below 35 mean in crypto swing trading? Answer in 2 sentences.")
    print("Claude says:")
    print(response)
