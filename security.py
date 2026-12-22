"""Security utilities: Authentication, RBAC, CSRF protection, and HTTP headers."""

import hmac
import secrets
from functools import wraps
from typing import Callable
from urllib.parse import urlparse

from flask import abort, g, redirect, render_template, request, session, url_for

from database import log_audit


def get_csrf_token() -> str:
    """Retrieve or generate a per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Validate CSRF token on state-changing POST requests."""
    session_token = session.get("_csrf_token", "")
    form_token = request.form.get("csrf_token", "")
    if not session_token or not form_token or not hmac.compare_digest(session_token, form_token):
        abort(400, description="Permintaan tidak valid (CSRF token tidak cocok).")


def is_safe_redirect_url(target: str) -> bool:
    """Allow only local relative redirect paths to prevent open redirect attacks."""
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/") and not target.startswith("//")


def login_required(view_func: Callable) -> Callable:
    """Require an authenticated user session before accessing a route."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            next_path = request.path if request.method == "GET" else ""
            if is_safe_redirect_url(next_path):
                return redirect(url_for("login", next=next_path))
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles: str) -> Callable:
    """Enforce Role-Based Access Control (RBAC) and log denied attempts."""

    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            role = session.get("role", "NONE")
            if role not in allowed_roles:
                log_audit(
                    g.db,
                    username=session.get("username", "anonymous"),
                    role=role,
                    action="ACCESS_CONTROL",
                    target=request.path,
                    status="DENIED",
                    ip_address=request.remote_addr,
                    detail=f"Membutuhkan role {', '.join(allowed_roles)}, dimiliki {role}",
                )
                return (
                    render_template(
                        "403.html",
                        required_roles=", ".join(allowed_roles),
                        current_role=role,
                        requested_path=request.path,
                    ),
                    403,
                )
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


def apply_security_headers(response):
    """Attach defensive HTTP security headers to every response."""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "style-src 'self'; "
        "script-src 'self'; "
        "img-src 'self' data:; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    if session.get("user_id"):
        response.headers["Cache-Control"] = "no-store"
    return response
