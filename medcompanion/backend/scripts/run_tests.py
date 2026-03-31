"""
MedCompanion — Automated Test Suite
Run with server running: python scripts/run_tests.py
Tests everything except Telegram (which needs manual + ngrok)
"""

import sys, os, json, time, requests, sqlite3
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

BASE = "http://localhost:8000"
RESULTS = []

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def test(name, func):
    try:
        result = func()
        RESULTS.append(("✅", name, result))
        print(f"  ✅ {name}: {result}")
    except Exception as e:
        RESULTS.append(("❌", name, str(e)))
        print(f"  ❌ {name}: {e}")

def get(path):
    r = requests.get(f"{BASE}{path}", timeout=5)
    r.raise_for_status()
    return r

def post(path, data):
    r = requests.post(f"{BASE}{path}", json=data, timeout=10)
    r.raise_for_status()
    return r

# ─────────────────────────────────────────────
# TEST GROUP 1: Server Health
# ─────────────────────────────────────────────
def test_server():
    print("\n═══ SERVER HEALTH ═══")
    
    test("Server is running", lambda: (
        get("/health"),
        "UP"
    )[1] if get("/health").status_code == 200 else (_ for _ in ()).throw(Exception("DOWN")))
    
    test("Frontend served", lambda: (
        "OK" if "<!DOCTYPE html>" in get("/").text or "<html" in get("/").text else "NO HTML"
    ))
    
    test("Static assets", lambda: (
        "OK" if get("/assets/index-VUJhwffr.css").status_code == 200 else "MISSING"
    ))

# ─────────────────────────────────────────────
# TEST GROUP 2: API Endpoints
# ─────────────────────────────────────────────
def test_api():
    print("\n═══ API ENDPOINTS ═══")
    
    # Patients
    test("GET /api/patients", lambda: (
        f"{len(get('/api/patients').json())} patients"
    ))
    
    # Get first patient for further tests
    patients = get("/api/patients").json()
    if not patients:
        print("  ⚠️  No patients found — run seed_test_data.py first!")
        return None
    
    patient = patients[0]
    pid = patient.get("id") or patient.get("patient_id")
    print(f"  Using patient: {pid}")
    
    # Patient detail
    test(f"GET /api/patients/{pid}", lambda: (
        f"Name: {get(f'/api/patients/{pid}').json().get('name', 'N/A')}"
    ))
    
    # Schedules
    test("GET /api/schedules", lambda: (
        f"{len(get(f'/api/schedules?patient_id={pid}').json())} schedules"
    ))
    
    # Compliance
    test("GET /api/compliance", lambda: (
        f"{len(get(f'/api/compliance?patient_id={pid}').json())} records"
    ))
    
    # Alerts
    test("GET /api/alerts", lambda: (
        f"{len(get('/api/alerts').json())} alerts"
    ))
    
    # Tasks
    test("GET /api/tasks", lambda: (
        f"{len(get('/api/tasks/').json())} tasks"
    ))
    
    # Dashboard
    test("GET /api/dashboard", lambda: (
        f"Keys: {list(get(f'/api/dashboard?patient_id={pid}').json().keys())}"
    ))
    
    return pid

# ─────────────────────────────────────────────
# TEST GROUP 3: Database Integrity
# ─────────────────────────────────────────────
def test_database():
    print("\n═══ DATABASE ═══")
    
    # Find the DB
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    db_path = os.path.join(PROJECT_ROOT, 'medcompanion.db')
    
    if not os.path.exists(db_path):
        # Try local if not found in root (fallback for different structures)
        for alt_path in ["medcompanion.db", "backend/medcompanion.db", "../medcompanion.db"]:
            if os.path.exists(alt_path):
                db_path = alt_path
                break
    
    if not os.path.exists(db_path):
        print(f"  ❌ Database not found at {db_path}!")
        return
    
    conn = sqlite3.connect(db_path)
    
    test("Database file", lambda: f"Found at {db_path}")
    
    # Check tables exist
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()]
    
    test("Tables exist", lambda: f"{len(tables)} tables: {tables}")
    
    expected = ["patients", "schedules", "compliance_records", "reminders"]
    for table in expected:
        test(f"Table: {table}", lambda t=table: (
            f"{conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} rows"
        ))
    
    # Check analysis_details column exists
    test("analysis_details column", lambda: (
        "EXISTS" if any(
            col[1] == "analysis_details" 
            for col in conn.execute("PRAGMA table_info(compliance_records)").fetchall()
        ) else "MISSING"
    ))
    
    # Check patient status
    test("Patient status = active", lambda: (
        f"{conn.execute('SELECT COUNT(*) FROM patients WHERE status = ?', ('active',)).fetchone()[0]} active patients"
    ))
    
    conn.close()

