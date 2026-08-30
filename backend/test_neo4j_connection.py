import json

from graph.neo4j_client import init_driver, close_driver
from graph.writer import write_node, write_relationship
from graph.reader import get_project_graph
from graph.schema import PROJECT, REQUIREMENT, HAS_REQUIREMENT

init_driver()

# Create / update Project node
write_node(
    PROJECT,
    "test-project-1",
    {
        "name": "Test Project",
        "source": "generated"
    }
)

# Create / update Requirement node
write_node(
    REQUIREMENT,
    "test-project-1:requirement:0",
    {
        "text": "User can log in",
        "type": "functional",
        "project_id": "test-project-1"
    }
)

# Create relationship
write_relationship(
    "test-project-1",
    "test-project-1:requirement:0",
    HAS_REQUIREMENT
)

print("Graph write successful!")

# Read the graph back
result = get_project_graph("test-project-1")

print(json.dumps(result, indent=2))

close_driver()