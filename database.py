"""
Database setup, connection helpers, and progress/streak utilities for CodeBase Tutor.
Uses Python's built-in sqlite3 module with row factory enabled.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone
from flask import g

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "codebase_tutor.db")


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_str() -> str:
    """Return the current UTC timestamp formatted as ISO-8601 (YYYY-MM-DDTHH:MM:SSZ)."""
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_cutoff_str(minutes: int) -> str:
    """Return a UTC ISO-8601 timestamp `minutes` in the past."""
    return (utc_now() - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc_str(value: str | None) -> datetime | None:
    """Parse a stored UTC timestamp string into an aware UTC datetime."""
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def get_db_path() -> str:
    """Return the active SQLite database file path."""
    return os.environ.get("CODEBASE_TUTOR_DB", DEFAULT_DB_PATH)


def get_db() -> sqlite3.Connection:
    """Get or create a request-scoped SQLite connection."""
    if "db" not in g:
        conn = sqlite3.connect(get_db_path(), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(_error: Exception | None = None) -> None:
    """Close the request-scoped SQLite connection at teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    """Create all required SQLite tables if they do not already exist."""
    db_path = get_db_path()
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15.0)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            bio TEXT DEFAULT '',
            preferred_language TEXT DEFAULT 'Python',
            streak_days INTEGER DEFAULT 0,
            last_active_date TEXT DEFAULT NULL,
            practice_runs INTEGER DEFAULT 0,
            role TEXT NOT NULL DEFAULT 'student',
            last_login_at TEXT DEFAULT NULL,
            last_seen_at TEXT DEFAULT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            level TEXT NOT NULL,
            language TEXT NOT NULL,
            icon_key TEXT NOT NULL,
            accent_color TEXT NOT NULL,
            display_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            slug TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            content_html TEXT NOT NULL,
            code_sample TEXT NOT NULL,
            playground_lang TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL DEFAULT 15,
            lesson_order INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
            UNIQUE (course_id, slug)
        );

        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            enrolled_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
            UNIQUE (user_id, course_id)
        );

        CREATE TABLE IF NOT EXISTS lesson_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            lesson_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            completed_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (lesson_id) REFERENCES lessons (id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
            UNIQUE (user_id, lesson_id)
        );

        CREATE TABLE IF NOT EXISTS tutorials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            read_minutes INTEGER NOT NULL DEFAULT 10,
            summary TEXT NOT NULL,
            content_html TEXT NOT NULL,
            code_example TEXT NOT NULL,
            playground_lang TEXT NOT NULL,
            practice_questions_json TEXT NOT NULL,
            display_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS quizzes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            course_slug TEXT DEFAULT NULL,
            questions_json TEXT NOT NULL,
            display_order INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            percentage INTEGER NOT NULL,
            attempted_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity_type TEXT NOT NULL,
            title TEXT NOT NULL,
            detail TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS login_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            login_at TEXT NOT NULL,
            ip_address TEXT DEFAULT '',
            user_agent TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            requested_by TEXT NOT NULL DEFAULT 'self',
            attempt_count INTEGER NOT NULL DEFAULT 0,
            expires_at TEXT NOT NULL,
            used_at TEXT DEFAULT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );
        """
    )

    # Safe, additive column migrations for existing databases
    existing_user_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()
    }
    if "role" not in existing_user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'student'")
    if "last_login_at" not in existing_user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN last_login_at TEXT DEFAULT NULL")
    if "last_seen_at" not in existing_user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN last_seen_at TEXT DEFAULT NULL")

    existing_prt_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(password_reset_tokens)").fetchall()
    }
    if "attempt_count" not in existing_prt_cols:
        conn.execute(
            "ALTER TABLE password_reset_tokens ADD COLUMN attempt_count INTEGER NOT NULL DEFAULT 0"
        )

    # Performance indexes (created safely after additive columns exist)
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);
        CREATE INDEX IF NOT EXISTS idx_users_last_seen_at ON users (last_seen_at);
        CREATE INDEX IF NOT EXISTS idx_login_logs_user_id ON login_logs (user_id);
        CREATE INDEX IF NOT EXISTS idx_login_logs_login_at ON login_logs (login_at);
        CREATE INDEX IF NOT EXISTS idx_enrollments_user_id ON enrollments (user_id);
        CREATE INDEX IF NOT EXISTS idx_lesson_progress_user_course ON lesson_progress (user_id, course_id);
        CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_user_id ON password_reset_tokens (user_id);
        CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_expires_at ON password_reset_tokens (expires_at);
        """
    )
    conn.commit()
    conn.close()


