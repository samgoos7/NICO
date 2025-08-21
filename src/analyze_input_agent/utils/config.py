import os


def is_test_mode() -> bool:
    val = os.getenv("ANALYZE_TEST_MODE") or os.getenv("TEST_NO_LLM")
    if not val:
        return False
    return val.strip().lower() in {"1", "true", "yes", "on"}


