import llm_guardrail
import heuristic_guardrail
import statistical_guardrail
from collections import Counter


def score_to_label(score: float) -> str:
    if score >= 0.70:
        return "Likely AI"
    elif score <= 0.30:
        return "Likely Human"
    else:
        return "Uncertain"


def ensemble_label_and_score(llm_score, stylometric_score, statistical_score, text):
    scores = {
        "llm":         llm_score,
        "stylometric": stylometric_score,
        "statistical": statistical_score,
    }

    words = text.split()

    if len(words) <= 60:
        vote_list = [
            ("llm",         score_to_label(llm_score)),
            ("llm",         score_to_label(llm_score)),  # LLM votes twice
            ("stylometric", score_to_label(stylometric_score)),
        ]
        active_scores = {"llm": llm_score, "stylometric": stylometric_score}
    else:
        vote_list = [
            ("llm",         score_to_label(llm_score)),
            ("stylometric", score_to_label(stylometric_score)),
            ("statistical", score_to_label(statistical_score)),
        ]
        active_scores = scores

    # uncertain votes abstain — don't count them
    active_votes = [(k, v) for k, v in vote_list if v != "Uncertain"]

    if not active_votes:
        # all abstained
        return "Uncertain", 0.5

    tally = Counter(label for _, label in active_votes)
    most_common_label, most_common_count = tally.most_common(1)[0]
    total_active = sum(tally.values())

    if most_common_count > total_active / 2:
        # majority among active voters
        winning_keys = {k for k, v in active_votes if v == most_common_label}
        winning_scores = {k: active_scores[k] for k in winning_keys}
        final_score = sum(winning_scores.values()) / len(winning_scores)
        final_label = most_common_label
    else:
        # split among active voters
        final_score = math.exp(
            sum(math.log(max(s, 1e-6)) for s in active_scores.values()) / len(active_scores)
        )
        final_label = "Uncertain"

    return final_label, final_score
    
def run_and_score(text: str) -> dict:
    llm_result         = llm_guardrail.classify(text)
    heuristic_result   = heuristic_guardrail.classify(text)
    statistical_result = statistical_guardrail.classify(text)

    llm_score          = llm_result["llm_score"]
    stylometric_score  = heuristic_result["stylometric_score"]
    statistical_score  = statistical_result["statistical_score"]

    transp_label, ensemble_score = ensemble_label_and_score(
        llm_score, stylometric_score, statistical_score, text
    )

    combined_details = (
        f"LLM: {llm_result['decision_details']} | "
        f"Heuristic: {heuristic_result['decision_details']} | "
        f"Statistical: {statistical_result['decision_details']}"
    )

    return {
        "llm_score":        llm_score,
        "stylometric_score": stylometric_score,
        "statistical_score": statistical_score,
        "confidence_score": ensemble_score,
        "transp_label":     transp_label,
        "decision_details": combined_details,
    }