import sqlite3
import os
import json
import secrets
from utils.config import get_secret

DB_DIR = "data"
DB_NAME = "travel_planner.db"
DB_PATH = os.path.join(DB_DIR, DB_NAME)

def get_connection():
    """Returns a SQLite connection. Creates the data directory if needed."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name
    return conn

def init_db():
    """Initializes the database schema if tables do not exist and applies migrations."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        is_verified INTEGER NOT NULL DEFAULT 1,
        session_version INTEGER NOT NULL DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Non-destructive migration for existing users table
    cursor.execute("PRAGMA table_info(users)")
    existing_user_cols = {col["name"] for col in cursor.fetchall()}
    if "is_verified" not in existing_user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER NOT NULL DEFAULT 1")
    if "session_version" not in existing_user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 1")

    # App metadata table (e.g. generated HMAC key for OTP hashing)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)

    # OTP verifications table (stores keyed HMAC hashes, never plaintext OTPs)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS otp_verifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        email TEXT NOT NULL,
        purpose TEXT NOT NULL,
        otp_hash TEXT NOT NULL,
        expires_at REAL NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        max_attempts INTEGER NOT NULL DEFAULT 5,
        used INTEGER NOT NULL DEFAULT 0,
        client_context TEXT NOT NULL DEFAULT 'default',
        created_at REAL NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_otp_email_purpose ON otp_verifications(email, purpose, used)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_otp_client_ctx ON otp_verifications(client_context, created_at)")
    
    # Create user preferences table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_preferences (
        user_id INTEGER PRIMARY KEY,
        interests TEXT,
        food_preference TEXT,
        transportation_preference TEXT,
        accommodation_preference TEXT,
        travel_style TEXT,
        budget_preference TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # Create trips table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        destination TEXT NOT NULL,
        duration_days INTEGER NOT NULL,
        travelers INTEGER NOT NULL,
        budget REAL NOT NULL,
        interests TEXT,
        itinerary_json TEXT NOT NULL,
        hotel_json TEXT,
        restaurants_json TEXT,
        start_date TEXT,
        end_date TEXT,
        travel_style TEXT,
        food_preferences TEXT,
        accommodation TEXT,
        transportation TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # Safe column migration for existing databases
    cursor.execute("PRAGMA table_info(trips)")
    existing_cols = {col["name"] for col in cursor.fetchall()}
    
    new_columns = [
        ("start_date", "TEXT"),
        ("end_date", "TEXT"),
        ("travel_style", "TEXT"),
        ("food_preferences", "TEXT"),
        ("accommodation", "TEXT"),
        ("transportation", "TEXT")
    ]
    for col_name, col_type in new_columns:
        if col_name not in existing_cols:
            cursor.execute(f"ALTER TABLE trips ADD COLUMN {col_name} {col_type}")
    
    conn.commit()
    conn.close()

def create_user(name, email, password_hash, is_verified=1):
    """Creates a new user. Returns the user's ID or raises ValueError if email already exists."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password_hash, is_verified, session_version) VALUES (?, ?, ?, ?, 1)",
            (name, email.lower().strip(), password_hash, int(is_verified))
        )
        user_id = cursor.lastrowid
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        raise ValueError(f"An account with email {email} already exists.")
    finally:
        conn.close()


def upsert_pending_user(name, email, password_hash):
    """
    Creates an unverified user (is_verified=0) or updates an existing unverified account.
    Raises ValueError if a verified account already exists for this email.
    """
    clean_email = email.lower().strip()
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, is_verified FROM users WHERE email = ?", (clean_email,))
        row = cursor.fetchone()
        if row:
            if int(row["is_verified"] or 0) == 1:
                raise ValueError(f"An account with email {email} already exists.")
            cursor.execute(
                "UPDATE users SET name = ?, password_hash = ?, is_verified = 0 WHERE id = ?",
                (name, password_hash, row["id"])
            )
            conn.commit()
            return row["id"]
        cursor.execute(
            "INSERT INTO users (name, email, password_hash, is_verified, session_version) VALUES (?, ?, ?, 0, 1)",
            (name, clean_email, password_hash)
        )
        user_id = cursor.lastrowid
        conn.commit()
        return user_id
    finally:
        conn.close()


def mark_user_verified(user_id):
    """Activates a user account after email OTP verification."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_verified = 1 WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def update_user_password(user_id, new_password_hash):
    """Updates password hash and increments session_version to invalidate existing sessions."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET password_hash = ?, session_version = COALESCE(session_version, 1) + 1 WHERE id = ?",
        (new_password_hash, user_id)
    )
    conn.commit()
    conn.close()


def get_user_session_version(user_id):
    """Returns the current session_version for a user, or None if not found."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT session_version FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return int(row["session_version"]) if row else None


