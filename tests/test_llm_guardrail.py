import pytest
from unittest.mock import patch, MagicMock
import llm_guardrail

def make_mock_response(label, details):
    import json
    mock_resp = MagicMock()
    mock_resp.choices[0].message.content = json.dumps({"label": label, "decision_details": details})
    return mock_resp

@patch("llm_guardrail.Groq")
def test_classify_likely_ai(mock_groq):
    mock_groq.return_value.chat.completions.create.return_value = make_mock_response("Likely AI", "Polished and uniform.")
    result = llm_guardrail.classify("Some text")
    assert result["label"] == "Likely AI"
    assert result["confidence_score"] == 0.85
    assert result["source"] == "LLM"

@patch("llm_guardrail.Groq")
def test_classify_likely_human(mock_groq):
    mock_groq.return_value.chat.completions.create.return_value = make_mock_response("Likely Human", "Unique voice.")
    result = llm_guardrail.classify("Some text")
    assert result["label"] == "Likely Human"
    assert result["confidence_score"] == 0.15

@patch("llm_guardrail.Groq")
def test_classify_cant_tell(mock_groq):
    mock_groq.return_value.chat.completions.create.return_value = make_mock_response("Can't tell", "Mixed signals.")
    result = llm_guardrail.classify("Some text")
    assert result["label"] == "Can't tell"
    assert result["confidence_score"] == 0.5
