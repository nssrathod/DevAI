from pathlib import Path

from analysis.parser import parse_file
from graph.writer import write_node, write_relationship
from graph.schema import (
    FILE,
    CLASS,
    FUNCTION,
    DEFINES,
    CALLS,
    IMPORTS,
)

EXCLUDED_DIRS = {
    "venv",
    "__pycache__",
    ".git",
    "node_modules",
    ".pytest_cache",
}


def ingest_codebase(root_path: str, project_id: str) -> dict:
    """
    Walks a codebase, parses every Python file, and writes the
    File/Class/Function graph into Neo4j.

    Pass 1:
        - Parse every file
        - Create nodes
        - Build lookup tables

    Pass 2:
        - Resolve CALLS
        - Resolve IMPORTS
    """

    root = Path(root_path)

    print("Root:", root)
    print("Exists:", root.exists())
    print("Is dir:", root.is_dir())

    py_files = [
        p
        for p in root.rglob("*.py")
        if not any(part in EXCLUDED_DIRS for part in p.parts)
    ]

    print("Python files found:", len(py_files))
    for p in py_files:
        print(" ", p)

    parsed_files = []

    # function name -> list of function ids
    function_lookup = {}
    qualified_lookup = {}

    # module name -> file id
    module_lookup = {}

    # ==========================================================
    # PASS 1
    # ==========================================================

    for file_path in py_files:

        relative_path = str(file_path.relative_to(root)).replace("\\", "/")
        file_id = f"{project_id}:file:{relative_path}"

        module_name = relative_path[:-3].replace("/", ".")
        if module_name.endswith(".__init__"):
            module_name = module_name[:-len(".__init__")]

        module_lookup[module_name] = file_id

        try:
            parsed = parse_file(str(file_path))
        except SyntaxError as e:
            parsed_files.append(
                {
                    "file": relative_path,
                    "error": str(e),
                }
            )
            continue

        # ---------------- FILE ----------------

        write_node(
            FILE,
            file_id,
            {
                "path": relative_path,
                "project_id": project_id,
            },
        )

        # ---------------- CLASSES ----------------

        for cls in parsed["classes"]:

            class_id = (
                f"{project_id}:class:{relative_path}:{cls['name']}"
            )

            write_node(
                CLASS,
                class_id,
                {
                    "name": cls["name"],
                    "file": relative_path,
                    "project_id": project_id,
                    "start_line": cls["start_line"],
                    "end_line": cls["end_line"],
                },
            )

            write_relationship(
                file_id,
                class_id,
                DEFINES,
            )

        # ---------------- FUNCTIONS ----------------

        for func in parsed["functions"]:

            function_id = (
                f"{project_id}:function:{relative_path}:{func['qualified_name']}"
            )
            qualified_lookup[func["qualified_name"]] = function_id

            write_node(
                FUNCTION,
                function_id,
                {
                    "name": func["name"],
                    "qualified_name": func["qualified_name"],
                    "file": relative_path,
                    "project_id": project_id,
                    "start_line": func["start_line"],
                    "end_line": func["end_line"],
                },
            )

            write_relationship(
                file_id,
                function_id,
                DEFINES,
            )

            function_lookup.setdefault(
                func["name"],
                [],
            ).append(function_id)

        parsed_files.append(
            {
                "file": relative_path,
                "parsed": parsed,
                "file_id": file_id,
            }
        )

    # ==========================================================
    # PASS 2
    # ==========================================================

    for entry in parsed_files:

        if "parsed" not in entry:
            continue

        parsed = entry["parsed"]
        relative_path = entry["file"]
        file_id = entry["file_id"]

        # ---------------- CALLS ----------------

        for func in parsed["functions"]:

            function_id = (
                f"{project_id}:function:{relative_path}:{func['qualified_name']}"
            )

            for call_name in func["calls"]:

                # First try an exact qualified-name match.
                if call_name in qualified_lookup:

                    target_id = qualified_lookup[call_name]

                    if target_id != function_id:
                        write_relationship(
                            function_id,
                            target_id,
                            CALLS,
                        )

                # Otherwise fall back to an unqualified name ONLY if it is unique.
                else:
                    targets = function_lookup.get(call_name, [])

                    if len(targets) == 1:
                        target_id = targets[0]

                        if target_id != function_id:
                            write_relationship(
                                function_id,
                                target_id,
                                CALLS,
                            )

        # ---------------- IMPORTS ----------------

        for import_name in parsed["imports"]:

            for module_name, target_file_id in module_lookup.items():

                if (
                    import_name == module_name
                    or import_name.startswith(module_name + ".")
                ):

                    if target_file_id != file_id:
                        write_relationship(
                            file_id,
                            target_file_id,
                            IMPORTS,
                        )

    return {
        "files_parsed": len(
            [e for e in parsed_files if "parsed" in e]
        ),
        "files_failed": len(
            [e for e in parsed_files if "error" in e]
        ),
        "errors": [
            e for e in parsed_files if "error" in e
        ],
    }