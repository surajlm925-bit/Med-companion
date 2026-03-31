# MedCompanion Backend Tests

This directory contains a comprehensive automated test suite for the MedCompanion backend, using `pytest`.

## Test Coverage

- **`test_api_patients.py`**: CRUD operations for patients.
- **`test_api_schedules.py`**: CRUD operations for medication/exercise schedules.
- **`test_reminder_engine.py`**: Functional tests for the automated reminder triggering system, including deduplication and timing.
- **`test_api_compliance.py`**: Compliance reporting, doctor overrides, and notes.
- **`test_ai_agent.py`**: Tests for the AI-powered prescription analysis endpoint (mocked Gemini API).

## Running the Tests

Ensure you have the necessary dependencies installed:
```bash
cd backend
pip install pytest pytest-asyncio pytest-cov httpx
```

Run all tests from the root directory:
```bash
pytest tests/
```

To run a specific test file:
```bash
pytest tests/test_api_patients.py
```

## Infrastructure

- **`conftest.py`**: Contains shared fixtures, including a dedicated SQLite test database (`test_medcompanion.db`) that is automatically reset for each test session.
- **`pytest.ini`**: Configuration for `pytest`, including `asyncio_mode = auto`.

## Bugs Fixed (Found via Testing)

1. **Schedule Creation**: Fixed an `AttributeError` caused by trying to save a redundant `doctor_id` field in the `Schedule` model.
2. **Reminder Deduplication**: Fixed a logical bug where reminders were being duplicated due to a timestamp format mismatch (`T` vs space).
3. **Database Models**: Added missing SQLAlchemy `relationship` definitions to enable cleaner data access (e.g., `reminder.schedule`).
