"""
Authentication, student dashboard, and user profile routes for CodeBase Tutor.
Uses Werkzeug password hashing and Flask signed session cookies.
"""

from __future__ import annotations

import html
import json
import os
import re
import smtplib
import urllib.error
import urllib.request
import uuid
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import (
    consume_password_reset_token,
    create_password_reset_otp,
    get_db,
    log_activity,
    record_login_event,
    touch_user_streak,
    verify_password_reset_otp,
    verify_password_reset_token,
)

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_password_strength(password: str) -> str | None:
    """Validate minimum length and character mix for student passwords."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must include at least one letter and one number."
    return None


def login_required(view):
    """Redirect unauthenticated users to the login page while preserving next URL."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to access your learning dashboard.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def _is_safe_next_url(target: str | None) -> bool:
    """Allow only relative internal redirects to prevent open redirects."""
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new student account with password validation."""
    if g.user is not None:
        return redirect(url_for("auth.dashboard"))

    form_data = {"full_name": "", "email": "", "preferred_language": "Python"}
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        preferred_language = request.form.get("preferred_language", "Python").strip() or "Python"

        form_data = {
            "full_name": full_name,
            "email": email,
            "preferred_language": preferred_language,
        }

        error = None
        if len(full_name) < 2:
            error = "Please enter your full name (at least 2 characters)."
        elif not EMAIL_REGEX.match(email):
            error = "Please enter a valid email address."
        else:
            pwd_err = validate_password_strength(password)
            if pwd_err:
                error = pwd_err
            elif password != confirm_password:
                error = "Passwords do not match."

        db = get_db()
        if error is None:
            existing = db.execute(
                "SELECT id FROM users WHERE email = ?", (email,)
            ).fetchone()
            if existing:
                error = "An account with that email already exists. Please sign in."

        if error is None:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur = db.execute(
                """
                INSERT INTO users (
                    full_name, email, password_hash, bio, preferred_language,
                    streak_days, last_active_date, practice_runs, created_at
                )
                VALUES (?, ?, ?, '', ?, 1, ?, 0, ?)
                """,
                (
                    full_name,
                    email,
                    generate_password_hash(password),
                    preferred_language,
                    date.today().isoformat(),
                    now_str,
                ),
            )
            user_id = cur.lastrowid
            log_activity(
                db,
                user_id,
                "account",
                "Joined CodeBase Tutor",
                f"Selected {preferred_language} as primary focus",
            )
            db.commit()

            session.clear()
            session["user_id"] = user_id
            flash(f"Welcome to CodeBase Tutor, {full_name}! Your account is ready.", "success")
            return redirect(url_for("auth.dashboard"))

        flash(error, "danger")

    return render_template("register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing student and start a secure session."""
    if g.user is not None:
        return redirect(url_for("auth.dashboard"))

    email_val = request.args.get("email", "").strip().lower()
    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        email_val = email

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password. Please try again.", "danger")
        else:
            session.clear()
            session["user_id"] = user["id"]
            touch_user_streak(db, user["id"])
            record_login_event(
                db,
                user["id"],
                ip_address=request.remote_addr or "",
                user_agent=request.headers.get("User-Agent", ""),
            )
            db.commit()
            flash(f"Welcome back, {user['full_name']}!", "success")
            if _is_safe_next_url(next_url):
                return redirect(next_url)
            if user["role"] == "admin":
                return redirect(url_for("admin.dashboard"))
            return redirect(url_for("auth.dashboard"))

    return render_template("login.html", email_val=email_val, next_url=next_url)


DEFAULT_RESEND_FROM = "CodeBase Support <onboarding@resend.dev>"


def _is_smtp_configured() -> bool:
    """Return True when Resend HTTPS API or SMTP email delivery is configured."""
    return bool(
        os.environ.get("RESEND_API_KEY", "").strip()
        or os.environ.get("SMTP_HOST", "").strip()
    )


