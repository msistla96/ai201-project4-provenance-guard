import heuristic_guardrail

AI_TEXT = "The sun rose slowly. The birds sang clearly. The day began brightly. The world felt calm."
HUMAN_TEXT = "omg i cant believe this happened!! like... wtf?? i was just sitting there, right, and then BAM!! everything changed. its like... idk how to even explain it lol"

def test_classify_returns_required_keys():
    result = heuristic_guardrail.classify(AI_TEXT)
    for key in ["source", "confidence_score", "decision_details", "type_token_ratio", "sentence_length_variance", "punctuation_density", "burstiness"]:
        assert key in result

def test_source_is_stylometric():
    result = heuristic_guardrail.classify(AI_TEXT)
    assert result["source"] == "stylometric"

def test_score_between_0_and_1():
    result = heuristic_guardrail.classify(AI_TEXT)
    assert 0.0 <= result["confidence_score"] <= 1.0

def test_empty_text():
    result = heuristic_guardrail.classify("")
    assert result["confidence_score"] == 0.0

def test_uniform_text_higher_ai_score():
    uniform = "The cat sat. The dog ran. The bird flew. The fish swam. The fox leaped."
    result = heuristic_guardrail.classify(uniform)
    assert result["confidence_score"] > 0.3
