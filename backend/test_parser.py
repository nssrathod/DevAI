from analysis.parser import parse_file
import json

result = parse_file("analysis/test_fixtures/sample.py")
print(json.dumps(result, indent=2))