def get_or_create_otp_secret() -> bytes:
    """Returns the installation-unique HMAC secret for OTP hashing."""
    env_secret = get_secret("OTP_HMAC_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT value FROM app_meta WHERE key = 'otp_hmac_secret'")
        row = cursor.fetchone()
        if row and row["value"]:
            return bytes.fromhex(row["value"])
        new_secret = secrets.token_bytes(32)
        cursor.execute(
            "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('otp_hmac_secret', ?)",
            (new_secret.hex(),)
        )
        conn.commit()
        return new_secret
    finally:
        conn.close()


def invalidate_active_otps(email: str, purpose: str):
    """Marks all unused OTPs for (email, purpose) as used."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE otp_verifications SET used = 1 WHERE email = ? AND purpose = ? AND used = 0",
        (email.lower().strip(), purpose)
    )
    conn.commit()
    conn.close()


def create_otp_record(
    user_id,
    email: str,
    purpose: str,
    otp_hash: str,
    expires_at: float,
    created_at: float,
    max_attempts: int = 5,
    client_context: str = "default",
) -> int:
    """Inserts a new hashed OTP verification record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO otp_verifications (user_id, email, purpose, otp_hash, expires_at, attempts, max_attempts, used, client_context, created_at)
        VALUES (?, ?, ?, ?, ?, 0, ?, 0, ?, ?)
    """, (user_id, email.lower().strip(), purpose, otp_hash, float(expires_at), int(max_attempts), str(client_context or "default"), float(created_at)))
    otp_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return otp_id


def get_latest_active_otp(email: str, purpose: str):
    """Returns the latest unused OTP record for (email, purpose), or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM otp_verifications
        WHERE email = ? AND purpose = ? AND used = 0
        ORDER BY id DESC LIMIT 1
    """, (email.lower().strip(), purpose))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_latest_otp_timestamp(email: str, purpose: str) -> float:
    """Returns created_at timestamp of the most recent OTP issued for (email, purpose), or 0.0."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT created_at FROM otp_verifications
        WHERE email = ? AND purpose = ?
        ORDER BY id DESC LIMIT 1
    """, (email.lower().strip(), purpose))
    row = cursor.fetchone()
    conn.close()
    return float(row["created_at"]) if row else 0.0


def count_recent_otp_requests(email: str = None, purpose: str = None, client_context: str = None, since_ts: float = 0.0) -> int:
    """Counts OTP requests since `since_ts` filtered by email/purpose or client_context."""
    conn = get_connection()
    cursor = conn.cursor()
    if email and purpose:
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM otp_verifications WHERE email = ? AND purpose = ? AND created_at >= ?",
            (email.lower().strip(), purpose, float(since_ts))
        )
    elif client_context:
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM otp_verifications WHERE client_context = ? AND created_at >= ?",
            (str(client_context), float(since_ts))
        )
    else:
        cursor.execute(
            "SELECT COUNT(*) AS cnt FROM otp_verifications WHERE created_at >= ?",
            (float(since_ts),)
        )
    row = cursor.fetchone()
    conn.close()
    return int(row["cnt"]) if row else 0


def increment_otp_attempts(otp_id: int) -> int:
    """Increments verification attempts and marks used=1 if max_attempts reached. Returns new attempts count."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE otp_verifications SET attempts = attempts + 1 WHERE id = ?", (otp_id,))
    cursor.execute("SELECT attempts, max_attempts FROM otp_verifications WHERE id = ?", (otp_id,))
    row = cursor.fetchone()
    attempts = int(row["attempts"]) if row else 0
    if row and attempts >= int(row["max_attempts"]):
        cursor.execute("UPDATE otp_verifications SET used = 1 WHERE id = ?", (otp_id,))
    conn.commit()
    conn.close()
    return attempts


