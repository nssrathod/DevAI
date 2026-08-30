from graph.neo4j_client import init_driver, close_driver
from graph.reader import get_project_graph
from analysis.graph_ingest import ingest_codebase
import json

init_driver()

result = ingest_codebase(
    "analysis/test_fixtures/multi",
    "test-ingest-1"
)

print("Ingest summary:", result)

graph = get_project_graph("test-ingest-1")
print(json.dumps(graph, indent=2))

close_driver()