def touch_user_streak(db: sqlite3.Connection, user_id: int) -> int:
    """Update a student's daily learning streak and return the updated streak count."""
    row = db.execute(
        "SELECT streak_days, last_active_date FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if not row:
        return 0

    today_str = date.today().isoformat()
    yesterday_str = (date.today() - timedelta(days=1)).isoformat()
    last_active = row["last_active_date"]
    current_streak = row["streak_days"] or 0

    if last_active == today_str:
        return current_streak
    if last_active == yesterday_str:
        new_streak = current_streak + 1
    else:
        new_streak = 1

    db.execute(
        "UPDATE users SET streak_days = ?, last_active_date = ? WHERE id = ?",
        (new_streak, today_str, user_id),
    )
    return new_streak


def log_activity(
    db: sqlite3.Connection,
    user_id: int,
    activity_type: str,
    title: str,
    detail: str = "",
) -> None:
    """Insert an activity log entry and refresh the user's streak."""
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.execute(
        """
        INSERT INTO activities (user_id, activity_type, title, detail, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, activity_type, title, detail, now_iso),
    )
    touch_user_streak(db, user_id)


def record_login_event(
    db: sqlite3.Connection,
    user_id: int,
    ip_address: str = "",
    user_agent: str = "",
) -> str:
    """Insert a login_logs entry and update last_login_at and last_seen_at in UTC."""
    now_utc = utc_now_str()
    db.execute(
        """
        INSERT INTO login_logs (user_id, login_at, ip_address, user_agent)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, now_utc, (ip_address or "")[:64], (user_agent or "")[:255]),
    )
    db.execute(
        """
        UPDATE users
        SET last_login_at = ?, last_seen_at = ?
        WHERE id = ?
        """,
        (now_utc, now_utc, user_id),
    )
    return now_utc


def touch_user_last_seen(
    db: sqlite3.Connection,
    user_id: int,
    current_last_seen: str | None = None,
    min_interval_seconds: int = 60,
) -> bool:
    """Update users.last_seen_at if it has never been set or is older than the throttle window."""
    now_dt = utc_now()
    last_dt = parse_utc_str(current_last_seen)
    if last_dt is not None and (now_dt - last_dt).total_seconds() < min_interval_seconds:
        return False
    now_utc = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    db.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (now_utc, user_id))
    db.commit()
    return True


