import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

_driver = None


def _get_required_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {key}. "
            f"Check that it is set in your .env file."
        )
    return value


def init_driver():
    """
    Creates the single Neo4j driver instance for the application.
    Must be called once, at application startup.
    """
    global _driver

    if _driver is not None:
        raise RuntimeError(
            "Neo4j driver already initialized. Call close_driver() first if you need to reinitialize."
        )

    uri = _get_required_env("NEO4J_URI")
    user = _get_required_env("NEO4J_USER")
    password = _get_required_env("NEO4J_PASSWORD")

    _driver = GraphDatabase.driver(uri, auth=(user, password))

    # Fail fast: confirm the connection actually works right now, at startup,
    # instead of discovering a bad password or unreachable server on the
    # first real request.
    _driver.verify_connectivity()

    return _driver


def get_driver():
    """
    Returns the already-initialized driver. writer.py and reader.py call this
    rather than creating their own driver -- one driver instance, reused
    across every request, is correct here: it manages its own internal
    connection pool, so creating a new one per request would be wasteful
    and would eventually exhaust connections.
    """
    if _driver is None:
        raise RuntimeError("Neo4j driver not initialized. Call init_driver() at application startup first.")
    return _driver


def close_driver():
    """
    Closes the driver's connection pool cleanly. Must be called once,
    at application shutdown.
    """
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None