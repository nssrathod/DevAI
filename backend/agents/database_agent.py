import json
from llm.gemini_client import ask_gemini
from llm.json_utils import parse_json_safely

def design_database(requirements: dict, architecture: dict) -> dict:
    prompt = f"""You are a database design agent in a software engineering platform.
You have received structured requirements and a proposed system architecture:

Requirements:
{json.dumps(requirements, indent=2)}

Architecture:
{json.dumps(architecture, indent=2)}

Based on these, design the database schema. Respond with ONLY a valid JSON object —
no markdown, no code fences, no explanation text before or after. Use exactly this structure:

{{
  "entities": [
    {{
      "name": "string, e.g. User",
      "fields": [
        {{"name": "string", "type": "string", "constraints": "string, e.g. UNIQUE NOT NULL"}}
      ]
    }}
  ],
  "relationships": [
    {{
      "from_entity": "string",
      "to_entity": "string",
      "type": "string, e.g. ONE_TO_MANY",
      "description": "string explaining the relationship"
    }}
  ],
  "indexes": ["string describing recommended indexes and why"],
  "design_notes": ["string, e.g. normalization decisions, tradeoffs"]
}}"""

    raw_output = ask_gemini(prompt)
    return parse_json_safely(raw_output)