def _hash_reset_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of a raw password reset token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_password_reset_token(
    db: sqlite3.Connection,
    user_id: int,
    ttl_minutes: int = 20,
    requested_by: str = "self",
) -> str:
    """
    Create a single-use, expiring password reset token for a user.
    Only the SHA-256 hash is stored in SQLite; the raw token is returned once.
    """
    now_dt = utc_now()
    now_utc = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    expires_utc = (now_dt + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Invalidate any prior unused reset tokens for this user
    db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
        (now_utc, user_id),
    )

    raw_token = secrets.token_urlsafe(32)
    db.execute(
        """
        INSERT INTO password_reset_tokens (
            user_id, token_hash, requested_by, expires_at, created_at
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, _hash_reset_token(raw_token), requested_by[:64], expires_utc, now_utc),
    )
    return raw_token


def verify_password_reset_token(db: sqlite3.Connection, raw_token: str) -> sqlite3.Row | None:
    """Return the matching user/token row if the token exists, is unused, and has not expired."""
    if not raw_token:
        return None
    row = db.execute(
        """
        SELECT
            prt.id AS token_id,
            prt.user_id,
            prt.expires_at,
            u.full_name,
            u.email
        FROM password_reset_tokens prt
        JOIN users u ON u.id = prt.user_id
        WHERE prt.token_hash = ? AND prt.used_at IS NULL
        """,
        (_hash_reset_token(raw_token),),
    ).fetchone()
    if row is None:
        return None

    expires_dt = parse_utc_str(row["expires_at"])
    if expires_dt is None or utc_now() > expires_dt:
        return None
    return row


def consume_password_reset_token(db: sqlite3.Connection, user_id: int) -> None:
    """Mark all unused password reset tokens for the user as consumed."""
    db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
        (utc_now_str(), user_id),
    )


def create_password_reset_otp(
    db: sqlite3.Connection,
    user_id: int,
    ttl_minutes: int = 10,
    requested_by: str = "self_otp",
) -> str:
    """
    Create a single-use, salted 6-digit email verification code (OTP) for password reset.
    Only the salted SHA-256 digest (`salt$digest`) is stored in SQLite.
    """
    now_dt = utc_now()
    now_utc = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    expires_utc = (now_dt + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.execute(
        "UPDATE password_reset_tokens SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
        (now_utc, user_id),
    )

    otp_code = f"{secrets.randbelow(1_000_000):06d}"
    salt = secrets.token_hex(8)
    digest = hashlib.sha256(f"{salt}:{otp_code}".encode("utf-8")).hexdigest()
    db.execute(
        """
        INSERT INTO password_reset_tokens (
            user_id, token_hash, requested_by, attempt_count, expires_at, created_at
        )
        VALUES (?, ?, ?, 0, ?, ?)
        """,
        (user_id, f"{salt}${digest}", requested_by[:64], expires_utc, now_utc),
    )
    return otp_code


def verify_password_reset_otp(
    db: sqlite3.Connection,
    user_id: int,
    otp_code: str,
    max_attempts: int = 5,
) -> tuple[bool, str | None]:
    """
    Verify the latest unused 6-digit OTP for `user_id` with expiry and brute-force limits.
    Returns (True, None) when valid, or (False, error_message) otherwise.
    """
    row = db.execute(
        """
        SELECT id, token_hash, expires_at, attempt_count
        FROM password_reset_tokens
        WHERE user_id = ? AND used_at IS NULL
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id,),
    ).fetchone()
    if row is None or "$" not in row["token_hash"]:
        return False, "Invalid or expired verification code. Please request a new code."

    expires_dt = parse_utc_str(row["expires_at"])
    if expires_dt is None or utc_now() > expires_dt:
        db.execute(
            "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
            (utc_now_str(), row["id"]),
        )
        db.commit()
        return False, "Verification code has expired. Please request a new code."

    if row["attempt_count"] >= max_attempts:
        db.execute(
            "UPDATE password_reset_tokens SET used_at = ? WHERE id = ?",
            (utc_now_str(), row["id"]),
        )
        db.commit()
        return False, "Too many incorrect attempts. Please request a new verification code."

    salt, expected_digest = row["token_hash"].split("$", 1)
    actual_digest = hashlib.sha256(f"{salt}:{otp_code.strip()}".encode("utf-8")).hexdigest()
    if hmac.compare_digest(expected_digest, actual_digest):
        return True, None

    next_attempts = row["attempt_count"] + 1
    if next_attempts >= max_attempts:
        db.execute(
            "UPDATE password_reset_tokens SET attempt_count = ?, used_at = ? WHERE id = ?",
            (next_attempts, utc_now_str(), row["id"]),
        )
        db.commit()
        return False, "Too many incorrect attempts. Please request a new verification code."

    db.execute(
        "UPDATE password_reset_tokens SET attempt_count = ? WHERE id = ?",
        (next_attempts, row["id"]),
    )
    db.commit()
    return False, "Invalid verification code. Please check your email and try again."