def consume_otp_record(otp_id: int) -> bool:
    """Atomically marks an OTP record as used. Returns True only if it was previously unused."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE otp_verifications SET used = 1 WHERE id = ? AND used = 0", (otp_id,))
    changed = cursor.rowcount == 1
    conn.commit()
    conn.close()
    return changed

def get_user_by_email(email):
    """Retrieves a user profile by email. Returns a dict or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def get_user_by_id(user_id):
    """Retrieves a user profile by user_id. Returns a dict or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def save_user_preferences(user_id, interests=None, food_preference=None, transportation_preference=None, accommodation_preference=None, travel_style=None, budget_preference=None):
    """Inserts or updates user travel preferences."""
    conn = get_connection()
    cursor = conn.cursor()
    
    interests_str = json.dumps(interests) if isinstance(interests, list) else str(interests or "")
    
    cursor.execute("""
    INSERT INTO user_preferences (user_id, interests, food_preference, transportation_preference, accommodation_preference, travel_style, budget_preference)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(user_id) DO UPDATE SET
        interests=excluded.interests,
        food_preference=excluded.food_preference,
        transportation_preference=excluded.transportation_preference,
        accommodation_preference=excluded.accommodation_preference,
        travel_style=excluded.travel_style,
        budget_preference=excluded.budget_preference
    """, (
        user_id,
        interests_str,
        food_preference,
        transportation_preference,
        accommodation_preference,
        travel_style,
        budget_preference
    ))
    conn.commit()
    conn.close()

def get_user_preferences(user_id):
    """Fetches user preferences. Returns a dictionary with defaults if not configured."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        pref = dict(row)
        try:
            if pref.get("interests") and pref["interests"].startswith("["):
                pref["interests"] = json.loads(pref["interests"])
        except Exception:
            pass
        return pref
        
    return {
        "user_id": user_id,
        "interests": ["Historical Places", "Local Street Food"],
        "food_preference": "No Preference (Everything)",
        "transportation_preference": "Walking & Public Transit",
        "accommodation_preference": "Mid-range Hotels",
        "travel_style": "Casual",
        "budget_preference": "Medium"
    }

def save_trip(
    user_id,
    name,
    destination,
    duration_days=3,
    travelers=2,
    budget=30000.0,
    interests=None,
    itinerary_json="[]",
    hotel_json="{}",
    restaurants_json="[]",
    start_date=None,
    end_date=None,
    travel_style=None,
    food_preferences=None,
    accommodation=None,
    transportation=None,
    **kwargs
):
    """Saves a generated itinerary to the database. Supports all optional metadata parameters safely."""
    conn = get_connection()
    cursor = conn.cursor()
    
    interests_str = json.dumps(interests) if isinstance(interests, (list, tuple)) else str(interests or "")
    food_pref_str = json.dumps(food_preferences) if isinstance(food_preferences, (list, tuple)) else str(food_preferences or "")
    itin_str = json.dumps(itinerary_json) if not isinstance(itinerary_json, str) else itinerary_json
    hotel_str = json.dumps(hotel_json) if not isinstance(hotel_json, str) else hotel_json
    rest_str = json.dumps(restaurants_json) if not isinstance(restaurants_json, str) else restaurants_json
    
    cursor.execute("""
    INSERT INTO trips (
        user_id, name, destination, duration_days, travelers, budget, interests,
        itinerary_json, hotel_json, restaurants_json, start_date, end_date,
        travel_style, food_preferences, accommodation, transportation
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        name,
        destination,
        int(duration_days or 3),
        int(travelers or 2),
        float(budget or 0.0),
        interests_str,
        itin_str,
        hotel_str,
        rest_str,
        str(start_date or ""),
        str(end_date or ""),
        str(travel_style or ""),
        food_pref_str,
        str(accommodation or ""),
        str(transportation or "")
    ))
    
    trip_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return trip_id

def get_user_trips(user_id):
    """Retrieves all trips saved by a specific user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trips WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_trip_by_id(trip_id):
    """Retrieves a specific trip by its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM trips WHERE id = ?", (trip_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def delete_trip(trip_id):
    """Deletes a trip from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM trips WHERE id = ?", (trip_id,))
    conn.commit()
    conn.close()

# Initialize database on module load
init_db()
