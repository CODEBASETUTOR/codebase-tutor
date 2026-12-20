"""
Admin Dashboard routes, security guard, student progress analytics,
login history inspection, and CSV report exports for CodeBase Tutor.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database import (
    create_password_reset_token,
    get_db,
    log_activity,
    parse_utc_str,
    utc_now,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

ACTIVE_WINDOW_MINUTES = 15


def admin_required(view):
    """Require an authenticated user with role='admin'."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash("Please sign in with an administrator account.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view


def _is_user_active(last_seen_at: str | None, now_utc: datetime | None = None) -> bool:
    """Return True if last_seen_at falls within the active 15-minute window."""
    parsed = parse_utc_str(last_seen_at)
    if parsed is None:
        return False
    ref = now_utc or utc_now()
    return (ref - parsed).total_seconds() <= ACTIVE_WINDOW_MINUTES * 60


def _sanitize_csv_cell(value: object) -> str:
    """Convert cell to string and neutralize spreadsheet formula injection."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _csv_response(filename: str, headers: list[str], rows: list[list[object]]) -> Response:
    """Stream a UTF-8 CSV download with safe cell sanitization."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([_sanitize_csv_cell(col) for col in row])

    return Response(
        buffer.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _fetch_enrollment_progress(db, user_id: int | None = None, course_slug: str = "") -> list[dict]:
    """Fetch per-enrollment course progress computed directly from SQLite tables."""
    sql = """
        SELECT
            e.user_id,
            u.full_name,
            u.email,
            e.course_id,
            e.enrolled_at,
            c.slug AS course_slug,
            c.title AS course_title,
            c.level AS course_level,
            c.language AS course_language,
            (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS total_lessons,
            (
                SELECT COUNT(*)
                FROM lesson_progress lp
                WHERE lp.user_id = e.user_id AND lp.course_id = e.course_id
            ) AS completed_lessons,
            (
                SELECT MAX(lp.completed_at)
                FROM lesson_progress lp
                WHERE lp.user_id = e.user_id AND lp.course_id = e.course_id
            ) AS last_progress_update,
            (
                SELECT l.title
                FROM lesson_progress lp
                JOIN lessons l ON l.id = lp.lesson_id
                WHERE lp.user_id = e.user_id AND lp.course_id = e.course_id
                ORDER BY lp.completed_at DESC, lp.id DESC
                LIMIT 1
            ) AS last_completed_lesson
        FROM enrollments e
        JOIN users u ON u.id = e.user_id
        JOIN courses c ON c.id = e.course_id
        WHERE u.role = 'student'
    """
    params: list[object] = []
    if user_id is not None:
        sql += " AND e.user_id = ?"
        params.append(user_id)
    if course_slug:
        sql += " AND c.slug = ?"
        params.append(course_slug)

    sql += " ORDER BY u.id ASC, c.display_order ASC"
    rows = db.execute(sql, params).fetchall()

    items: list[dict] = []
    for row in rows:
        item = dict(row)
        total = item["total_lessons"] or 0
        done = item["completed_lessons"] or 0
        item["remaining_lessons"] = max(0, total - done)
        item["completion_pct"] = round((done / total) * 100) if total > 0 else 0
        item["is_completed"] = total > 0 and done >= total
        items.append(item)
    return items


def _fetch_student_summaries(
    db,
    search: str = "",
    status_filter: str = "all",
    course_slug: str = "",
) -> list[dict]:
    """Fetch student records with aggregated enrollments, progress, and login stats."""
    sql = """
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.bio,
            u.preferred_language,
            u.streak_days,
            u.last_active_date,
            u.practice_runs,
            u.role,
            u.last_login_at,
            u.last_seen_at,
            u.created_at,
            (SELECT COUNT(*) FROM login_logs ll WHERE ll.user_id = u.id) AS login_count,
            (
                SELECT l.title
                FROM lesson_progress lp
                JOIN lessons l ON l.id = lp.lesson_id
                WHERE lp.user_id = u.id
                ORDER BY lp.completed_at DESC, lp.id DESC
                LIMIT 1
            ) AS last_completed_lesson,
            (
                SELECT c.title
                FROM lesson_progress lp
                JOIN courses c ON c.id = lp.course_id
                WHERE lp.user_id = u.id
                ORDER BY lp.completed_at DESC, lp.id DESC
                LIMIT 1
            ) AS last_completed_course,
            (
                SELECT MAX(lp.completed_at)
                FROM lesson_progress lp
                WHERE lp.user_id = u.id
            ) AS last_progress_update
        FROM users u
        WHERE u.role = 'student'
    """
    params: list[object] = []
    if search:
        like = f"%{search.lower()}%"
        sql += " AND (LOWER(u.full_name) LIKE ? OR LOWER(u.email) LIKE ?)"
        params.extend([like, like])
    if course_slug:
        sql += """
            AND EXISTS (
                SELECT 1
                FROM enrollments e
                JOIN courses c ON c.id = e.course_id
                WHERE e.user_id = u.id AND c.slug = ?
            )
        """
        params.append(course_slug)

    sql += " ORDER BY u.id DESC"
    student_rows = db.execute(sql, params).fetchall()

    enrollment_items = _fetch_enrollment_progress(db)
    enrollments_by_user: dict[int, list[dict]] = {}
    for enr in enrollment_items:
        enrollments_by_user.setdefault(enr["user_id"], []).append(enr)

    now_utc = utc_now()
    students: list[dict] = []
    for row in student_rows:
        item = dict(row)
        user_enr = enrollments_by_user.get(item["id"], [])
        total_lessons = sum(e["total_lessons"] for e in user_enr)
        completed_lessons = sum(e["completed_lessons"] for e in user_enr)
        remaining_lessons = max(0, total_lessons - completed_lessons)
        completion_pct = round((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
        completed_courses = sum(1 for e in user_enr if e["is_completed"])
        incomplete_courses = len(user_enr) - completed_courses
        is_active = _is_user_active(item["last_seen_at"], now_utc)

        item["enrolled_courses"] = user_enr
        item["enrolled_courses_count"] = len(user_enr)
        item["completed_lessons"] = completed_lessons
        item["total_lessons"] = total_lessons
        item["remaining_lessons"] = remaining_lessons
        item["completion_pct"] = completion_pct
        item["completed_courses_count"] = completed_courses
        item["incomplete_courses_count"] = incomplete_courses
        item["is_active"] = is_active

        if status_filter == "active" and not is_active:
            continue
        if status_filter == "completed" and not (len(user_enr) > 0 and remaining_lessons == 0 and total_lessons > 0):
            continue
        if status_filter == "in_progress" and not (completed_lessons > 0 and remaining_lessons > 0):
            continue
        if status_filter == "not_started" and completed_lessons > 0:
            continue

        students.append(item)

    return students


@admin_bp.route("/")
@admin_required
def dashboard():
    """Render the Admin Overview Dashboard with real-time SQLite KPIs and charts."""
    db = get_db()
    now_utc = utc_now()

    total_students = db.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'student'"
    ).fetchone()[0]
    total_logins = db.execute("SELECT COUNT(*) FROM login_logs").fetchone()[0]
    student_logins_count = db.execute(
        """
        SELECT COUNT(*)
        FROM login_logs ll
        JOIN users u ON u.id = ll.user_id
        WHERE u.role = 'student'
        """
    ).fetchone()[0]

    student_seen_rows = db.execute(
        "SELECT last_seen_at FROM users WHERE role = 'student' AND last_seen_at IS NOT NULL"
    ).fetchall()
    active_students = sum(
        1 for r in student_seen_rows if _is_user_active(r["last_seen_at"], now_utc)
    )

    enrollment_items = _fetch_enrollment_progress(db)
    completed_courses = sum(1 for e in enrollment_items if e["is_completed"])
    incomplete_courses = len(enrollment_items) - completed_courses
    avg_course_completion = (
        round(sum(e["completion_pct"] for e in enrollment_items) / len(enrollment_items), 1)
        if enrollment_items
        else 0.0
    )

    # 7-day UTC login activity series for chart
    login_chart_labels: list[str] = []
    login_chart_counts: list[int] = []
    for offset in range(6, -1, -1):
        day_dt = now_utc - timedelta(days=offset)
        day_prefix = day_dt.strftime("%Y-%m-%d")
        cnt = db.execute(
            "SELECT COUNT(*) FROM login_logs WHERE substr(login_at, 1, 10) = ?",
            (day_prefix,),
        ).fetchone()[0]
        login_chart_labels.append(day_dt.strftime("%a"))
        login_chart_counts.append(cnt)

    # Per-course completion breakdown for chart
    courses = db.execute("SELECT id, slug, title, language FROM courses ORDER BY display_order ASC").fetchall()
    course_chart_data: list[dict] = []
    for c in courses:
        c_enr = [e for e in enrollment_items if e["course_id"] == c["id"]]
        avg_pct = (
            round(sum(e["completion_pct"] for e in c_enr) / len(c_enr))
            if c_enr
            else 0
        )
        course_chart_data.append(
            {
                "title": c["language"],
                "full_title": c["title"],
                "enrollments": len(c_enr),
                "avg_pct": avg_pct,
            }
        )

    recent_students = _fetch_student_summaries(db)[:6]
    recent_logins = db.execute(
        """
        SELECT ll.id, ll.user_id, ll.login_at, ll.ip_address, u.full_name, u.email, u.role
        FROM login_logs ll
        JOIN users u ON u.id = ll.user_id
        ORDER BY ll.id DESC
        LIMIT 8
        """
    ).fetchall()

    return render_template(
        "admin/dashboard.html",
        total_students=total_students,
        total_logins=total_logins,
        student_logins_count=student_logins_count,
        active_students=active_students,
        avg_course_completion=avg_course_completion,
        completed_courses=completed_courses,
        incomplete_courses=incomplete_courses,
        total_enrollments=len(enrollment_items),
        login_chart_labels=login_chart_labels,
        login_chart_counts=login_chart_counts,
        course_chart_data=course_chart_data,
        recent_students=recent_students,
        recent_logins=recent_logins,
    )


@admin_bp.route("/students")
@admin_required
def students():
    """Render searchable, filterable student progress directory."""
    db = get_db()
    query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "all").strip()
    course_filter = request.args.get("course", "").strip()

    if status_filter not in ("all", "active", "completed", "in_progress", "not_started"):
        status_filter = "all"

    student_list = _fetch_student_summaries(
        db,
        search=query,
        status_filter=status_filter,
        course_slug=course_filter,
    )
    all_courses = db.execute(
        "SELECT slug, title FROM courses ORDER BY display_order ASC"
    ).fetchall()

    return render_template(
        "admin/students.html",
        students=student_list,
        courses=all_courses,
        search_query=query,
        selected_status=status_filter,
        selected_course=course_filter,
    )


@admin_bp.route("/students/<int:user_id>")
@admin_required
def student_detail(user_id: int):
    """Render detailed progress, quiz scores, and login history for one student."""
    db = get_db()
    student = db.execute(
        """
        SELECT
            id, full_name, email, bio, preferred_language,
            streak_days, last_active_date, practice_runs, role,
            last_login_at, last_seen_at, created_at
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()
    if student is None:
        abort(404)

    course_progress = _fetch_enrollment_progress(db, user_id=user_id)
    total_lessons = sum(c["total_lessons"] for c in course_progress)
    completed_lessons = sum(c["completed_lessons"] for c in course_progress)
    remaining_lessons = max(0, total_lessons - completed_lessons)
    overall_pct = round((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0

    login_records = db.execute(
        """
        SELECT id, login_at, ip_address, user_agent
        FROM login_logs
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 50
        """,
        (user_id,),
    ).fetchall()
    total_logins = db.execute(
        "SELECT COUNT(*) FROM login_logs WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

    quiz_attempts = db.execute(
        """
        SELECT qa.*, q.title AS quiz_title
        FROM quiz_attempts qa
        JOIN quizzes q ON q.id = qa.quiz_id
        WHERE qa.user_id = ?
        ORDER BY qa.id DESC
        LIMIT 20
        """,
        (user_id,),
    ).fetchall()

    activities = db.execute(
        """
        SELECT activity_type, title, detail, created_at
        FROM activities
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 20
        """,
        (user_id,),
    ).fetchall()

    generated_reset_url = None
    if session.get("generated_reset_user_id") == user_id:
        generated_reset_url = session.pop("generated_reset_url", None)
        session.pop("generated_reset_user_id", None)

    return render_template(
        "admin/student_detail.html",
        student=student,
        is_active=_is_user_active(student["last_seen_at"]),
        course_progress=course_progress,
        total_lessons=total_lessons,
        completed_lessons=completed_lessons,
        remaining_lessons=remaining_lessons,
        overall_pct=overall_pct,
        login_records=login_records,
        total_logins=total_logins,
        quiz_attempts=quiz_attempts,
        activities=activities,
        generated_reset_url=generated_reset_url,
    )


@admin_bp.route("/students/<int:user_id>/reset-link", methods=["POST"])
@admin_required
def generate_student_reset_link(user_id: int):
    """Generate a one-time 20-minute password reset link for a user (admin fallback)."""
    db = get_db()
    target = db.execute(
        "SELECT id, full_name, email FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if target is None:
        abort(404)

    raw_token = create_password_reset_token(
        db,
        target["id"],
        ttl_minutes=20,
        requested_by=f"admin:{g.user['id']}",
    )
    log_activity(
        db,
        target["id"],
        "account",
        "Admin generated password reset link",
        f"Issued by {g.user['email']}",
    )
    db.commit()

    session["generated_reset_user_id"] = target["id"]
    session["generated_reset_url"] = url_for(
        "auth.reset_password", token=raw_token, _external=True
    )
    flash(
        f"One-time password reset link generated for {target['email']} (valid for 20 minutes).",
        "success",
    )
    return redirect(url_for("admin.student_detail", user_id=target["id"]))


@admin_bp.route("/login-history")
@admin_required
def login_history():
    """Render per-user login summaries and individual UTC login records."""
    db = get_db()
    query = request.args.get("q", "").strip()
    role_filter = request.args.get("role", "all").strip()
    range_filter = request.args.get("range", "all").strip()

    if role_filter not in ("all", "student", "admin"):
        role_filter = "all"
    if range_filter not in ("all", "today", "7d", "30d"):
        range_filter = "all"

    summary_sql = """
        SELECT
            u.id,
            u.full_name,
            u.email,
            u.role,
            u.last_login_at,
            u.last_seen_at,
            COUNT(ll.id) AS total_logins
        FROM users u
        LEFT JOIN login_logs ll ON ll.user_id = u.id
        WHERE 1=1
    """
    summary_params: list[object] = []
    if query:
        like = f"%{query.lower()}%"
        summary_sql += " AND (LOWER(u.full_name) LIKE ? OR LOWER(u.email) LIKE ?)"
        summary_params.extend([like, like])
    if role_filter in ("student", "admin"):
        summary_sql += " AND u.role = ?"
        summary_params.append(role_filter)

    summary_sql += """
        GROUP BY u.id
        ORDER BY COALESCE(u.last_login_at, '') DESC, u.id DESC
    """
    user_summaries_raw = db.execute(summary_sql, summary_params).fetchall()
    now_utc = utc_now()
    user_summaries = []
    for row in user_summaries_raw:
        item = dict(row)
        item["is_active"] = _is_user_active(item["last_seen_at"], now_utc)
        user_summaries.append(item)

    logs_sql = """
        SELECT
            ll.id,
            ll.user_id,
            ll.login_at,
            ll.ip_address,
            ll.user_agent,
            u.full_name,
            u.email,
            u.role
        FROM login_logs ll
        JOIN users u ON u.id = ll.user_id
        WHERE 1=1
    """
    logs_params: list[object] = []
    if query:
        like = f"%{query.lower()}%"
        logs_sql += " AND (LOWER(u.full_name) LIKE ? OR LOWER(u.email) LIKE ?)"
        logs_params.extend([like, like])
    if role_filter in ("student", "admin"):
        logs_sql += " AND u.role = ?"
        logs_params.append(role_filter)
    if range_filter == "today":
        logs_sql += " AND substr(ll.login_at, 1, 10) = ?"
        logs_params.append(now_utc.strftime("%Y-%m-%d"))
    elif range_filter == "7d":
        logs_sql += " AND ll.login_at >= ?"
        logs_params.append((now_utc - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    elif range_filter == "30d":
        logs_sql += " AND ll.login_at >= ?"
        logs_params.append((now_utc - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"))

    logs_sql += " ORDER BY ll.id DESC LIMIT 200"
    login_records = db.execute(logs_sql, logs_params).fetchall()

    return render_template(
        "admin/login_history.html",
        user_summaries=user_summaries,
        login_records=login_records,
        search_query=query,
        selected_role=role_filter,
        selected_range=range_filter,
    )


@admin_bp.route("/export/students.csv")
@admin_required
def export_students_csv():
    """Export student information and overall progress summary as CSV."""
    db = get_db()
    students = _fetch_student_summaries(db)
    headers = [
        "student_id",
        "full_name",
        "email",
        "preferred_language",
        "streak_days",
        "practice_runs",
        "enrolled_courses",
        "completed_lessons",
        "total_lessons",
        "remaining_lessons",
        "completion_pct",
        "login_count",
        "active_within_15m",
        "last_completed_lesson",
        "last_progress_update",
        "last_login_at",
        "last_seen_at",
        "created_at",
    ]
    rows = [
        [
            s["id"],
            s["full_name"],
            s["email"],
            s["preferred_language"],
            s["streak_days"],
            s["practice_runs"],
            s["enrolled_courses_count"],
            s["completed_lessons"],
            s["total_lessons"],
            s["remaining_lessons"],
            s["completion_pct"],
            s["login_count"],
            "yes" if s["is_active"] else "no",
            s["last_completed_lesson"] or "",
            s["last_progress_update"] or "",
            s["last_login_at"] or "",
            s["last_seen_at"] or "",
            s["created_at"],
        ]
        for s in students
    ]
    return _csv_response("codebase_tutor_students.csv", headers, rows)


@admin_bp.route("/export/progress.csv")
@admin_required
def export_progress_csv():
    """Export per-student, per-course progress records as CSV."""
    db = get_db()
    items = _fetch_enrollment_progress(db)
    headers = [
        "student_id",
        "full_name",
        "email",
        "course_slug",
        "course_title",
        "course_level",
        "enrolled_at",
        "completed_lessons",
        "total_lessons",
        "remaining_lessons",
        "completion_pct",
        "status",
        "last_completed_lesson",
        "last_progress_update",
    ]
    rows = [
        [
            e["user_id"],
            e["full_name"],
            e["email"],
            e["course_slug"],
            e["course_title"],
            e["course_level"],
            e["enrolled_at"],
            e["completed_lessons"],
            e["total_lessons"],
            e["remaining_lessons"],
            e["completion_pct"],
            "completed" if e["is_completed"] else "incomplete",
            e["last_completed_lesson"] or "",
            e["last_progress_update"] or "",
        ]
        for e in items
    ]
    return _csv_response("codebase_tutor_course_progress.csv", headers, rows)


@admin_bp.route("/export/login-history.csv")
@admin_required
def export_login_history_csv():
    """Export login history records as CSV (excluding secrets/password hashes)."""
    db = get_db()
    rows = db.execute(
        """
        SELECT
            ll.id,
            ll.user_id,
            u.full_name,
            u.email,
            u.role,
            ll.login_at,
            ll.ip_address,
            ll.user_agent
        FROM login_logs ll
        JOIN users u ON u.id = ll.user_id
        ORDER BY ll.id DESC
        """
    ).fetchall()
    headers = [
        "log_id",
        "user_id",
        "full_name",
        "email",
        "role",
        "login_at_utc",
        "ip_address",
        "user_agent",
    ]
    csv_rows = [
        [
            r["id"],
            r["user_id"],
            r["full_name"],
            r["email"],
            r["role"],
            r["login_at"],
            r["ip_address"],
            r["user_agent"],
        ]
        for r in rows
    ]
    return _csv_response("codebase_tutor_login_history.csv", headers, csv_rows)
