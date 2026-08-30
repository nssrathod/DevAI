import json
from llm.gemini_client import ask_gemini
from llm.json_utils import parse_json_safely

def design_apis(architecture: dict, database: dict) -> dict:
    prompt = f"""You are an API design agent in a software engineering platform.
You have received a system architecture and a database schema:


Architecture:
{json.dumps(architecture, indent=2)}

Database:
{json.dumps(database, indent=2)}

Based on these, produce a detailed, implementation-ready API specification for every endpoint
mentioned in the architecture. Respond with ONLY a valid JSON object — no markdown, no code
fences, no explanation text before or after. Use exactly this structure:

{{
  "endpoints": [
    {{
      "method": "string, e.g. POST",
      "path": "string, e.g. /api/v1/auth/login",
      "description": "string",
      "request_body": {{"field_name": "type and constraints, e.g. string, required, valid email format"}},
      "response_success": {{"status_code": "integer", "body": {{"field_name": "type description"}}}},
      "response_errors": [
        {{"status_code": "integer", "condition": "string describing when this occurs", "body": {{"field_name": "type description"}}}}
      ],
      "headers_required": ["string, e.g. Content-Type: application/json"]
    }}
  ],
  "auth_notes": "string describing how authentication/authorization applies across these endpoints",
  "design_notes": ["string, e.g. versioning strategy, pagination approach"]
}}"""

    raw_output = ask_gemini(prompt)
    return parse_json_safely(raw_output)