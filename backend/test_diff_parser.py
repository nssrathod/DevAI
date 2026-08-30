from graph.neo4j_client import init_driver, close_driver
from analysis.graph_ingest import ingest_codebase
from analysis.diff_parser import parse_diff, map_diff_to_functions

init_driver()

# Ingest the sample fixture
ingest_codebase("analysis/test_fixtures", "diff-test-1")

diff_text = """diff --git a/sample.py b/sample.py
index 1234567..89abcde 100644
--- a/sample.py
+++ b/sample.py
@@ -8,3 +8,3 @@

     def helper(self, x):
-        return abs(x)
+        return abs(x) + 1
"""

print("\n===== DIFF CONTENT =====")
for i, line in enumerate(diff_text.splitlines(), start=1):
    print(f"{i:2}: {repr(line)}")

print("\n===== PARSED DIFF =====")
parsed = parse_diff(diff_text)
print(parsed)

print("\n===== AFFECTED FUNCTIONS =====")
affected = map_diff_to_functions(diff_text, "diff-test-1")
print(affected)

close_driver()