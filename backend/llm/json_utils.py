import json

def parse_json_safely(raw_text: str) -> dict:
    """
    Shared helper for every agent. LLMs sometimes wrap JSON in ```json fences
    even when told not to — strip those before parsing, and fail gracefully
    if parsing still breaks so one bad agent response doesn't crash the chain.
    """
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.replace("json\n", "", 1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "error": "Failed to parse LLM response as JSON",
            "raw_output": raw_text
        }