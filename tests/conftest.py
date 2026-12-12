import os
import shutil
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_ROOT = Path(tempfile.gettempdir()) / f"edumate-test-{uuid.uuid4().hex}"
TEST_ROOT.mkdir()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_ROOT / 'test.db'}"
os.environ["STORAGE_DIR"] = str(TEST_ROOT / "storage")
os.environ["SECRET_KEY"] = "test-only-secret-key-with-sufficient-length"
os.environ["ENVIRONMENT"] = "test"
os.environ["DEMO_LOGIN_ENABLED"] = "true"
os.environ["LLM_PROVIDER"] = "openai"
os.environ["OPENAI_API_KEY"] = "test-key-not-used"


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def pytest_sessionfinish(session, exitstatus):
    from app.db.session import engine

    engine.dispose()
    shutil.rmtree(TEST_ROOT, ignore_errors=True)
