from graph.neo4j_client import init_driver, close_driver
from analysis.graph_ingest import ingest_codebase

init_driver()

result = ingest_codebase(
    r"D:\tinydb\tinydb",
    "real-repo-test-1",
)

print(result)

close_driver()