def _send_otp_via_resend(
    api_key: str,
    recipient_email: str,
    subject: str,
    plain_body: str,
    html_body: str,
) -> bool:
    """Send a password reset OTP email via the Resend HTTPS REST API (port 443)."""
    from_addr = (
        os.environ.get("RESEND_FROM", DEFAULT_RESEND_FROM).strip()
        or DEFAULT_RESEND_FROM
    )
    payload = {
        "from": from_addr,
        "to": [recipient_email],
        "subject": subject,
        "text": plain_body,
        "html": html_body,
    }
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "codebase-tutor-resend-urllib",
            "Idempotency-Key": str(uuid.uuid4()),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        current_app.logger.error(
            "Resend API returned HTTP %s while sending OTP email: %s",
            exc.code,
            err_body,
        )
        return False
    except Exception:
        current_app.logger.exception("Failed to send OTP email via Resend API.")
        return False


def _send_otp_email(recipient_email: str, full_name: str, otp_code: str) -> bool:
    """Send a 6-digit password reset verification code via Resend API or SMTP."""
    subject = "Your CodeBase Tutor Password Reset Code"
    plain_body = (
        f"Hello {full_name},\n\n"
        "We received a request to reset your CodeBase Tutor password.\n"
        f"Your 6-digit verification code is: {otp_code}\n\n"
        "Enter this code on the verification page within 10 minutes to set a new password.\n"
        "If you did not request this, you can safely ignore this email.\n"
    )
    safe_name = html.escape(full_name)
    safe_otp = html.escape(otp_code)
    html_body = f"""
        <div style="font-family:Inter,Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;background:#0b1124;color:#f8fafc;border-radius:12px;">
          <h2 style="margin:0 0 12px;color:#c4b5fd;">CodeBase Tutor Verification Code</h2>
          <p style="color:#cbd5e1;line-height:1.5;">Hello {safe_name},</p>
          <p style="color:#cbd5e1;line-height:1.5;">
            Enter the 6-digit verification code below within <strong>10 minutes</strong> to reset your password:
          </p>
          <div style="margin:22px 0;padding:16px;text-align:center;background:#161f42;border:1px solid #7c3aed;border-radius:10px;">
            <span style="font-family:'JetBrains Mono',Consolas,monospace;font-size:28px;font-weight:800;letter-spacing:6px;color:#38bdf8;">{safe_otp}</span>
          </div>
          <p style="color:#94a3b8;font-size:13px;">
            Do not share this code with anyone. If you did not request a password reset, you can safely ignore this email.
          </p>
        </div>
        """

    resend_api_key = os.environ.get("RESEND_API_KEY", "").strip()
    if resend_api_key:
        return _send_otp_via_resend(
            resend_api_key, recipient_email, subject, plain_body, html_body
        )

    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        return False

    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError:
        port = 587

    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("SMTP_FROM", "").strip() or smtp_user or "noreply@codebasetutor.edu"
    use_ssl = os.environ.get("SMTP_USE_SSL", "").lower() in ("1", "true", "yes")
    use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient_email
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    try:
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=10) as server:
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=10) as server:
                if use_tls:
                    server.starttls()
                if smtp_user and smtp_password:
                    server.login(smtp_user, smtp_password)
                server.send_message(msg)
        return True
    except Exception:
        current_app.logger.exception("Failed to send password reset verification code.")
        return False


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Send a 6-digit email verification code (OTP) to reset a student's password."""
    if g.user is not None:
        return redirect(url_for("auth.dashboard"))

    email_val = ""
    smtp_configured = _is_smtp_configured()

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        email_val = email

        if not EMAIL_REGEX.match(email):
            flash("Please enter a valid email address.", "danger")
        elif not smtp_configured:
            flash(
                "Email delivery is not configured yet on the server. "
                "Please add RESEND_API_KEY (or SMTP settings) on Render or ask an administrator for a reset link.",
                "warning",
            )
        else:
            db = get_db()
            user = db.execute(
                "SELECT id, full_name, email FROM users WHERE email = ?", (email,)
            ).fetchone()
            send_failed = False
            if user is not None:
                otp_code = create_password_reset_otp(
                    db, user["id"], ttl_minutes=10, requested_by="self_otp"
                )
                if _send_otp_email(user["email"], user["full_name"], otp_code):
                    log_activity(
                        db,
                        user["id"],
                        "account",
                        "Requested password reset code",
                        "Email OTP verification",
                    )
                    db.commit()
                else:
                    db.rollback()
                    send_failed = True

            if send_failed:
                flash(
                    "Could not send verification email right now. Please check email API/SMTP settings or try again later.",
                    "danger",
                )
            else:
                session["reset_pending_email"] = email
                flash(
                    "If an account exists for that email, a 6-digit verification code has been sent (valid for 10 minutes).",
                    "success",
                )
                return redirect(url_for("auth.verify_reset_code"))

    return render_template(
        "forgot_password.html",
        email_val=email_val,
        smtp_configured=smtp_configured,
    )


