import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main
from app.database import Base, get_db


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(main, "INGESTION_API_KEY", "test-ingestion-key")
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register(client):
    response = client.post(
        "/auth/register",
        json={"email": "student@example.com", "password": "strong-password-123", "full_name": "Test Student"},
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_student_can_register_login_and_read_profile(client):
    token = register(client)
    profile = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["email"] == "student@example.com"

    login = client.post(
        "/auth/login",
        json={"email": "STUDENT@example.com", "password": "strong-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]


def test_student_can_update_profile_and_skills(client):
    token = register(client)
    response = client.patch(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"college_name": "ABES Engineering College", "skills": ["Python", " SQL ", "Python"]},
    )
    assert response.status_code == 200
    assert response.json()["college_name"] == "ABES Engineering College"
    assert response.json()["skills"] == ["Python", "SQL"]


def test_student_can_save_and_unsave_an_internship(client):
    token = register(client)
    created = client.post(
        "/internships",
        headers={"X-Ingestion-Key": "test-ingestion-key"},
        json={
            "company_name": "BUDDY Demo Company",
            "title": "Python Developer Intern",
            "location": "Remote, India",
            "work_mode": "remote",
            "application_url": "https://example.com/apply",
            "source_name": "Test Source",
        },
    )
    assert created.status_code == 201
    internship_id = created.json()["id"]
    auth = {"Authorization": f"Bearer {token}"}

    saved = client.post(f"/internships/{internship_id}/save", headers=auth)
    assert saved.status_code == 200
    assert saved.json() == {"saved": True}
    assert len(client.get("/users/me/saved", headers=auth).json()) == 1

    unsaved = client.post(f"/internships/{internship_id}/save", headers=auth)
    assert unsaved.status_code == 200
    assert unsaved.json() == {"saved": False}
    assert client.get("/users/me/saved", headers=auth).json() == []


def test_ingestion_requires_header_key(client):
    response = client.post(
        "/internships",
        json={
            "company_name": "Example",
            "title": "Design Intern",
            "application_url": "https://example.com/apply",
        },
    )
    assert response.status_code == 401


def test_health_endpoint_checks_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
