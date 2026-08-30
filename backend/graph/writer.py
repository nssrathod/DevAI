from graph.neo4j_client import get_driver


def write_node(label: str, node_id: str, properties: dict) -> None:
    """
    Creates or updates a node, keyed on its id.

    Uses MERGE, not CREATE. This is the single most important correctness
    decision in this file: MERGE means running the same write twice (e.g. a
    retried request, or you re-running /develop while testing) updates the
    existing node instead of creating a duplicate. CREATE would duplicate
    every node on every re-run -- you'd have five copies of the same
    Requirement by your third test and not notice until a query returned
    nonsense.

    node_id must be deterministic and stable for the thing it represents
    (e.g. f"{project_id}:requirement:{index}"), not a random UUID generated
    fresh on every call -- a random ID defeats MERGE entirely, since every
    call would look like a new node to merge on.
    """
    all_properties = {**properties, "id": node_id}

    driver = get_driver()
    with driver.session() as session:
        session.run(
            f"MERGE (n:{label} {{id: $id}}) SET n += $properties",
            id=node_id,
            properties=all_properties,
        )


def write_relationship(
    from_id: str,
    to_id: str,
    rel_type: str,
    properties: dict = None,
) -> None:
    """
    Creates or updates a relationship between two already-existing nodes,
    matched by id. Also uses MERGE for the same idempotency reason as
    write_node.

    Does not create the nodes themselves -- both from_id and to_id are
    expected to already exist (written via write_node first). This keeps
    the function's responsibility narrow: write_node creates nodes,
    write_relationship connects them. Mixing the two into one function
    would make it unclear what a given call actually does.
    """
    if properties is None:
        properties = {}

    driver = get_driver()
    with driver.session() as session:
        session.run(
            f"""
            MATCH (a {{id: $from_id}}), (b {{id: $to_id}})
            MERGE (a)-[r:{rel_type}]->(b)
            SET r += $properties
            """,
            from_id=from_id,
            to_id=to_id,
            properties=properties,
        )