"""Configure isolated test database settings and clean up after the test session."""
import os
from pathlib import Path
from pathlib import Path
os.environ["DATABASE_URL"]="sqlite:///./tests/test_api.sqlite"
os.environ["CORS_ORIGINS"]="*"


def pytest_sessionfinish(session, exitstatus):
    """Close the test database engine and remove the temporary SQLite file."""
    from backend.database import engine
    engine.dispose()
    Path("tests/test_api.sqlite").unlink(missing_ok=True)
