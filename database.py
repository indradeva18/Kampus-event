"""Database schema, connection management, and environment-based seeding."""

import os
import sqlite3
from pathlib import Path
from typing import Optional

from werkzeug.security import generate_password_hash


DEFAULT_EVENTS = [
    (
        "Seminar Nasional Cloud & Container Security",
        "Seminar",
        "2026-12-20",
        "Auditorium Gedung A",
        120,
        "Pengenalan arsitektur container aman, manajemen secret, dan prinsip Zero Trust untuk mahasiswa TI.",
        "OPEN",
    ),
    (
        "Workshop Praktis Docker & Hardening Flask",
        "Workshop",
        "2026-12-24",
        "Lab Komputasi Terpadu 2",
        40,
        "Latihan langsung membuat Dockerfile non-root, RBAC, dan audit keamanan aplikasi web.",
        "OPEN",
    ),
    (
        "Campus Cyber Defense Bootcamp",
        "Kompetisi",
        "2027-01-08",
        "Aula Fakultas Teknik",
        60,
        "Simulasi deteksi kerentanan aplikasi kampus dan penerapan kontrol keamanan defensif.",
        "OPEN",
    ),
]


def get_default_db_path() -> str:
    """Resolve SQLite database path from environment or local default."""
    env_path = os.environ.get("DATABASE_PATH", "").strip()
    if env_path:
        return env_path
    return str(Path(__file__).resolve().parent / "data" / "event_kampus.db")


def get_connection(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enabled."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _seed_user_from_env(
    conn: sqlite3.Connection,
    username_env: str,
    password_env: str,
    role: str,
    full_name: str,
) -> None:
    """Create initial account only if credentials are supplied via environment variables."""
    username = os.environ.get(username_env, "").strip()
    password = os.environ.get(password_env, "")
    if not username or not password:
        return

    existing = conn.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    ).fetchone()
    if existing:
        return

    conn.execute(
        """
        INSERT INTO users (username, password_hash, role, full_name)
        VALUES (?, ?, ?, ?)
        """,
        (username, generate_password_hash(password), role, full_name),
    )


def init_db(db_path: str) -> None:
    """Initialize SQLite tables, default events, and env-configured user accounts."""
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('ADMIN', 'USER')),
                full_name TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                event_date TEXT NOT NULL,
                location TEXT NOT NULL,
                quota INTEGER NOT NULL CHECK (quota > 0),
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN ('OPEN', 'CLOSED')) DEFAULT 'OPEN',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                nim TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                department TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                participant_id INTEGER NOT NULL,
                registered_by_user_id INTEGER,
                status TEXT NOT NULL CHECK (status IN ('REGISTERED', 'CANCELLED')) DEFAULT 'REGISTERED',
                registered_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (event_id, participant_id),
                FOREIGN KEY (event_id) REFERENCES events (id) ON DELETE CASCADE,
                FOREIGN KEY (participant_id) REFERENCES participants (id) ON DELETE CASCADE,
                FOREIGN KEY (registered_by_user_id) REFERENCES users (id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL DEFAULT (datetime('now')),
                username TEXT NOT NULL,
                role TEXT NOT NULL,
                action TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'DENIED')),
                ip_address TEXT NOT NULL,
                detail TEXT NOT NULL DEFAULT ''
            );
            """
        )

        event_count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        if event_count == 0:
            conn.executemany(
                """
                INSERT INTO events (title, category, event_date, location, quota, description, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                DEFAULT_EVENTS,
            )

        _seed_user_from_env(
            conn, "ADMIN_USERNAME", "ADMIN_PASSWORD", "ADMIN", "Administrator Event Kampus"
        )
        _seed_user_from_env(
            conn, "USER_USERNAME", "USER_PASSWORD", "USER", "Mahasiswa Peserta"
        )

        conn.commit()
    finally:
        conn.close()


def log_audit(
    conn: sqlite3.Connection,
    username: str,
    role: str,
    action: str,
    target: str,
    status: str,
    ip_address: Optional[str],
    detail: str = "",
) -> None:
    """Record security-relevant events for Zero Trust monitoring and auditing."""
    conn.execute(
        """
        INSERT INTO audit_logs (username, role, action, target, status, ip_address, detail)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username or "anonymous",
            role or "NONE",
            action,
            target,
            status,
            ip_address or "unknown",
            detail,
        ),
    )
    conn.commit()
