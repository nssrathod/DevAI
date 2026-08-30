from graph.neo4j_client import init_driver, close_driver
from analysis.graph_ingest import ingest_codebase
from analysis.parser import parse_file
from analysis.impact_engine import analyze_impact

init_driver()

print("=" * 60)
print("PARSER OUTPUT")
print("=" * 60)

print(parse_file("analysis/test_fixtures/sample.py"))

print("\n" + "=" * 60)
print("INGESTING")
print("=" * 60)

ingest_codebase("analysis/test_fixtures", "impact-test-1")

print("\n" + "=" * 60)
print("RUNNING IMPACT ANALYSIS")
print("=" * 60)

directly_changed = [
    {
        "function_id": "impact-test-1:function:sample.py:Calculator.helper",
        "qualified_name": "Calculator.helper",
        "file": "sample.py",
        "changed_lines": [9],
    }
]

result = analyze_impact(directly_changed, "impact-test-1")

print(result)

close_driver()