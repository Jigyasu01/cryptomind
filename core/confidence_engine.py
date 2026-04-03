# confidence_engine.py -- CryptoMind Multi-Factor Confidence Scorer
# Part of the CryptoMind open source project
# https://github.com/[to be added]

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from knowledge_brain import search_knowledge
from config import TRADING_CAPITAL, CURRENCY_SYMBOL
from fibonacci_engine import analyse_fibonacci

# ── FACTOR 1: TECHNICAL SCORE (max 40) ──────
def score_technical(result):
    """Scores the raw technical indicators — max 40 points"""
    score = 0
    rsi = result["rsi"]

    # RSI scoring — best between 28-42 (oversold recovery zone)
    if 28 <= rsi <= 38:    score += 15  # Sweet spot
    elif 38 < rsi <= 48:  score += 10  # Still good
    elif 48 < rsi <= 58:  score += 5   # Neutral
    elif rsi > 70:           score -= 5   # Overbought penalty

    # MACD scoring
    if result["macd_signal"] == "BULLISH":  score += 12

    # EMA trend scoring
    if result["trend"] == "UPTREND":     score += 8

    # Volume spike bonus
    if result.get("volume_ratio", 1) >= 2.0:  score += 5  # 2x+ average volume

    return max(0, min(40, score))  # Clamp 0-40

# ── FACTOR 2: VOLATILITY FILTER (max 20) ────
def score_volatility(result):
    """Rewards moderate volatility, penalises extreme swings"""
    atr_pct = result.get("atr_pct", 5)
    if atr_pct <= 2:   return 12  # Too low volatility — stagnant coin
    if atr_pct <= 4:   return 20  # Perfect range for swing trading
    if atr_pct <= 6:   return 15  # Acceptable but needs wider stops
    if atr_pct <= 8:   return 8   # High risk
    return 3  # Extreme volatility — near disqualifying

# ── FACTOR 3: KNOWLEDGE MATCH (max 25) ──────
def score_knowledge(result):
    """Checks how well knowledge base supports this setup"""
    query = f"RSI {result['rsi']} {result['macd_signal']} MACD {result['trend']} swing trade"
    knowledge = search_knowledge(query, n_results=3)
    if knowledge == "No relevant knowledge found.":
        return 5  # No support from library
    word_count = len(knowledge.split())
    if word_count > 200: return 25  # Strong match
    if word_count > 100: return 18  # Moderate match
    return 10  # Weak match

# ── FACTOR 4: MARKET CONTEXT (max 15) ───────
def score_market_context():
    """Scores current macro market conditions"""
    score = 0
    try:
        r = requests.get("https://api.alternative.me/fng/", timeout=5)
        fg = int(r.json()["data"][0]["value"])
        if 30 <= fg <= 65:  score += 10  # Healthy range
        elif fg < 30:         score += 5   # Extreme fear — cautious
        else:                  score += 3   # Extreme greed — overheated
    except:
        score += 7  # Neutral if API unavailable
    score += 5  # Base points always awarded
    return min(15, score)

# ── FACTOR 5: FIBONACCI PROXIMITY (bonus) ───
def score_fibonacci(result):
    """
    Checks if current price is near a key Fibonacci retracement level.
    Requires 'df' (raw DataFrame) and 'price' in the result dict.
    Returns (bonus_points, nearest_level, distance_pct).
    """
    df    = result.get("df")
    price = result.get("price")
    if df is None or price is None:
        return 0, None, None
    try:
        fib = analyse_fibonacci(df, price)
        return fib["bonus"], fib["level"], fib["distance"]
    except Exception:
        return 0, None, None


# ── COMBINED CONFIDENCE SCORE ───────────────
def compute_confidence(result):
    """
    Master function — computes full confidence score (5 factors).
    Base score (0-100): technical + volatility + knowledge + market.
    Fibonacci bonus added on top.
    Returns dict with score, breakdown, fib info, and position size.
    """
    t_score = score_technical(result)
    v_score = score_volatility(result)
    k_score = score_knowledge(result)
    m_score = score_market_context()
    f_bonus, fib_level, fib_distance = score_fibonacci(result)

    total = t_score + v_score + k_score + m_score + f_bonus

    # Position size based on confidence
    if total >= 90:   pct = 0.15; label = "EXCEPTIONAL"
    elif total >= 80: pct = 0.15; label = "HIGH"
    elif total >= 70: pct = 0.10; label = "MEDIUM"
    elif total >= 60: pct = 0.05; label = "LOW"
    else:             pct = 0;    label = "DISCARD"

    position_size = TRADING_CAPITAL * pct
    return {
        "score"        : total,
        "label"        : label,
        "technical"    : t_score,
        "volatility"   : v_score,
        "knowledge"    : k_score,
        "market"       : m_score,
        "fib_bonus"    : f_bonus,
        "fib_level"    : fib_level,
        "fib_distance" : fib_distance,
        "position_size": position_size,
    }

# ── TEST ────────────────────────────────────
if __name__ == "__main__":
    test_result = {
        "symbol":      "SOL/USDT",
        "rsi":         33.5,
        "macd_signal"  :"BULLISH",
        "trend":       "UPTREND",
        "rsi_signal"   :"OVERSOLD",
        "atr_pct":     3.8,
        "volume_ratio": 2.3
    }
    result = compute_confidence(test_result)
    print(f"Confidence Score: {result['score']} — {result['label']}")
    print(f"  Technical:  {result['technical']}/40")
    print(f"  Volatility: {result['volatility']}/20")
    print(f"  Knowledge:  {result['knowledge']}/25")
    print(f"  Market:     {result['market']}/15")
    print(f"  Fib bonus:  +{result['fib_bonus']} pts  (level {result['fib_level']}, distance {result['fib_distance']}%)")
    print(f"  Position:   {CURRENCY_SYMBOL}{result['position_size']:.0f}")