@auth_bp.route("/verify-reset-code", methods=["GET", "POST"])
def verify_reset_code():
    """Verify the 6-digit email OTP code and set a new password."""
    if g.user is not None:
        return redirect(url_for("auth.dashboard"))

    email_val = session.get("reset_pending_email", "")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        otp_code = request.form.get("otp_code", "").strip()
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")
        email_val = email

        error = None
        if not EMAIL_REGEX.match(email):
            error = "Please enter a valid email address."
        elif not re.fullmatch(r"\d{6}", otp_code):
            error = "Please enter the 6-digit verification code sent to your email."
        else:
            pwd_err = validate_password_strength(new_pw)
            if pwd_err:
                error = pwd_err
            elif new_pw != confirm_pw:
                error = "Passwords do not match."

        if error is not None:
            flash(error, "danger")
        else:
            db = get_db()
            user = db.execute(
                "SELECT id, full_name, email FROM users WHERE email = ?", (email,)
            ).fetchone()
            if user is None:
                flash("Invalid or expired verification code. Please request a new code.", "danger")
            else:
                is_valid, otp_error = verify_password_reset_otp(db, user["id"], otp_code)
                if not is_valid:
                    flash(otp_error or "Invalid or expired verification code.", "danger")
                else:
                    db.execute(
                        "UPDATE users SET password_hash = ? WHERE id = ?",
                        (generate_password_hash(new_pw), user["id"]),
                    )
                    consume_password_reset_token(db, user["id"])
                    log_activity(
                        db,
                        user["id"],
                        "account",
                        "Reset account password",
                        "Via email OTP verification",
                    )
                    db.commit()
                    session.pop("reset_pending_email", None)
                    flash(
                        "Email verified and password updated! You can now sign in with your new password.",
                        "success",
                    )
                    return redirect(url_for("auth.login", email=user["email"]))

    return render_template("verify_reset_code.html", email_val=email_val)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    """Validate a single-use password reset token and update the user's password."""
    if g.user is not None:
        return redirect(url_for("auth.dashboard"))

    db = get_db()
    token_row = verify_password_reset_token(db, token)
    if token_row is None:
        flash("This password reset link is invalid or has expired. Please request a new one.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        new_pw = request.form.get("new_password", "")
        confirm_pw = request.form.get("confirm_password", "")

        pwd_err = validate_password_strength(new_pw)
        if pwd_err:
            flash(pwd_err, "danger")
        elif new_pw != confirm_pw:
            flash("Passwords do not match.", "danger")
        else:
            # Re-verify inside POST before mutating the account
            fresh_row = verify_password_reset_token(db, token)
            if fresh_row is None:
                flash("This password reset link has expired. Please request a new one.", "danger")
                return redirect(url_for("auth.forgot_password"))

            db.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(new_pw), fresh_row["user_id"]),
            )
            consume_password_reset_token(db, fresh_row["user_id"])
            log_activity(
                db,
                fresh_row["user_id"],
                "account",
                "Reset account password",
                "Via reset token",
            )
            db.commit()
            flash("Your password has been reset successfully. Please sign in.", "success")
            return redirect(url_for("auth.login"))

    return render_template(
        "reset_password.html",
        token=token,
        account_email=token_row["email"],
    )


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Clear the student's session."""
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    """Render the student's personalized learning dashboard with charts and stats."""
    db = get_db()
    user_id = g.user["id"]

    enrolled_rows = db.execute(
        """
        SELECT
            c.*,
            (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS total_lessons,
            (
                SELECT COUNT(*)
                FROM lesson_progress lp
                WHERE lp.course_id = c.id AND lp.user_id = ?
            ) AS completed_lessons
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE e.user_id = ?
        ORDER BY c.display_order ASC
        """,
        (user_id, user_id),
    ).fetchall()

    enrolled_courses = []
    total_enrolled_lessons = 0
    total_completed_lessons = 0
    for row in enrolled_rows:
        item = dict(row)
        tot = item["total_lessons"] or 0
        comp = item["completed_lessons"] or 0
        item["progress_pct"] = round((comp / tot) * 100) if tot > 0 else 0
        total_enrolled_lessons += tot
        total_completed_lessons += comp
        enrolled_courses.append(item)

    overall_progress = (
        round((total_completed_lessons / total_enrolled_lessons) * 100)
        if total_enrolled_lessons > 0
        else 0
    )

    quiz_stats = db.execute(
        """
        SELECT COUNT(*) AS attempts, COALESCE(ROUND(AVG(percentage)), 0) AS avg_score
        FROM quiz_attempts
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()

    recent_activities = db.execute(
        """
        SELECT activity_type, title, detail, created_at
        FROM activities
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 8
        """,
        (user_id,),
    ).fetchall()

    # Build 7-day activity series for the dashboard bar chart
    weekly_labels = []
    weekly_counts = []
    for offset in range(6, -1, -1):
        day_obj = date.today() - timedelta(days=offset)
        day_prefix = day_obj.isoformat()
        count = db.execute(
            """
            SELECT COUNT(*) FROM activities
            WHERE user_id = ? AND substr(created_at, 1, 10) = ?
            """,
            (user_id, day_prefix),
        ).fetchone()[0]
        weekly_labels.append(day_obj.strftime("%a"))
        weekly_counts.append(count)

    # Also suggest unenrolled courses so student can quickly expand
    suggested_courses = db.execute(
        """
        SELECT c.*, (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS total_lessons
        FROM courses c
        WHERE c.id NOT IN (SELECT course_id FROM enrollments WHERE user_id = ?)
        ORDER BY c.display_order ASC
        LIMIT 3
        """,
        (user_id,),
    ).fetchall()

    return render_template(
        "dashboard.html",
        enrolled_courses=enrolled_courses,
        suggested_courses=suggested_courses,
        total_completed_lessons=total_completed_lessons,
        total_enrolled_lessons=total_enrolled_lessons,
        overall_progress=overall_progress,
        quiz_attempts_count=quiz_stats["attempts"],
        avg_quiz_score=int(quiz_stats["avg_score"] or 0),
        recent_activities=recent_activities,
        weekly_labels=weekly_labels,
        weekly_counts=weekly_counts,
    )


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and update student profile details or password."""
    db = get_db()
    user_id = g.user["id"]

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "update_profile":
            full_name = request.form.get("full_name", "").strip()
            bio = request.form.get("bio", "").strip()
            preferred_language = request.form.get("preferred_language", "Python").strip()

            if len(full_name) < 2:
                flash("Full name must be at least 2 characters.", "danger")
            else:
                db.execute(
                    """
                    UPDATE users
                    SET full_name = ?, bio = ?, preferred_language = ?
                    WHERE id = ?
                    """,
                    (full_name, bio[:300], preferred_language, user_id),
                )
                log_activity(db, user_id, "account", "Updated student profile", preferred_language)
                db.commit()
                flash("Profile updated successfully.", "success")
                return redirect(url_for("auth.profile"))

        elif action == "change_password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if not check_password_hash(g.user["password_hash"], current_pw):
                flash("Current password is incorrect.", "danger")
            else:
                pwd_err = validate_password_strength(new_pw)
                if pwd_err:
                    flash(pwd_err, "danger")
                elif new_pw != confirm_pw:
                    flash("New passwords do not match.", "danger")
                else:
                    db.execute(
                        "UPDATE users SET password_hash = ? WHERE id = ?",
                        (generate_password_hash(new_pw), user_id),
                    )
                    log_activity(db, user_id, "account", "Updated account password", "Security")
                    db.commit()
                    flash("Password changed successfully.", "success")
                    return redirect(url_for("auth.profile"))

    completed_count = db.execute(
        "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    quiz_history = db.execute(
        """
        SELECT qa.*, q.title AS quiz_title, q.slug AS quiz_slug
        FROM quiz_attempts qa
        JOIN quizzes q ON q.id = qa.quiz_id
        WHERE qa.user_id = ?
        ORDER BY qa.id DESC
        LIMIT 6
        """,
        (user_id,),
    ).fetchall()

    return render_template(
        "profile.html",
        completed_count=completed_count,
        quiz_history=quiz_history,
    )
