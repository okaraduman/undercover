import pytest
from fastapi.testclient import TestClient

from agent import main
from backend.main import app
from backend.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Point the agent at the backend on a freshly seeded database of its own."""
    path = tmp_path / "undercover.db"
    monkeypatch.setenv("UNDERCOVER_DB", str(path))
    seed(path)
    monkeypatch.setattr(main, "backend", lambda: TestClient(app))
    return TestClient(app)
