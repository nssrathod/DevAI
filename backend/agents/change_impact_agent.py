import json

from llm.gemini_client import ask_gemini
from llm.json_utils import parse_json_safely


def explain_impact(impact_report: dict) -> dict:
    """
    Uses Gemini ONLY to explain an already-computed impact report.
    It must not infer new impacted functions or exaggerate risk.
    """

    prompt = f"""
You are a software engineering change impact explanation assistant.

A deterministic graph algorithm has already computed the exact impact of a code change.

Treat the following report as FACT.
Do NOT add new impacted functions.
Do NOT question it.
Do NOT infer additional dependencies.

Impact report:

{json.dumps(impact_report, indent=2)}

Your ONLY job is to explain the result.

Risk guidelines:

- LOW:
  Documentation changes, comments, tests only,
  or isolated implementation changes with few downstream dependencies.

- MEDIUM:
  Changes to business logic or shared helpers with a moderate number
  of downstream callers.

- HIGH:
  Core infrastructure, APIs, storage engines,
  authentication, networking, or changes affecting many production
  components.

Important:
The number of impacted tests alone does NOT make risk HIGH.
Tests are validation, not production code.

Return ONLY valid JSON.

{{
  "summary": "...",
  "risk_level": "low | medium | high",
  "risk_reasoning": "...",
  "recommended_review_focus": [
      "...",
      "..."
  ]
}}
"""

    response = ask_gemini(prompt)
    return parse_json_safely(response)


def analyze_and_explain_impact(
    directly_changed_functions: list,
    project_id: str,
) -> dict:
    """
    Runs deterministic impact analysis and asks Gemini only for an explanation.
    """

    from analysis.impact_engine import analyze_impact

    impact_report = analyze_impact(
        directly_changed_functions,
        project_id,
    )

    explanation = explain_impact(impact_report)

    return {
        "directly_changed": impact_report["directly_changed"],
        "transitively_impacted": impact_report["transitively_impacted"],
        "affected_tests": impact_report["affected_tests"],
        "explanation": explanation,
    }