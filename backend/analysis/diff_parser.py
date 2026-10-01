import re
from graph.reader import get_functions_in_file

# Captures the OLD-file start line (group 1), since the graph is always
# built from the pre-change (parent) commit -- matching must happen in
# the old file's coordinate space, not the new file's.
HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")


def parse_diff(diff_text: str, strip_prefix: str = "") -> dict:
    """
    Parses a unified diff into {file_path: [changed_line_numbers]}, where
    line numbers refer to the OLD version of the file -- the version the
    ingested graph actually represents.

    This replaces an earlier new-file-line-number design. That design had
    a real bug: when a hunk has a non-zero net line-count change (very
    common), new-file line numbers drift away from old-file line numbers
    for everything after the insertion/deletion point within the same
    file. If the drift is large enough relative to a downstream function's
    size, changed lines can spuriously land inside the WRONG function's
    old-file boundary -- confirmed directly in Scenario 004, where a
    15-line net insertion in Table.search caused Table.get (which shifted
    from old-line 241 to new-line 256) to be incorrectly flagged as
    directly changed.

    Tracking old-file line numbers instead fixes this at the root, and as
    a side benefit, also resolves the previously-documented "pure deletion
    has no line number" limitation -- removed lines now naturally have a
    real, meaningful old-file line number.
    """
    changed = {}
    current_file = None
    old_line = None

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[len("+++ b/"):].strip()
            if strip_prefix and current_file.startswith(strip_prefix):
                current_file = current_file[len(strip_prefix):]
            changed.setdefault(current_file, [])
            continue

        if line.startswith("+++ "):
            current_file = None
            continue

        hunk_match = HUNK_HEADER_RE.match(line)
        if hunk_match:
            old_line = int(hunk_match.group(1))
            continue

        if current_file is None or old_line is None:
            continue

        if line.startswith("-") and not line.startswith("---"):
            # A real old-file line was removed or modified -- record it,
            # then advance, since this line existed in the old file.
            changed[current_file].append(old_line)
            old_line += 1
        elif line.startswith("+") and not line.startswith("+++"):
            # This line doesn't exist in the old file, so it has no old-file
            # line number of its own. Instead, record the insertion site --
            # the old-file line immediately before this content was added --
            # so the function containing that insertion point is correctly
            # flagged. Do NOT advance old_line: this line consumes no old
            # position.
            changed[current_file].append(max(old_line - 1, 1))
        elif line.startswith(" "):
            old_line += 1

    for file_path in changed:
        changed[file_path] = sorted(set(changed[file_path]))

    return changed


def map_diff_to_functions(diff_text: str, project_id: str, strip_prefix: str = "") -> list:
    """
    Resolves parse_diff's output to actual Function nodes, by checking
    whether any changed (old-file) line falls within a function's
    [start_line, end_line] range in the ingested (old-file) graph.
    """
    changed_by_file = parse_diff(diff_text, strip_prefix=strip_prefix)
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