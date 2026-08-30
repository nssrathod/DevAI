from graph.neo4j_client import get_driver

def get_functions_in_file(project_id: str, file_path: str) -> list:
    """
    Returns Function nodes defined in a specific file, including their
    line ranges.
    """
    driver = get_driver()
    with driver.session() as session:
        result = session.run(
            """
            MATCH (f:Function {
                project_id: $project_id,
                file: $file_path
            })
            RETURN f
            """,
            project_id=project_id,
            file_path=file_path,
        )
        return [dict(record["f"]) for record in result]


def get_project_graph(project_id: str) -> dict:
    """
    Returns every node and relationship belonging to a single project, as
    JSON-serializable dicts.

    Scoped by project_id specifically (not "return everything in the
    database") because the graph will eventually hold multiple projects --
    both multiple /develop runs, and later, ingested existing codebases from
    the Static Analysis Engine. Without this scoping, this function would
    return an ever-growing, unfiltered dump of the entire graph.
    """
    driver = get_driver()

    with driver.session() as session:
        nodes_result = session.run(
            "MATCH (n {project_id: $project_id}) RETURN n",
            project_id=project_id,
        )
        nodes = [dict(record["n"]) | {"labels": list(record["n"].labels)} for record in nodes_result]

        # The Project node itself doesn't have a project_id property (it IS
        # the project), so it has to be fetched separately by id instead.
        project_result = session.run(
            "MATCH (p:Project {id: $project_id}) RETURN p",
            project_id=project_id,
        )
        project_record = project_result.single()
        if project_record:
            project_node = dict(project_record["p"]) | {"labels": list(project_record["p"].labels)}
            nodes.insert(0, project_node)

        relationships_result = session.run(
    """
    MATCH (a)-[r]->(b)
    WHERE a.project_id = $project_id OR a.id = $project_id
    RETURN a.id AS from_id,
           type(r) AS rel_type,
           b.id AS to_id,
           properties(r) AS properties
    """,
    project_id=project_id,
)
        relationships = [dict(record) for record in relationships_result]

    return {
        "project_id": project_id,
        "nodes": nodes,
        "relationships": relationships,
    }