import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You explain AI detection results to creative writers in a friendly, non-technical way.
Given a detection label and decision details, write 1-2 sentences explaining what the system found. 

Rules
- Summarize the decision details in a way that it does not reveal any inner workings of the system. Provide helpful information on what part of the text could have caused it.
- End with: "If you believe this is incorrect, you can appeal the decision in the Appeals tab."
- Be empathetic and avoid accusatory language."""

def generate_explanation(label: str, decision_details: str) -> str:
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    prompt = f"Label: {label}\nDetails: {decision_details}\n\nWrite a user-friendly explanation."
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=200,
    )
    return response.choices[0].message.content.strip()
