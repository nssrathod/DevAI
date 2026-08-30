from graph.neo4j_client import get_driver


def get_impacted_functions(function_ids: list, project_id: str, max_hops: int = 3) -> list:
    """
    Given directly changed function IDs, traverse backwards through CALLS
    relationships to find every function that depends on them.
    """
    if not function_ids:
        return []

    driver = get_driver()

    with driver.session() as session:
        result = session.run(
            f"""
            MATCH (changed:Function {{project_id: $project_id}})
            WHERE changed.id IN $function_ids

            MATCH (caller:Function {{project_id: $project_id}})
                  -[:CALLS*1..{max_hops}]->
                  (changed)

            RETURN DISTINCT
                caller.id AS function_id,
                caller.qualified_name AS qualified_name,
                caller.file AS file
            """,
            project_id=project_id,
            function_ids=function_ids,
        )

        return [dict(record) for record in result]


def get_affected_tests(function_ids: list, project_id: str) -> list:
    """
    Placeholder for future graph-aware test selection.
    """
    return []


def analyze_impact(directly_changed_functions: list, project_id: str) -> dict:
    """
    High-level impact analysis entry point.
    """
    function_ids = [
        func["function_id"]
        for func in directly_changed_functions
    ]

    impacted = get_impacted_functions(function_ids, project_id)
    affected_tests = get_affected_tests(function_ids, project_id)

    return {
        "directly_changed": directly_changed_functions,
        "transitively_impacted": impacted,
        "affected_tests": affected_tests,
    }