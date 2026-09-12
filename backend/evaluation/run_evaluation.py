"""
DevAI Evaluation Harness — Milestone 4

Reads frozen ground-truth scenarios, runs the deterministic pipeline
(diff parsing + graph traversal) against each, and computes precision/
recall/F1 against hand-labeled expected_impacted.

Ground truth is read-only. This script never writes to, infers, or
modifies any scenario JSON file.

No LLM calls are made -- analyze_impact() is called directly, not the
LLM-wrapped analyze_and_explain_impact(), since the explanation layer
is irrelevant to accuracy measurement and would cost quota for nothing.
"""

import sys
import json
from pathlib import Path

# Make backend/ importable regardless of the current working directory.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from graph.neo4j_client import init_driver, close_driver
from analysis.diff_parser import map_diff_to_functions
from analysis.impact_engine import analyze_impact

EVAL_ROOT = Path(__file__).resolve().parent
SCENARIOS_DIR = EVAL_ROOT / "scenarios"
DIFFS_DIR = EVAL_ROOT / "diffs"
RESULTS_DIR = EVAL_ROOT / "results"


def to_key_set(entries: list) -> set:
    """
    Converts a list of {"file": ..., "qualified_name": ...} dicts into a
    set of (file, qualified_name) tuples -- the only correct comparison
    key. function_id is never used here: it embeds project_id, which
    differs per scenario and never appears in hand-written ground truth,
    so comparing on it would always yield zero matches.
    """
    return {(e["file"], e["qualified_name"]) for e in entries}


def compute_prf(expected: set, predicted: set) -> dict:
    tp = len(expected & predicted)
    fp = len(predicted - expected)
    fn = len(expected - predicted)

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0 else 0.0
    )

    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positives": sorted(predicted - expected),
        "false_negatives": sorted(expected - predicted),
    }


def run_scenario(scenario: dict) -> dict:
    scenario_id = scenario["scenario_id"]
    project_id = scenario["project_id"]
    diff_path = DIFFS_DIR / scenario["diff_file"]
    strip_prefix = scenario.get("strip_prefix", "")

    diff_text = diff_path.read_text(encoding="utf-8")

    directly_changed = map_diff_to_functions(
        diff_text, project_id, strip_prefix=strip_prefix
    )
    impact_report = analyze_impact(directly_changed, project_id)

    predicted_direct = to_key_set(directly_changed)
    predicted_impacted = to_key_set(impact_report["transitively_impacted"])

    expected_direct = to_key_set(scenario["expected_direct"])
    expected_impacted = to_key_set(scenario["expected_impacted"])

    return {
        "scenario_id": scenario_id,
        "commit": scenario.get("commit"),
        # Headline metric: transitive impact detection -- this is what
        # the dissertation's core claim is about.
        "impact_analysis": compute_prf(expected_impacted, predicted_impacted),
        # Sanity check, reported separately: this measures diff_parser.py's
        # correctness, not graph traversal, and is not part of the
        # headline impact-analysis result.
        "direct_change_detection": compute_prf(expected_direct, predicted_direct),
    }


def pool_results(scenario_results: list, key: str) -> dict:
    total_tp = sum(r[key]["tp"] for r in scenario_results)
    total_fp = sum(r[key]["fp"] for r in scenario_results)
    total_fn = sum(r[key]["fn"] for r in scenario_results)

    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else (1.0 if total_fn == 0 else 0.0)
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 1.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0 else 0.0
    )

    return {
        "tp": total_tp, "fp": total_fp, "fn": total_fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def main():
    scenario_files = sorted(SCENARIOS_DIR.glob("scenario_*.json"))
    if not scenario_files:
        print(f"No scenario files found in {SCENARIOS_DIR}")
        return

    init_driver()
    try:
        scenario_results = []
        for path in scenario_files:
            scenario = json.loads(path.read_text(encoding="utf-8-sig"))
            result = run_scenario(scenario)
            scenario_results.append(result)

            ia = result["impact_analysis"]
            print(
                f"[{result['scenario_id']}] impact P={ia['precision']:.2f} "
                f"R={ia['recall']:.2f} F1={ia['f1']:.2f} "
                f"(TP={ia['tp']} FP={ia['fp']} FN={ia['fn']})"
            )
    finally:
        close_driver()

    pooled_impact = pool_results(scenario_results, "impact_analysis")
    pooled_direct = pool_results(scenario_results, "direct_change_detection")

    print(
        f"\nPooled impact analysis: P={pooled_impact['precision']:.2f} "
        f"R={pooled_impact['recall']:.2f} F1={pooled_impact['f1']:.2f} "
        f"(TP={pooled_impact['tp']} FP={pooled_impact['fp']} FN={pooled_impact['fn']})"
    )

    output = {
        "scenarios": scenario_results,
        "pooled": {
            "impact_analysis": pooled_impact,
            "direct_change_detection": pooled_direct,
        },
    }

    RESULTS_DIR.mkdir(exist_ok=True)
    results_path = RESULTS_DIR / "results.json"
    results_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"\nWritten to {results_path}")


if __name__ == "__main__":
    main()