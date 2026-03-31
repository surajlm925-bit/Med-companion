import pytest
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

# Add backend to sys.path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

from main import app
from db.database import Base, get_db
from config import Settings, get_settings
from db.models import Patient, Schedule

# Test database URL
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_medcompanion.db"

# Create test engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    # Create the database and tables
    Base.metadata.create_all(bind=engine)
    yield
    # Dispose of engine to release file locks
    engine.dispose()
    if os.path.exists("./test_medcompanion.db"):
        try:
            os.remove("./test_medcompanion.db")
        except PermissionError:
            pass # On Windows, file locks can be tricky

@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
async def async_client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest.fixture
def active_patient(db_session):
    patient = Patient(
        name="Test Patient",
        age=30,
        phone="555",
        doctor_id="doctor-1",
        condition="Test",
        status="active",
        telegram_chat_id="123456789",
        onboarding_code="TESTCODE"
    )
    db_session.add(patient)
    db_session.commit()
    db_session.refresh(patient)
    return patient

@pytest.fixture
def medication_schedule(db_session, active_patient):
    schedule = Schedule(
        patient_id=active_patient.id,
        task_type="medicine",
        task_name="Morning Pill",
        times=["08:00"],
        frequency="daily",
        start_date="2026-03-01",
        end_date="2026-04-01",
        is_active=True,
        dosage="50mg"
    )
    db_session.add(schedule)
    db_session.commit()
    db_session.refresh(schedule)
    return schedule
