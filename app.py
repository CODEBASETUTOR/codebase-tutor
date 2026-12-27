"""
Main Flask application entrypoint for CodeBase Tutor – Learn Coding Smartly.
Initializes SQLite tables, seeds sample courses/tutorials/quizzes, and registers blueprints.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime
import click
from flask import Flask, g, render_template, request, session
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash

from database import (
    close_db,
    get_db,
    get_db_path,
    init_db,
    parse_utc_str,
    touch_user_last_seen,
)
from routes.admin import admin_bp
from routes.api import api_bp
from routes.auth import auth_bp
from routes.main import main_bp
from seed_data import seed_database


def ensure_admin_from_env() -> None:
    """Create or promote/reset an admin account on startup using environment variables."""
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    admin_name = os.environ.get("ADMIN_NAME", "Administrator").strip() or "Administrator"

    if not admin_email or not admin_password:
        return

    conn = sqlite3.connect(get_db_path(), timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        pw_hash = generate_password_hash(admin_password)
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (admin_email,)
        ).fetchone()
        if existing is not None:
            conn.execute(
                "UPDATE users SET role = 'admin', password_hash = ? WHERE id = ?",
                (pw_hash, existing["id"]),
            )
        else:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                """
                INSERT INTO users (
                    full_name, email, password_hash, bio, preferred_language,
                    streak_days, last_active_date, practice_runs, role, created_at
                )
                VALUES (?, ?, ?, '', 'Python', 1, ?, 0, 'admin', ?)
                """,
                (
                    admin_name,
                    admin_email,
                    pw_hash,
                    date.today().isoformat(),
                    now_str,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def create_app() -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "CODEBASE_TUTOR_SECRET",
        "codebase-tutor-dev-secret-change-in-production",
    )
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if os.environ.get("SESSION_COOKIE_SECURE", "").lower() == "true":
        app.config["SESSION_COOKIE_SECURE"] = True
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    init_db()
    seed_database()
    ensure_admin_from_env()

    app.teardown_appcontext(close_db)

    @app.before_request
    def load_logged_in_user() -> None:
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            db = get_db()
            g.user = db.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if g.user is not None and request.endpoint != "static":
                touch_user_last_seen(
                    db,
                    g.user["id"],
                    current_last_seen=g.user["last_seen_at"],
                    min_interval_seconds=60,
                )

    @app.template_filter("format_utc")
    def format_utc_filter(value: str | None) -> str:
        """Format a stored UTC timestamp string into readable UTC text."""
        if not value:
            return "—"
        parsed = parse_utc_str(value)
        if parsed is not None:
            return parsed.strftime("%Y-%m-%d %H:%M UTC")
        return value

    @app.context_processor
    def inject_globals():
        return {
            "current_user": g.get("user", None),
        }

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    @app.cli.command("create-admin")
    @click.option(
        "--email",
        prompt="Existing user email",
        help="Email address of an existing registered user to promote to admin.",
    )
    def create_admin_command(email: str) -> None:
        """Securely promote an existing registered account to admin."""
        normalized_email = email.strip().lower()
        if not normalized_email:
            click.echo("Error: Email address is required.", err=True)
            raise SystemExit(1)

        conn = sqlite3.connect(get_db_path())
        conn.row_factory = sqlite3.Row
        try:
            user = conn.execute(
                "SELECT id, full_name, email, role FROM users WHERE email = ?",
                (normalized_email,),
            ).fetchone()
            if user is None:
                click.echo(
                    f"Error: No account found for '{normalized_email}'. "
                    "Please register the account first before promoting.",
                    err=True,
                )
                raise SystemExit(1)

            if user["role"] == "admin":
                click.echo(f"Account '{user['email']}' is already an admin.")
                return

            click.echo(
                f"Account found: {user['full_name']} <{user['email']}> (role: {user['role']})"
            )
            click.confirm(
                f"Promote '{user['email']}' to admin?",
                default=False,
                abort=True,
            )
            conn.execute(
                "UPDATE users SET role = 'admin' WHERE id = ?",
                (user["id"],),
            )
            conn.commit()
            click.echo(f"Success: '{user['email']}' has been promoted to admin.")
        finally:
            conn.close()

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug_mode = os.environ.get("FLASK_DEBUG", "true").lower() in ("1", "true", "yes")
    app.run(debug=debug_mode, host="0.0.0.0" if os.environ.get("PORT") else "127.0.0.1", port=port)
