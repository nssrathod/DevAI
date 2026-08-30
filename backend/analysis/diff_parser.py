import re
from graph.reader import get_functions_in_file

HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def parse_diff(diff_text: str) -> dict:
    """
    Parses a unified diff (standard `git diff` output) into
    {file_path: [changed_line_numbers]}, where line numbers refer to the
    NEW version of the file -- i.e. lines that were added or modified.

    KNOWN LIMITATION: a pure deletion (removed lines with no replacement)
    has no line number in the new file, so it's invisible to this method.
    Catching "this function was entirely deleted" would need a separate
    check against the old file's line ranges -- out of scope for this
    milestone, worth noting as a limitation rather than silently missing it.

    Only stdlib (re) is used -- this format is simple enough to parse
    directly; pulling in a diff-parsing library would be unnecessary
    complexity for what's a well-defined, small grammar.
    """
    changed = {}
    current_file = None
    new_line = None

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[len("+++ b/"):].strip()
            changed.setdefault(current_file, [])
            continue

        if line.startswith("+++ "):
            current_file = None  # e.g. +++ /dev/null (file deletion)
            continue

        hunk_match = HUNK_HEADER_RE.match(line)
        if hunk_match:
            new_line = int(hunk_match.group(1))
            continue

        if current_file is None or new_line is None:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            changed[current_file].append(new_line)
            new_line += 1
        elif line.startswith("-") and not line.startswith("---"):
            pass  # removed line -- doesn't exist in new file, no line number
        elif line.startswith(" "):
            new_line += 1

    return changed


def map_diff_to_functions(diff_text: str, project_id: str) -> list:
    """
    Resolves parse_diff's output to actual Function nodes, by checking
    whether any changed line falls within a function's
    [start_line, end_line] range.

    ASSUMPTION: file paths in the diff must match the relative path used
    when the codebase was ingested (relative to whatever root was passed
    to ingest_codebase). A diff generated against a different root would
    not match -- worth being deliberate about which root you diff against
    once this is used on a real repo.
    """
    changed_by_file = parse_diff(diff_text)
    affected = []

    for file_path, changed_lines in changed_by_file.items():
        functions = get_functions_in_file(project_id, file_path)
        for func in functions:
            matched_lines = [
                line for line in changed_lines
                if func["start_line"] <= line <= func["end_line"]
            ]
            if matched_lines:
                affected.append({
                    "function_id": func["id"],
                    "qualified_name": func["qualified_name"],
                    "file": file_path,
                    "changed_lines": matched_lines,
                })

    return affected 