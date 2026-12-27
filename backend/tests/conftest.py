import os
import tempfile
from pathlib import Path

# Base SQLite temporaire : les tests ne touchent jamais à votre base MySQL.
_tmp = Path(tempfile.mkdtemp())
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["STORAGE_DIR"] = str(_tmp / "storage")
os.environ["EMBEDDINGS_PROVIDER"] = "local"
os.environ["JWT_SECRET"] = "secret-de-test-secret-de-test-secret-1234"
os.environ["GOOGLE_API_KEY"] = ""
os.environ["TRAVEL_REMINDERS_ENABLED"] = "false"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import rag
from scripts.seed import DEMO_PASSWORD, seed


@pytest.fixture(scope="session", autouse=True)
def index():
    seed(reset=True)
    rag.build_index()


@pytest.fixture
def fresh():
    seed(reset=True)


@pytest.fixture
def client(fresh):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth(client):
    def headers(name: str) -> dict:
        r = client.post("/auth/login", data={"username": f"{name}@demo.ma", "password": DEMO_PASSWORD})
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return headers
