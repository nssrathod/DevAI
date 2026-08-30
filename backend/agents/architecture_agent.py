import json
from llm.gemini_client import ask_gemini
from llm.json_utils import parse_json_safely

def design_architecture(requirements: dict) -> dict:
    prompt = f"""You are a system architecture agent in a software engineering platform.
You have received the following structured requirements from a requirement analysis agent:

{json.dumps(requirements, indent=2)}

Based on these requirements, propose a system architecture. Respond with ONLY a valid JSON
object — no markdown, no code fences, no explanation text before or after. Use exactly this structure:

{{
  "components": ["string describing each major component/service", ...],
  "apis": ["string describing each API endpoint needed, with method and purpose", ...],
  "data_flow": "string describing how a request flows through the components",
  "tech_stack_suggestions": ["string", ...],
  "risks_or_tradeoffs": ["string", ...]
}}"""

    raw_output = ask_gemini(prompt)
    return parse_json_safely(raw_output)


