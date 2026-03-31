# MedCompanion Utility Scripts

Run these from the `backend/` directory (one level up):

```bash
cd backend
python scripts/seed_test_data.py       # Create fresh test patient + schedules
python scripts/reset_test_data.py      # Reset test patient data (with server running)
python scripts/recreate_db.py          # Drop and recreate all tables
python scripts/migrate_and_seed.py     # Run migrations then seed data
```

> **Note:** These scripts import from backend modules, so they must be
> run with `backend/` as the working directory.
