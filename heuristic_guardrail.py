import re
import math
import statistics

INFORMAL_MARKERS = {
    "ok", "so", "like", "honestly", "pretty", "gonna", "wanna",
    "yeah", "nah", "tbh", "lol", "omg", "idk", "btw", "literally",
    "way", "totally", "basically", "actually", "super", "kinda"
}

def formality_score(text: str) -> float:
    """0 = very informal, 1 = very formal"""
    tokens = re.sub(r'[^\w\s]', '', text.lower()).split()
    if not tokens:
        return 0.5
    informal_hits = sum(1 for t in tokens if t in INFORMAL_MARKERS)
    return 1 - min(1.0, informal_hits / max(len(tokens), 1) * 10)

def burstiness(text: str) -> float:
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if len(sentences) < 2:
        return 0.0
    lengths = [len(s.split()) for s in sentences]
    mean = statistics.mean(lengths)
    std = statistics.stdev(lengths) if len(lengths) > 1 else 0
    if mean == 0:
        return 0.0
    cv = std / mean
    return min(1.0, cv)

def sentence_length_skewness(text: str) -> float:
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    if len(sentences) < 3:
        return 0.5  # abstain — not enough sentences
    lengths = [len(s.split()) for s in sentences]
    mean = statistics.mean(lengths)
    std = statistics.stdev(lengths)
    if std == 0:
        return 1.0  # perfectly uniform → AI
    skew = sum((l - mean) ** 3 for l in lengths) / (len(lengths) * std ** 3)
    # low skew → high AI score
    return min(1.0, 1 / (1 + abs(skew)))

def classify(text: str) -> dict:
    formality = formality_score(text)
    burst = burstiness(text)
    skew = sentence_length_skewness(text)

    ai_burst = 1 - burst
    ai_skew = skew

    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    enough_sentences = len(sentences) >= 3

    if formality < 0.4:
        # informal text — no reliable stylometric signal
        confidence_score = 0.5  # abstain, let LLM and statistical decide
        details = ["informal text detected, stylometric signals unreliable"]
    else:
        if enough_sentences:
            confidence_score = math.sqrt(ai_burst * ai_skew)
        else:
            confidence_score = ai_burst

    details = []
    if burst < 0.2:
        details.append("low sentence burstiness")
    if skew < 0.3 and enough_sentences:
        details.append("symmetric sentence length distribution")

    decision_details = "Indicators: " + ", ".join(details) if details else "Mixed stylometric signals"

    return {
        "stylometric_score": confidence_score,
        "decision_details": decision_details,
    }