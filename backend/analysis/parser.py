import ast
from pathlib import Path


def parse_file(file_path: str) -> dict:
    """
    Parses a single Python source file using the ast module and extracts:
    - imports (module names)
    - classes (name + method names)
    - functions (top-level and methods), each with the list of function/method
      names it calls, by name

    This is deterministic static analysis -- no LLM is involved anywhere in
    this file. The output is a plain dict, not yet written to the graph;
    graph_ingest.py (the next file) is responsible for turning this into
    File/Class/Function nodes and CALLS/IMPORTS/DEFINES edges.
    """
    source = Path(file_path).read_text(encoding="utf-8")
    tree = ast.parse(source, filename=file_path)

    imports = _extract_imports(tree)
    classes = []
    functions = []

    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ClassDef):
            method_names = []

            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    method_names.append(child.name)
                    functions.append(
                        _extract_function(child, class_name=node.name)
                    )

            classes.append({
                "name": node.name,
                "methods": method_names,
                "start_line": node.lineno,
                "end_line": node.end_lineno,
            })

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_extract_function(node, class_name=None))

    return {
        "file": str(file_path),
        "imports": imports,
        "classes": classes,
        "functions": functions,
    }


def _extract_imports(tree: ast.Module) -> list:
    imports = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                imports.append(f"{module}.{alias.name}" if module else alias.name)

    return imports


def _extract_function(node, class_name: str = None) -> dict:
    """
    Extracts one function/method's name, qualified name (ClassName.method for
    methods, just the function name otherwise), and the names of every
    function it calls within its own body.

    Call resolution here is name-based, not type-based: a call to foo() is
    recorded as a call to "foo" regardless of which foo it actually resolves
    to at runtime. This is a deliberate, documented limitation -- true call
    resolution requires type inference, which is out of scope for a
    deterministic parser. graph_ingest.py will only link a CALLS edge when a
    name matches another known function in the parsed set; unmatched calls
    (e.g. to a third-party library function) are simply not linked.
    """
    qualified_name = f"{class_name}.{node.name}" if class_name else node.name

    calls = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            call_name = _get_call_name(child.func)

            if call_name:

                if call_name.startswith("SELF::") and class_name:
                    call_name = f"{class_name}.{call_name[6:]}"

                calls.append(call_name)

    return {
        "name": node.name,
        "qualified_name": qualified_name,
        "class": class_name,
        "calls": calls,
        "start_line": node.lineno,
        "end_line": node.end_lineno,
    }


def _get_call_name(func_node):
    """
    Returns the called symbol.

    foo()            -> foo
    self.update()    -> Table.update
    cls.update()     -> Table.update
    db.update()      -> update
    module.func()    -> func
    """

    if isinstance(func_node, ast.Name):
        return func_node.id

    if isinstance(func_node, ast.Attribute):

        # self.foo() or cls.foo()
        if isinstance(func_node.value, ast.Name):
            if func_node.value.id in ("self", "cls"):
                return f"SELF::{func_node.attr}"

        return func_node.attr

    return None