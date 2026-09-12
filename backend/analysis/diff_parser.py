import re

from graph.reader import get_functions_in_file

HUNK_HEADER_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def parse_diff(diff_text: str, strip_prefix: str = "") -> dict:
    """
    Parses a unified diff into:
        {file_path: [changed_line_numbers]}

    Line numbers refer to the NEW version of the file.

    strip_prefix:
        Optional path prefix to remove from diff file paths before matching
        them against graph file paths.

        Example:
            diff path:  tinydb/table.py
            graph path: table.py
            strip_prefix: "tinydb/"
    """
    changed = {}
    current_file = None
    new_line = None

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
            new_line = int(hunk_match.group(1))
            continue

        if current_file is None or new_line is None:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            changed[current_file].append(new_line)
            new_line += 1

        elif line.startswith("-") and not line.startswith("---"):
            pass

        elif line.startswith(" "):
            new_line += 1

    return changed


def map_diff_to_functions(
    diff_text: str,
    project_id: str,
    strip_prefix: str = "",
) -> list:

    changed_by_file = parse_diff(
        diff_text,
        strip_prefix=strip_prefix,
    )

    print("\n========== PARSED DIFF ==========")
    print(changed_by_file)

    affected = []

    for file_path, changed_lines in changed_by_file.items():

        print(f"\nSearching file: {file_path}")
        print(f"Changed lines: {changed_lines}")

        functions = get_functions_in_file(
            project_id,
            file_path,
        )

        print(f"Functions returned: {len(functions)}")
        print(functions)

        for func in functions:

            matched_lines = [
                line
                for line in changed_lines
                if func["start_line"] <= line <= func["end_line"]
            ]

            if matched_lines:

                print(
                    f"Matched function: "
                    f"{func['qualified_name']}"
                )

                print(
                    f"Matched lines: "
                    f"{matched_lines}"
                )

                affected.append({
                    "function_id": func["id"],
                    "qualified_name": func["qualified_name"],
                    "file": file_path,
                    "changed_lines": matched_lines,
                })

    print("\n========== AFFECTED ==========")
    print(affected)

    return affected