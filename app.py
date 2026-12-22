"""Sistem Event Kampus - Secure Containerized Flask Application."""

import os
import secrets
import sqlite3
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database import get_connection, get_default_db_path, init_db, log_audit
from security import (
    apply_security_headers,
    get_csrf_token,
    is_safe_redirect_url,
    login_required,
    role_required,
    validate_csrf,
)


def _resolve_secret_key() -> str:
    """Load Flask secret key from environment or generate an ephemeral runtime key."""
    env_key = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if env_key:
        return env_key
    return secrets.token_hex(32)


def _validate_event_form(form: Dict[str, Any]) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Validate and sanitize event form fields."""
    title = form.get("title", "").strip()
    category = form.get("category", "").strip()
    event_date = form.get("event_date", "").strip()
    location = form.get("location", "").strip()
    description = form.get("description", "").strip()
    status = form.get("status", "OPEN").strip().upper()
    quota_raw = form.get("quota", "").strip()

    if not all([title, category, event_date, location, quota_raw]):
        return None, "Judul, kategori, tanggal, lokasi, dan kuota wajib diisi."
    if status not in ("OPEN", "CLOSED"):
        return None, "Status event tidak valid."
    try:
        quota = int(quota_raw)
        if quota <= 0 or quota > 10000:
            return None, "Kuota harus berupa angka antara 1 sampai 10.000."
    except ValueError:
        return None, "Kuota harus berupa angka."

    return {
        "title": title,
        "category": category,
        "event_date": event_date,
        "location": location,
        "quota": quota,
        "description": description,
        "status": status,
    }, None


def _get_registered_count(conn: sqlite3.Connection, event_id: int) -> int:
    """Count active registrations for an event."""
    return conn.execute(
        "SELECT COUNT(*) FROM registrations WHERE event_id = ? AND status = 'REGISTERED'",
        (event_id,),
    ).fetchone()[0]


def _register_participant_to_event(
    conn: sqlite3.Connection, event_id: int, participant_id: int, actor_user_id: int
) -> tuple[bool, str]:
    """Register or re-activate a participant for an event while enforcing quota."""
    event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not event:
        return False, "Event tidak ditemukan."
    if event["status"] != "OPEN":
        return False, "Pendaftaran untuk event ini sudah ditutup."

    existing = conn.execute(
        "SELECT * FROM registrations WHERE event_id = ? AND participant_id = ?",
        (event_id, participant_id),
    ).fetchone()
    if existing and existing["status"] == "REGISTERED":
        return False, "Peserta sudah terdaftar pada event ini."

    current_count = _get_registered_count(conn, event_id)
    if current_count >= event["quota"]:
        return False, "Kuota peserta untuk event ini sudah penuh."

    if existing:
        conn.execute(
            """
            UPDATE registrations
            SET status = 'REGISTERED', registered_by_user_id = ?, registered_at = datetime('now')
            WHERE id = ?
            """,
            (actor_user_id, existing["id"]),
        )
    else:
        conn.execute(
            """
            INSERT INTO registrations (event_id, participant_id, registered_by_user_id, status)
            VALUES (?, ?, ?, 'REGISTERED')
            """,
            (event_id, participant_id, actor_user_id),
        )
    conn.commit()
    return True, "Pendaftaran event berhasil disimpan."


def _upsert_participant_and_register(
    conn: sqlite3.Connection,
    user_id: int,
    event_id: int,
    form: Dict[str, Any],
) -> tuple[bool, str, str]:
    """Save or update student biodata and register them for the selected event."""
    name = form.get("name", "").strip()
    nim = form.get("nim", "").strip()
    email = form.get("email", "").strip()
    department = form.get("department", "").strip()

    if not all([name, nim, email, department]):
        return False, "Lengkapi biodata: Nama, NIM, Email Pribadi, dan Jurusan wajib diisi.", "warning"

    participant = conn.execute(
        "SELECT * FROM participants WHERE user_id = ?", (user_id,)
    ).fetchone()

    existing_nim = conn.execute(
        "SELECT id FROM participants WHERE nim = ?", (nim,)
    ).fetchone()
    if existing_nim and (not participant or existing_nim["id"] != participant["id"]):
        return False, "NIM tersebut sudah digunakan oleh peserta lain.", "danger"

    if participant:
        conn.execute(
            """
            UPDATE participants
            SET nim = ?, name = ?, email = ?, department = ?
            WHERE id = ?
            """,
            (nim, name, email, department, participant["id"]),
        )
        conn.commit()
        participant_id = participant["id"]
    else:
        cursor = conn.execute(
            """
            INSERT INTO participants (user_id, nim, name, email, department)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, nim, name, email, department),
        )
        conn.commit()
        participant_id = cursor.lastrowid

    ok, message = _register_participant_to_event(conn, event_id, participant_id, user_id)
    return ok, message, ("success" if ok else "warning")


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Application factory for Sistem Event Kampus."""
    load_dotenv(override=False)

    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=_resolve_secret_key(),
        DATABASE_PATH=get_default_db_path(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    init_db(app.config["DATABASE_PATH"])

    @app.before_request
    def open_db() -> None:
        g.db = get_connection(app.config["DATABASE_PATH"])

    @app.teardown_request
    def close_db(exception: Optional[BaseException] = None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.after_request
    def add_headers(response):
        return apply_security_headers(response)

    @app.context_processor
    def inject_template_globals() -> Dict[str, Any]:
        return {
            "csrf_token": get_csrf_token,
            "current_user": {
                "id": session.get("user_id"),
                "username": session.get("username"),
                "role": session.get("role"),
                "full_name": session.get("full_name"),
            },
        }

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "sistem-event-kampus"}), 200

    @app.route("/")
    def index():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user_id"):
            return redirect(url_for("dashboard"))

        next_url = request.args.get("next", "")
        if request.method == "POST":
            validate_csrf()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            posted_next = request.form.get("next", "").strip()

            user = g.db.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                session["full_name"] = user["full_name"]
                get_csrf_token()

                log_audit(
                    g.db,
                    username=user["username"],
                    role=user["role"],
                    action="LOGIN",
                    target="/login",
                    status="SUCCESS",
                    ip_address=request.remote_addr,
                    detail="Autentikasi berhasil",
                )
                flash(f"Selamat datang, {user['full_name']} ({user['role']}).", "success")
                if is_safe_redirect_url(posted_next):
                    return redirect(posted_next)
                return redirect(url_for("dashboard"))

            log_audit(
                g.db,
                username=username or "unknown",
                role="NONE",
                action="LOGIN",
                target="/login",
                status="FAILED",
                ip_address=request.remote_addr,
                detail="Username atau password tidak valid",
            )
            flash("Username atau password salah.", "danger")
            next_url = posted_next

        users_seeded = g.db.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0
        return render_template("login.html", next_url=next_url, users_seeded=users_seeded)

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        validate_csrf()
        log_audit(
            g.db,
            username=session.get("username", "unknown"),
            role=session.get("role", "NONE"),
            action="LOGOUT",
            target="/logout",
            status="SUCCESS",
            ip_address=request.remote_addr,
            detail="User keluar dari sesi",
        )
        session.clear()
        flash("Anda telah keluar dari sistem.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        search = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()

        query = """
            SELECT
                e.*,
                COALESCE(SUM(CASE WHEN r.status = 'REGISTERED' THEN 1 ELSE 0 END), 0) AS registered_count
            FROM events e
            LEFT JOIN registrations r ON e.id = r.event_id
            WHERE 1 = 1
        """
        params = []
        if search:
            query += " AND (e.title LIKE ? OR e.location LIKE ? OR e.description LIKE ?)"
            like_val = f"%{search}%"
            params.extend([like_val, like_val, like_val])
        if category:
            query += " AND e.category = ?"
            params.append(category)

        query += " GROUP BY e.id ORDER BY e.event_date ASC, e.id DESC"
        events = g.db.execute(query, params).fetchall()

        categories = [
            row["category"]
            for row in g.db.execute("SELECT DISTINCT category FROM events ORDER BY category").fetchall()
        ]
        stats = {
            "total_events": g.db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
            "open_events": g.db.execute("SELECT COUNT(*) FROM events WHERE status = 'OPEN'").fetchone()[0],
            "total_participants": g.db.execute("SELECT COUNT(*) FROM participants").fetchone()[0],
            "total_registrations": g.db.execute(
                "SELECT COUNT(*) FROM registrations WHERE status = 'REGISTERED'"
            ).fetchone()[0],
        }

        my_participant = g.db.execute(
            "SELECT * FROM participants WHERE user_id = ?", (session["user_id"],)
        ).fetchone()
        my_registered_event_ids = set()
        my_registrations = []
        if my_participant:
            my_registrations = g.db.execute(
                """
                SELECT r.id AS registration_id, r.status AS reg_status, r.registered_at,
                       e.id AS event_id, e.title, e.event_date, e.location, e.category
                FROM registrations r
                JOIN events e ON e.id = r.event_id
                WHERE r.participant_id = ? AND r.status = 'REGISTERED'
                ORDER BY e.event_date ASC
                """,
                (my_participant["id"],),
            ).fetchall()
            my_registered_event_ids = {row["event_id"] for row in my_registrations}

        return render_template(
            "dashboard.html",
            events=events,
            categories=categories,
            selected_category=category,
            search=search,
            stats=stats,
            my_participant=my_participant,
            my_registrations=my_registrations,
            my_registered_event_ids=my_registered_event_ids,
        )

    @app.route("/events/<int:event_id>")
    @login_required
    def event_detail(event_id: int):
        event = g.db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if not event:
            abort(404)

        registered_count = _get_registered_count(g.db, event_id)
        my_participant = g.db.execute(
            "SELECT * FROM participants WHERE user_id = ?", (session["user_id"],)
        ).fetchone()
        is_registered = False
        if my_participant:
            reg = g.db.execute(
                """
                SELECT id FROM registrations
                WHERE event_id = ? AND participant_id = ? AND status = 'REGISTERED'
                """,
                (event_id, my_participant["id"]),
            ).fetchone()
            is_registered = reg is not None

        registrants = []
        if session.get("role") == "ADMIN":
            registrants = g.db.execute(
                """
                SELECT r.id AS registration_id, r.registered_at, r.status,
                       p.nim, p.name, p.email, p.department
                FROM registrations r
                JOIN participants p ON p.id = r.participant_id
                WHERE r.event_id = ? AND r.status = 'REGISTERED'
                ORDER BY r.registered_at DESC
                """,
                (event_id,),
            ).fetchall()

        return render_template(
            "event_detail.html",
            event=event,
            registered_count=registered_count,
            my_participant=my_participant,
            is_registered=is_registered,
            registrants=registrants,
        )

    @app.route("/events/<int:event_id>/register", methods=["POST"])
    @login_required
    @role_required("USER")
    def register_self(event_id: int):
        validate_csrf()
        ok, message, flash_cat = _upsert_participant_and_register(
            g.db, session["user_id"], event_id, request.form
        )
        log_audit(
            g.db,
            username=session["username"],
            role=session["role"],
            action="SELF_REGISTER_EVENT",
            target=f"/events/{event_id}/register",
            status="SUCCESS" if ok else "FAILED",
            ip_address=request.remote_addr,
            detail=message,
        )
        flash(message, flash_cat)
        return redirect(url_for("event_detail", event_id=event_id))

    @app.route("/events/<int:event_id>/cancel", methods=["POST"])
    @login_required
    @role_required("USER")
    def cancel_self_registration(event_id: int):
        validate_csrf()
        participant = g.db.execute(
            "SELECT * FROM participants WHERE user_id = ?", (session["user_id"],)
        ).fetchone()
        if participant:
            g.db.execute(
                """
                UPDATE registrations
                SET status = 'CANCELLED'
                WHERE event_id = ? AND participant_id = ? AND status = 'REGISTERED'
                """,
                (event_id, participant["id"]),
            )
            g.db.commit()
            log_audit(
                g.db,
                username=session["username"],
                role=session["role"],
                action="CANCEL_REGISTRATION",
                target=f"/events/{event_id}/cancel",
                status="SUCCESS",
                ip_address=request.remote_addr,
                detail="Membatalkan pendaftaran event",
            )
            flash("Pendaftaran event dibatalkan.", "info")
        return redirect(url_for("dashboard"))

    @app.route("/admin")
    @login_required
    @role_required("ADMIN")
    def admin_console():
        events = g.db.execute(
            """
            SELECT
                e.*,
                COALESCE(SUM(CASE WHEN r.status = 'REGISTERED' THEN 1 ELSE 0 END), 0) AS registered_count
            FROM events e
            LEFT JOIN registrations r ON e.id = r.event_id
            GROUP BY e.id
            ORDER BY e.event_date ASC, e.id DESC
            """
        ).fetchall()

        return render_template("admin.html", events=events)

    @app.route("/admin/events/new", methods=["GET", "POST"])
    @login_required
    @role_required("ADMIN")
    def admin_create_event():
        if request.method == "POST":
            validate_csrf()
            data, error = _validate_event_form(request.form)
            if error:
                flash(error, "danger")
                return render_template("event_form.html", mode="create", event=request.form)

            cursor = g.db.execute(
                """
                INSERT INTO events (title, category, event_date, location, quota, description, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["title"],
                    data["category"],
                    data["event_date"],
                    data["location"],
                    data["quota"],
                    data["description"],
                    data["status"],
                ),
            )
            g.db.commit()
            log_audit(
                g.db,
                username=session["username"],
                role=session["role"],
                action="CREATE_EVENT",
                target=f"/admin/events/{cursor.lastrowid}",
                status="SUCCESS",
                ip_address=request.remote_addr,
                detail=data["title"],
            )
            flash("Event baru berhasil ditambahkan.", "success")
            return redirect(url_for("admin_console"))

        return render_template("event_form.html", mode="create", event={})

    @app.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
    @login_required
    @role_required("ADMIN")
    def admin_edit_event(event_id: int):
        event = g.db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if not event:
            abort(404)

        if request.method == "POST":
            validate_csrf()
            data, error = _validate_event_form(request.form)
            if error:
                flash(error, "danger")
                return render_template("event_form.html", mode="edit", event=event)

            g.db.execute(
                """
                UPDATE events
                SET title = ?, category = ?, event_date = ?, location = ?,
                    quota = ?, description = ?, status = ?
                WHERE id = ?
                """,
                (
                    data["title"],
                    data["category"],
                    data["event_date"],
                    data["location"],
                    data["quota"],
                    data["description"],
                    data["status"],
                    event_id,
                ),
            )
            g.db.commit()
            log_audit(
                g.db,
                username=session["username"],
                role=session["role"],
                action="UPDATE_EVENT",
                target=f"/admin/events/{event_id}",
                status="SUCCESS",
                ip_address=request.remote_addr,
                detail=data["title"],
            )
            flash("Data event berhasil diperbarui.", "success")
            return redirect(url_for("admin_console"))

        return render_template("event_form.html", mode="edit", event=event)

    @app.route("/admin/events/<int:event_id>/delete", methods=["POST"])
    @login_required
    @role_required("ADMIN")
    def admin_delete_event(event_id: int):
        validate_csrf()
        event = g.db.execute("SELECT title FROM events WHERE id = ?", (event_id,)).fetchone()
        if not event:
            abort(404)

        g.db.execute("DELETE FROM events WHERE id = ?", (event_id,))
        g.db.commit()
        log_audit(
            g.db,
            username=session["username"],
            role=session["role"],
            action="DELETE_EVENT",
            target=f"/admin/events/{event_id}",
            status="SUCCESS",
            ip_address=request.remote_addr,
            detail=event["title"],
        )
        flash("Event berhasil dihapus.", "info")
        return redirect(url_for("admin_console"))

    @app.route("/admin/audit-logs")
    @login_required
    @role_required("ADMIN")
    def admin_audit_logs():
        status_filter = request.args.get("status", "").strip().upper()
        query = "SELECT * FROM audit_logs"
        params = []
        if status_filter in ("SUCCESS", "FAILED", "DENIED"):
            query += " WHERE status = ?"
            params.append(status_filter)
        query += " ORDER BY id DESC LIMIT 100"
        logs = g.db.execute(query, params).fetchall()
        return render_template("audit_logs.html", logs=logs, status_filter=status_filter)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
