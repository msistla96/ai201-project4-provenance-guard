import pytest
from unittest.mock import patch
import guardrail

LLM_AI = {"source": "LLM", "label": "Likely AI", "confidence_score": 0.85, "decision_details": "Polished."}
LLM_HUMAN = {"source": "LLM", "label": "Likely Human", "confidence_score": 0.15, "decision_details": "Natural."}
HEUR_AI = {"source": "stylometric", "confidence_score": 0.8, "decision_details": "Uniform.", "type_token_ratio": 0.3, "sentence_length_variance": 0.1, "punctuation_density": 0.1, "burstiness": 0.1}
HEUR_HUMAN = {"source": "stylometric", "confidence_score": 0.2, "decision_details": "Varied.", "type_token_ratio": 0.7, "sentence_length_variance": 0.8, "punctuation_density": 0.5, "burstiness": 0.7}

@patch("guardrail.heuristic_guardrail.classify", return_value=HEUR_AI)
@patch("guardrail.llm_guardrail.classify", return_value=LLM_AI)
def test_likely_ai_ensemble(mock_llm, mock_heur):
    result = guardrail.run("some text")
    assert result["transp_label"] == "Likely AI"
    assert result["ensemble_score"] >= 0.66

@patch("guardrail.heuristic_guardrail.classify", return_value=HEUR_HUMAN)
@patch("guardrail.llm_guardrail.classify", return_value=LLM_HUMAN)
def test_likely_human_ensemble(mock_llm, mock_heur):
    result = guardrail.run("some text")
    assert result["transp_label"] == "Likely Human"
    assert result["ensemble_score"] <= 0.33

def test_ensemble_label_boundaries():
    assert guardrail.ensemble_label(0.7) == "Likely AI"
    assert guardrail.ensemble_label(0.2) == "Likely Human"
    assert guardrail.ensemble_label(0.5) == "Uncertain"
