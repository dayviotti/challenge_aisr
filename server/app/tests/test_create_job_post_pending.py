import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("LLM_PROVIDER", "OLLAMA")
os.environ.setdefault("OLLAMA_ENDPOINT", "http://localhost:11434")

from app.infrastructure.database.models import Base
from app.infrastructure.database.session import get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_create_job_post_when_valid_csv_type_returns_pending():
    with TestClient(app) as client:
        response = client.post("/jobs", json={"csv_type": "clean"})
    assert response.status_code == 201
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "PENDING"
    assert len(data["job_id"]) == 36


def test_create_job_post_when_invalid_csv_type_returns_422():
    with TestClient(app) as client:
        response = client.post("/jobs", json={"csv_type": "unknown"})
    assert response.status_code == 422


def test_list_jobs_when_job_created_returns_it_in_list():
    with TestClient(app) as client:
        client.post("/jobs", json={"csv_type": "invalid"})
        response = client.get("/jobs")
    assert response.status_code == 200
    jobs = response.json()
    assert isinstance(jobs, list)
    assert len(jobs) >= 1
