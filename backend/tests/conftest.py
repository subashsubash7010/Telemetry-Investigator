"""Test configuration: use a temporary data directory and SQLite database."""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="telemetry_tests_")
os.environ["DATA_DIR"] = _TMP
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP.replace(os.sep, '/')}/test.db"

import pytest  # noqa: E402


@pytest.fixture()
def client():
    """FastAPI test client with a freshly created empty database."""
    from fastapi.testclient import TestClient

    from app.database import Base, engine
    from app.main import app

    from app.config import settings

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    for folder in (settings.datasets_dir, settings.analyses_dir):
        if folder.exists():
            for f in folder.glob("*.csv"):
                f.unlink()
    with TestClient(app) as c:
        yield c
