from agents.coordinator import _check_for_error, PipelineError

try:
    _check_for_error(
        {
            "error": "test failure",
            "raw_output": "garbage"
        },
        "Requirement"
    )
    print("FAILED: should have raised")

except PipelineError as e:
    print("PASSED:", e) 