import json
from llm.gemini_client import ask_gemini

def analyze_requirements(user_request: str) -> dict:
    prompt = f"""You are a requirement analysis agent in a software engineering platform.
A developer has submitted this request:

"{user_request}"

Analyze it and respond with ONLY a valid JSON object — no markdown, no code fences,
no explanation text before or after. Use exactly this structure:

{{
  "functional_requirements": ["string", "string", ...],
  "non_functional_requirements": ["string", "string", ...],
  "ambiguities": ["string", "string", ...],
  "assumptions": ["string", "string", ...]
}}"""

    raw_output = ask_gemini(prompt)
    return parse_json_safely(raw_output)


from llm.json_utils import parse_json_safely