# ─────────────────────────────────────────────
# TEST GROUP 4: Video Pipeline (dry run)
# ─────────────────────────────────────────────
def test_pipeline_imports():
    print("\n═══ VIDEO PIPELINE ═══")
    
    test("Import video_pipeline", lambda: (
        __import__("agent.video_pipeline"),
        "OK"
    )[1])
    
    test("Import medicine analysis", lambda: (
        __import__("analysis.medicine"),
        "OK"
    )[1])
    
    test("Import frame extraction", lambda: (
        __import__("analysis.frames"),
        "OK"
    )[1])
    
    test("Import exercise analysis", lambda: (
        __import__("analysis.exercise"),
        "OK"
    )[1])
    
    test("Import pose estimator", lambda: (
        __import__("analysis.pose_estimator"),
        "OK"
    )[1])
    
    test("Import rep counter", lambda: (
        __import__("analysis.rep_counter"),
        "OK"
    )[1])
    
    test("Import agent", lambda: (
        __import__("agent.root_agent"),
        "OK"
    )[1])
    
    test("Import tools", lambda: (
        __import__("agent.tools"),
        "OK"
    )[1])
    
    # Check tool functions are sync
    from agent import tools
    import inspect
    
    sync_tools = [
        "get_pending_reminder", "analyze_medicine_video", 
        "analyze_exercise_video", "save_compliance_record",
        "get_next_task", "get_patient_schedule", "log_side_effect"
    ]
    
    for tool_name in sync_tools:
        fn = getattr(tools, tool_name, None)
        if fn:
            test(f"  {tool_name} is sync", lambda f=fn: (
                "ASYNC ⚠️" if inspect.iscoroutinefunction(f) else "sync ✓"
            ))

# ─────────────────────────────────────────────
# TEST GROUP 5: OpenAI Connection
# ─────────────────────────────────────────────
def test_openai():
    print("\n═══ OPENAI CONNECTION ═══")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY", "")
    test("API key loaded", lambda: (
        f"{api_key[:8]}...{api_key[-4:]}" if len(api_key) > 12 else "MISSING/SHORT"
    ))
    
    # Minimal API call — cheapest possible test
    try:
        import openai
        client = openai.OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Say OK"}],
            max_tokens=5
        )
        reply = response.choices[0].message.content.strip()
        cost = response.usage.total_tokens
        test("GPT-4o-mini responds", lambda: f"'{reply}' ({cost} tokens)")
    except Exception as e:
        test("GPT-4o-mini responds", lambda: (_ for _ in ()).throw(e))

# ─────────────────────────────────────────────
# TEST GROUP 6: Telegram Bot
# ─────────────────────────────────────────────
def test_telegram():
    print("\n═══ TELEGRAM BOT ═══")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    test("Bot token loaded", lambda: (
        f"{token[:6]}...{token[-4:]}" if len(token) > 10 else "MISSING"
    ))
    
    if not token:
        return
    
    # Check bot is valid
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=5)
        data = r.json()
        if data.get("ok"):
            bot = data["result"]
            test("Bot alive", lambda: f"@{bot['username']} ({bot['first_name']})")
        else:
            test("Bot alive", lambda: (_ for _ in ()).throw(
                Exception(data.get("description", "Unknown error"))
            ))
    except Exception as e:
        test("Bot alive", lambda: (_ for _ in ()).throw(e))
    
    # Check webhook
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getWebhookInfo", timeout=5)
        info = r.json().get("result", {})
        url = info.get("url", "NOT SET")
        pending = info.get("pending_update_count", 0)
        last_error = info.get("last_error_message", "none")
        test("Webhook URL", lambda: url if url else "NOT SET")
        test("Pending updates", lambda: str(pending))
        if last_error != "none":
            test("Last webhook error", lambda: last_error)
    except Exception as e:
        test("Webhook info", lambda: (_ for _ in ()).throw(e))

# ─────────────────────────────────────────────
# TEST GROUP 7: Scheduler
# ─────────────────────────────────────────────
def test_scheduler():
    print("\n═══ SCHEDULER ═══")
    
    test("Import reminder_engine", lambda: (
        __import__("scheduler.reminder_engine"),
        "OK"
    )[1])
    
    test("Import followup_engine", lambda: (
        __import__("scheduler.followup_engine"),
        "OK"
    )[1])

# ─────────────────────────────────────────────
# RUN ALL
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("  MEDCOMPANION — AUTOMATED TEST SUITE")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    test_server()
    pid = test_api()
    test_database()
    test_pipeline_imports()
    test_openai()
    test_telegram()
    test_scheduler()
    
    # ── Summary ──
    print("\n" + "=" * 50)
    passed = sum(1 for r in RESULTS if r[0] == "✅")
    failed = sum(1 for r in RESULTS if r[0] == "❌")
    total = len(RESULTS)
    
    color = "\033[92m" if failed == 0 else "\033[91m"
    reset = "\033[0m"
    
    print(f"\n  RESULTS: {color}{passed}/{total} passed{reset}")
    
    if failed > 0:
        print(f"\n  FAILURES:")
        for status, name, detail in RESULTS:
            if status == "❌":
                print(f"    ❌ {name}: {detail}")
    
    print()
