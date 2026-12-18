from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app, Base, get_db

# A separate throwaway database just for tests
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_add_and_get_patient():
    response = client.post("/patients", json={"name": "Baby Test", "age_months": 5})
    assert response.status_code == 201
    patient_id = response.json()["id"]

    response = client.get(f"/patients/{patient_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Baby Test"


def test_patient_not_found():
    response = client.get("/patients/9999")
    assert response.status_code == 404


def test_add_vaccination():
    patient_id = client.post(
        "/patients", json={"name": "Baby Vax", "age_months": 2}
    ).json()["id"]

    response = client.post(
        f"/patients/{patient_id}/vaccinations",
        json={"vaccine_name": "BCG", "date_given": "2026-12-01"},
    )
    assert response.status_code == 201

    response = client.get(f"/patients/{patient_id}/vaccinations")
    assert len(response.json()) == 1