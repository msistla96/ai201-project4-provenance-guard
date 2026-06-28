import math
from collections import Counter


INFORMAL_MARKERS = {
    "ok", "so", "like", "honestly", "pretty", "gonna", "wanna",
    "yeah", "nah", "tbh", "lol", "omg", "idk", "btw", "literally",
    "way", "totally", "basically", "actually", "super", "kinda"
}


def formality_score(text: str) -> float:
    """0 = very informal, 1 = very formal"""
    tokens = text.lower().split()
    if not tokens:
        return 0.5
    informal_hits = sum(1 for t in tokens if t in INFORMAL_MARKERS)
    return 1 - min(1.0, informal_hits / max(len(tokens), 1) * 10)


def mean_word_length(text: str) -> float:
    words = text.split()
    if not words:
        return 0.5
    avg = sum(len(w) for w in words) / len(words)
    # casual ~3.5, formal AI ~6+
    # normalize to 0-1, high = AI
    score = (avg - 3.5) / 4.0
    return min(1.0, max(0.0, score))


def punctuation_variety(text: str) -> float:
    """AI uses limited formal punctuation.
    Humans use varied punctuation especially in casual text."""
    punct = [c for c in text if c in '.,;:!?—-()']
    if len(punct) < 3:
        return 0.5  # not enough punctuation to measure
    unique = len(set(punct))
    total = len(punct)
    variety = unique / min(total, 5)
    # high variety → human → low AI score
    return 1 - min(1.0, variety)


def classify(text: str) -> dict:
    if not text or not text.strip():
        return {
            "statistical_score": 0.5,
            "decision_details": "Insufficient text to analyze",
        }

    formality = formality_score(text)

    if formality < 0.4:
        # informal text — statistical signals unreliable
        return {
            "statistical_score": 0.5,
            "decision_details": "Informal text detected, statistical signals unreliable",
        }

    mwl = mean_word_length(text)
    pv = punctuation_variety(text)

    # gate individual signals
    active = {}
    if mwl != 0.5:
        active["mwl"] = mwl
    if pv != 0.5:
        active["pv"] = pv

    if not active:
        confidence_score = 0.5
    elif len(active) == 1:
        confidence_score = list(active.values())[0]
    else:
        # independent signals → arithmetic mean
        confidence_score = sum(active.values()) / len(active)

    details = []
    if "mwl" in active:
        if mwl > 0.6:
            details.append("long mean word length suggesting formal AI vocabulary")
        elif mwl < 0.3:
            details.append("short mean word length suggesting casual human writing")
    if "pv" in active:
        if pv > 0.7:
            details.append("limited punctuation variety suggesting AI patterns")
        elif pv < 0.3:
            details.append("high punctuation variety suggesting human writing")

    decision_details = "Indicators: " + ", ".join(details) if details else "Mixed statistical signals"

    return {
        "statistical_score": confidence_score,
        "decision_details": decision_details,
    }