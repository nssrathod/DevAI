import uuid
from agents.requirement_agent import analyze_requirements
from agents.architecture_agent import design_architecture
from agents.database_agent import design_database
from agents.api_design_agent import design_apis
from llm.context_store import ContextStore
from graph.writer import write_node, write_relationship
from graph.schema import (
    PROJECT, REQUIREMENT, COMPONENT, ENTITY, FIELD, ENDPOINT,
    HAS_REQUIREMENT, HAS_COMPONENT, HAS_ENTITY, HAS_ENDPOINT,
    IMPLEMENTS, EXPOSES, PERSISTS_TO, HAS_FIELD, RELATES_TO,
)


class PipelineError(Exception):
    """Raised when an agent returns a malformed/error response. Halts the
    pipeline before any further agent calls or graph writes happen for
    that run."""
    pass


def _check_for_error(agent_output: dict, stage_name: str) -> None:
    if "error" in agent_output:
        raise PipelineError(
            f"{stage_name} agent failed: {agent_output.get('error')}. "
            f"Raw output: {agent_output.get('raw_output')}"
        )


def _persist_requirements(project_id: str, requirements: dict) -> None:
    for i, text in enumerate(requirements.get("functional_requirements", [])):
        req_id = f"{project_id}:requirement:functional:{i}"
        write_node(REQUIREMENT, req_id, {
            "text": text, "type": "functional", "project_id": project_id,
        })
        write_relationship(project_id, req_id, HAS_REQUIREMENT)

    for i, text in enumerate(requirements.get("non_functional_requirements", [])):
        req_id = f"{project_id}:requirement:non_functional:{i}"
        write_node(REQUIREMENT, req_id, {
            "text": text, "type": "non_functional", "project_id": project_id,
        })
        write_relationship(project_id, req_id, HAS_REQUIREMENT)


def _persist_architecture(project_id: str, architecture: dict, requirements: dict) -> None:
    functional_reqs = requirements.get("functional_requirements", [])

    for i, component_desc in enumerate(architecture.get("components", [])):
        comp_id = f"{project_id}:component:{i}"
        write_node(COMPONENT, comp_id, {
            "description": component_desc,
            "risks": architecture.get("risks_or_tradeoffs", []),
            "project_id": project_id,
        })
        write_relationship(project_id, comp_id, HAS_COMPONENT)

        # KNOWN LIMITATION: the Architecture Agent's output doesn't state
        # which requirement each component maps to individually, so every
        # component is linked to every functional requirement here. Worth
        # noting as a limitation in your report rather than treating this
        # as a precise mapping.
        for j in range(len(functional_reqs)):
            req_id = f"{project_id}:requirement:functional:{j}"
            write_relationship(comp_id, req_id, IMPLEMENTS)


def _persist_database(project_id: str, database: dict) -> None:
    for entity in database.get("entities", []):
        entity_id = f"{project_id}:entity:{entity['name']}"
        write_node(ENTITY, entity_id, {
            "name": entity["name"],
            "design_notes": database.get("design_notes", []),
            "project_id": project_id,
        })
        write_relationship(project_id, entity_id, HAS_ENTITY)

        for field in entity.get("fields", []):
            field_id = f"{project_id}:entity:{entity['name']}:field:{field['name']}"
            write_node(FIELD, field_id, {
                "name": field["name"],
                "type": field.get("type", ""),
                "constraints": field.get("constraints", ""),
                "project_id": project_id,
            })
            write_relationship(entity_id, field_id, HAS_FIELD)

    for rel in database.get("relationships", []):
        from_entity_id = f"{project_id}:entity:{rel['from_entity']}"
        to_entity_id = f"{project_id}:entity:{rel['to_entity']}"
        write_relationship(from_entity_id, to_entity_id, RELATES_TO, {
            "type": rel.get("type", ""),
            "description": rel.get("description", ""),
        })


def _persist_apis(project_id: str, apis: dict, database: dict) -> None:
    entity_names = {entity["name"] for entity in database.get("entities", [])}

    for i, endpoint in enumerate(apis.get("endpoints", [])):
        endpoint_id = f"{project_id}:endpoint:{i}"
        write_node(ENDPOINT, endpoint_id, {
            "method": endpoint.get("method", ""),
            "path": endpoint.get("path", ""),
            "description": endpoint.get("description", ""),
            "auth_notes": apis.get("auth_notes", ""),
            "project_id": project_id,
        })
        write_relationship(project_id, endpoint_id, HAS_ENDPOINT)

        # KNOWN LIMITATION: same category of gap as above -- linking by
        # substring match of entity name in the endpoint description is a
        # heuristic, not a guarantee, since the API Agent doesn't explicitly
        # state which entity an endpoint persists to.
        description = endpoint.get("description", "").lower()
        for entity_name in entity_names:
            if entity_name.lower() in description:
                entity_id = f"{project_id}:entity:{entity_name}"
                write_relationship(endpoint_id, entity_id, PERSISTS_TO)


def handle_development_request(user_request: str) -> dict:
    store = ContextStore()
    project_id = str(uuid.uuid4())

    write_node(PROJECT, project_id, {
        "name": user_request[:100],
        "source": "generated",
    })

    requirements = analyze_requirements(user_request)
    _check_for_error(requirements, "Requirement")
    store.set("requirements", requirements)
    _persist_requirements(project_id, requirements)

    architecture = design_architecture(requirements)
    _check_for_error(architecture, "Architecture")
    store.set("architecture", architecture)
    _persist_architecture(project_id, architecture, requirements)

    database = design_database(requirements, architecture)
    _check_for_error(database, "Database")
    store.set("database", database)
    _persist_database(project_id, database)

    apis = design_apis(architecture, database)
    _check_for_error(apis, "API Design")
    store.set("apis", apis)
    _persist_apis(project_id, apis, database)

    return {
        "project_id": project_id,
        "requirements": requirements,
        "architecture": architecture,
        "database": database,
        "apis": apis,
    }