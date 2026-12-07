import os
from pathlib import Path
from pathlib import Path
os.environ["DATABASE_URL"]="sqlite:///./tests/test_api.sqlite"
os.environ["CORS_ORIGINS"]="*"


def pytest_sessionfinish(session, exitstatus):
    from backend.database import engine
    engine.dispose()
    Path("tests/test_api.sqlite").unlink(missing_ok=True)
