"""
Main page routes for CodeBase Tutor:
Homepage, Courses, Dedicated Course/Lesson View, Practice Playground,
Tutorials, Quizzes, About Us, Contact, and Global Search.
"""

from __future__ import annotations

import html
import json
import os
import re
import smtplib
import urllib.error
import urllib.request
from datetime import datetime
from email.message import EmailMessage

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from database import get_db, log_activity

main_bp = Blueprint("main", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _fetch_courses_with_progress(db, user_id: int | None, level: str = "", query: str = ""):
    """Fetch courses along with lesson totals and per-user completion progress."""
    sql = """
        SELECT
            c.*,
            (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS total_lessons
        FROM courses c
        WHERE 1=1
    """
    params: list[object] = []

    if level in ("Beginner", "Intermediate"):
        sql += " AND c.level = ?"
        params.append(level)
    if query:
        sql += " AND (LOWER(c.title) LIKE ? OR LOWER(c.description) LIKE ? OR LOWER(c.language) LIKE ?)"
        like = f"%{query.lower()}%"
        params.extend([like, like, like])

    sql += " ORDER BY c.display_order ASC"
    rows = db.execute(sql, params).fetchall()

    progress_map: dict[int, int] = {}
    enrolled_ids: set[int] = set()
    if user_id is not None:
        prog_rows = db.execute(
            """
            SELECT course_id, COUNT(*) AS done_count
            FROM lesson_progress
            WHERE user_id = ?
            GROUP BY course_id
            """,
            (user_id,),
        ).fetchall()
        progress_map = {r["course_id"]: r["done_count"] for r in prog_rows}
        enrolled_rows = db.execute(
            "SELECT course_id FROM enrollments WHERE user_id = ?", (user_id,)
        ).fetchall()
        enrolled_ids = {r["course_id"] for r in enrolled_rows}

    courses = []
    for r in rows:
        item = dict(r)
        tot = item["total_lessons"] or 0
        done = progress_map.get(item["id"], 0)
        item["completed_lessons"] = done
        item["progress_pct"] = round((done / tot) * 100) if tot > 0 else 0
        item["is_enrolled"] = item["id"] in enrolled_ids
        courses.append(item)
    return courses


@main_bp.route("/")
def home():
    """Render the CodeBase Tutor homepage."""
    db = get_db()
    user_id = g.user["id"] if g.user else None
    featured_courses = _fetch_courses_with_progress(db, user_id)
    tutorial_count = db.execute("SELECT COUNT(*) FROM tutorials").fetchone()[0]
    lesson_count = db.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
    quiz_count = db.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
    return render_template(
        "index.html",
        featured_courses=featured_courses,
        tutorial_count=tutorial_count,
        lesson_count=lesson_count,
        quiz_count=quiz_count,
    )


@main_bp.route("/courses")
def courses():
    """Render the Courses directory with level and search filters."""
    db = get_db()
    level = request.args.get("level", "").strip()
    query = request.args.get("q", "").strip()
    user_id = g.user["id"] if g.user else None
    course_list = _fetch_courses_with_progress(db, user_id, level=level, query=query)
    return render_template(
        "courses.html",
        courses=course_list,
        selected_level=level,
        search_query=query,
    )


@main_bp.route("/courses/<slug>")
@main_bp.route("/courses/<slug>/<lesson_slug>")
def course_detail(slug: str, lesson_slug: str | None = None):
    """Render a course's dedicated interactive learning page."""
    db = get_db()
    course = db.execute("SELECT * FROM courses WHERE slug = ?", (slug,)).fetchone()
    if course is None:
        abort(404)

    lessons = db.execute(
        "SELECT * FROM lessons WHERE course_id = ? ORDER BY lesson_order ASC",
        (course["id"],),
    ).fetchall()
    if not lessons:
        abort(404)

    active_lesson = lessons[0]
    if lesson_slug:
        matched = [l for l in lessons if l["slug"] == lesson_slug]
        if not matched:
            abort(404)
        active_lesson = matched[0]

    # Auto-enroll logged-in students when they start learning a course
    completed_lesson_ids: set[int] = set()
    is_enrolled = False
    if g.user is not None:
        existing_enroll = db.execute(
            "SELECT id FROM enrollments WHERE user_id = ? AND course_id = ?",
            (g.user["id"], course["id"]),
        ).fetchone()
        if existing_enroll is None:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.execute(
                "INSERT INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
                (g.user["id"], course["id"], now_str),
            )
            log_activity(
                db,
                g.user["id"],
                "enroll",
                f"Enrolled in {course['title']}",
                course["level"],
            )
            db.commit()
        is_enrolled = True

        done_rows = db.execute(
            "SELECT lesson_id FROM lesson_progress WHERE user_id = ? AND course_id = ?",
            (g.user["id"], course["id"]),
        ).fetchall()
        completed_lesson_ids = {r["lesson_id"] for r in done_rows}

    total_lessons = len(lessons)
    completed_count = len(completed_lesson_ids)
    progress_pct = round((completed_count / total_lessons) * 100) if total_lessons > 0 else 0

    # Determine previous & next lesson links
    active_idx = next(i for i, l in enumerate(lessons) if l["id"] == active_lesson["id"])
    prev_lesson = lessons[active_idx - 1] if active_idx > 0 else None
    next_lesson = lessons[active_idx + 1] if active_idx < len(lessons) - 1 else None

    related_quiz = db.execute(
        "SELECT slug, title FROM quizzes WHERE course_slug = ? LIMIT 1",
        (course["slug"],),
    ).fetchone()

    return render_template(
        "course_detail.html",
        course=course,
        lessons=lessons,
        active_lesson=active_lesson,
        completed_lesson_ids=completed_lesson_ids,
        completed_count=completed_count,
        total_lessons=total_lessons,
        progress_pct=progress_pct,
        is_enrolled=is_enrolled,
        prev_lesson=prev_lesson,
        next_lesson=next_lesson,
        related_quiz=related_quiz,
    )


@main_bp.route("/practice")
def practice():
    """Render the Interactive Code Editor / Coding Playground."""
    db = get_db()
    selected_lang = request.args.get("lang", "").strip().lower()
    lesson_id = request.args.get("lesson_id", type=int)
    tutorial_id = request.args.get("tutorial_id", type=int)

    starter_code = None
    starter_title = "Custom Sandbox"

    if lesson_id:
        row = db.execute(
            """
            SELECT l.title, l.code_sample, l.playground_lang, c.title AS course_title
            FROM lessons l
            JOIN courses c ON c.id = l.course_id
            WHERE l.id = ?
            """,
            (lesson_id,),
        ).fetchone()
        if row:
            starter_code = row["code_sample"]
            selected_lang = row["playground_lang"]
            starter_title = f"{row['course_title']} — {row['title']}"
    elif tutorial_id:
        row = db.execute(
            "SELECT title, code_example, playground_lang FROM tutorials WHERE id = ?",
            (tutorial_id,),
        ).fetchone()
        if row:
            starter_code = row["code_example"]
            selected_lang = row["playground_lang"]
            starter_title = f"Tutorial: {row['title']}"

    if selected_lang not in ("python", "javascript", "html", "c", "cpp", "java"):
        selected_lang = "python"

    return render_template(
        "practice.html",
        selected_lang=selected_lang,
        starter_code=starter_code,
        starter_title=starter_title,
    )


@main_bp.route("/tutorials")
def tutorials():
    """Render the beginner-friendly Tutorials library."""
    db = get_db()
    category = request.args.get("category", "").strip()
    query = request.args.get("q", "").strip()

    sql = "SELECT * FROM tutorials WHERE 1=1"
    params: list[object] = []
    if category:
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(summary) LIKE ?)"
        like = f"%{query.lower()}%"
        params.extend([like, like])
    sql += " ORDER BY display_order ASC"

    tutorial_rows = db.execute(sql, params).fetchall()
    categories = [
        r["category"]
        for r in db.execute(
            "SELECT DISTINCT category FROM tutorials ORDER BY display_order ASC"
        ).fetchall()
    ]

    return render_template(
        "tutorials.html",
        tutorials=tutorial_rows,
        categories=categories,
        selected_category=category,
        search_query=query,
    )


@main_bp.route("/tutorials/<slug>")
def tutorial_detail(slug: str):
    """Render a dedicated tutorial page with code examples and interactive practice questions."""
    db = get_db()
    tutorial = db.execute("SELECT * FROM tutorials WHERE slug = ?", (slug,)).fetchone()
    if tutorial is None:
        abort(404)

    all_tutorials = db.execute(
        "SELECT slug, title, display_order FROM tutorials ORDER BY display_order ASC"
    ).fetchall()
    practice_questions = json.loads(tutorial["practice_questions_json"])

    idx = next(i for i, t in enumerate(all_tutorials) if t["slug"] == slug)
    prev_tutorial = all_tutorials[idx - 1] if idx > 0 else None
    next_tutorial = all_tutorials[idx + 1] if idx < len(all_tutorials) - 1 else None

    return render_template(
        "tutorial_detail.html",
        tutorial=tutorial,
        all_tutorials=all_tutorials,
        practice_questions=practice_questions,
        prev_tutorial=prev_tutorial,
        next_tutorial=next_tutorial,
    )


@main_bp.route("/quizzes")
def quizzes():
    """Render the interactive Quizzes directory."""
    db = get_db()
    quiz_rows = db.execute("SELECT * FROM quizzes ORDER BY display_order ASC").fetchall()

    best_scores: dict[int, int] = {}
    if g.user is not None:
        score_rows = db.execute(
            """
            SELECT quiz_id, MAX(percentage) AS best_pct
            FROM quiz_attempts
            WHERE user_id = ?
            GROUP BY quiz_id
            """,
            (g.user["id"],),
        ).fetchall()
        best_scores = {r["quiz_id"]: r["best_pct"] for r in score_rows}

    quiz_list = []
    for q in quiz_rows:
        item = dict(q)
        questions = json.loads(item["questions_json"])
        item["question_count"] = len(questions)
        item["best_score"] = best_scores.get(item["id"])
        quiz_list.append(item)

    return render_template("quizzes.html", quizzes=quiz_list)


@main_bp.route("/quizzes/<slug>")
def quiz_detail(slug: str):
    """Render an interactive multiple-choice quiz page."""
    db = get_db()
    quiz = db.execute("SELECT * FROM quizzes WHERE slug = ?", (slug,)).fetchone()
    if quiz is None:
        abort(404)

    questions = json.loads(quiz["questions_json"])
    return render_template("quiz_detail.html", quiz=quiz, questions=questions)


@main_bp.route("/about")
def about():
    """Render the About Us page."""
    return render_template("about.html")


DEFAULT_CONTACT_EMAIL = "3mrakesh29@gmail.com"
DEFAULT_RESEND_FROM = "CodeBase Support <onboarding@resend.dev>"


def _build_contact_bodies(
    clean_name: str,
    clean_email: str,
    clean_subject: str,
    message: str,
    created_at: str,
) -> tuple[str, str]:
    """Build plain-text and HTML email bodies for a Contact Us submission."""
    plain_body = (
        "New support message from CodeBase Tutor Contact Us page:\n\n"
        f"Name: {clean_name}\n"
        f"Email: {clean_email}\n"
        f"Subject: {clean_subject}\n"
        f"Submitted: {created_at}\n\n"
        "Message:\n"
        f"{message}\n"
    )
    escaped_message = html.escape(message).replace("\n", "<br>")
    html_body = f"""
        <html>
          <body style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;line-height:1.6;">
            <div style="max-width:600px;margin:0 auto;padding:24px;border:1px solid #e5e7eb;border-radius:10px;">
              <h2 style="margin:0 0 12px;color:#6d28d9;">New CodeBase Support Message</h2>
              <p style="margin:0 0 6px;"><strong>Name:</strong> {html.escape(clean_name)}</p>
              <p style="margin:0 0 6px;"><strong>Email:</strong> <a href="mailto:{html.escape(clean_email)}">{html.escape(clean_email)}</a></p>
              <p style="margin:0 0 6px;"><strong>Subject:</strong> {html.escape(clean_subject)}</p>
              <p style="margin:0 0 16px;"><strong>Submitted:</strong> {html.escape(created_at)}</p>
              <div style="padding:14px;background:#f9fafb;border-left:4px solid #7c3aed;border-radius:4px;">
                {escaped_message}
              </div>
              <p style="margin:16px 0 0;font-size:12px;color:#6b7280;">
                Tip: Reply directly to this email to respond to {html.escape(clean_name)}.
              </p>
            </div>
          </body>
        </html>
        """
    return plain_body, html_body


def _send_via_resend(
    api_key: str,
    recipient: str,
    clean_email: str,
    email_subject: str,
    plain_body: str,
    html_body: str,
) -> bool:
    """Send a contact notification via the Resend HTTPS REST API (port 443)."""
    from_addr = (
        os.environ.get("RESEND_FROM", DEFAULT_RESEND_FROM).strip()
        or DEFAULT_RESEND_FROM
    )
    payload = {
        "from": from_addr,
        "to": [recipient],
        "reply_to": clean_email,
        "subject": email_subject,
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
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        current_app.logger.error(
            "Resend API returned HTTP %s while forwarding contact message: %s",
            exc.code,
            err_body,
        )
        return False
    except Exception:
        current_app.logger.exception("Failed to forward contact form email via Resend API.")
        return False


def _send_contact_email(
    name: str,
    sender_email: str,
    subject: str,
    message: str,
    created_at: str,
) -> bool:
    """Forward a Contact Us form submission via Resend HTTPS API (preferred) or SMTP."""
    recipient = (
        os.environ.get("CONTACT_NOTIFICATION_EMAIL", DEFAULT_CONTACT_EMAIL).strip()
        or DEFAULT_CONTACT_EMAIL
    )
    clean_name = name.replace("\r", " ").replace("\n", " ").strip()
    clean_email = sender_email.replace("\r", "").replace("\n", "").strip()
    clean_subject = subject.replace("\r", " ").replace("\n", " ").strip()
    email_subject = f"[CodeBase Support] {clean_subject}"
    plain_body, html_body = _build_contact_bodies(
        clean_name, clean_email, clean_subject, message, created_at
    )

    resend_api_key = os.environ.get("RESEND_API_KEY", "").strip()
    if resend_api_key:
        return _send_via_resend(
            resend_api_key,
            recipient,
            clean_email,
            email_subject,
            plain_body,
            html_body,
        )

    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        current_app.logger.warning(
            "Contact form message saved to SQLite, but neither RESEND_API_KEY nor SMTP_HOST is configured."
        )
        return False

    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError:
        port = 587

    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    from_addr = (
        os.environ.get("SMTP_FROM", "").strip()
        or smtp_user
        or "noreply@codebasetutor.edu"
    )
    use_ssl = os.environ.get("SMTP_USE_SSL", "").lower() in ("1", "true", "yes")
    use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")

    msg = EmailMessage()
    msg["Subject"] = email_subject
    msg["From"] = from_addr
    msg["To"] = recipient
    msg["Reply-To"] = clean_email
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
        current_app.logger.exception("Failed to forward contact form email via SMTP.")
        return False


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Render and validate the Contact Us page, storing submissions in SQLite."""
    form_data = {"name": "", "email": "", "subject": "", "message": ""}
    submitted_success = False

    if g.user is not None and request.method == "GET":
        form_data["name"] = g.user["full_name"]
        form_data["email"] = g.user["email"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        form_data = {
            "name": name,
            "email": email,
            "subject": subject,
            "message": message,
        }

        error = None
        if len(name) < 2:
            error = "Please enter your name (at least 2 characters)."
        elif not EMAIL_REGEX.match(email):
            error = "Please enter a valid email address."
        elif len(subject) < 3:
            error = "Please enter a subject (at least 3 characters)."
        elif len(message) < 10:
            error = "Please enter a message of at least 10 characters."

        if error:
            flash(error, "danger")
        else:
            db = get_db()
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.execute(
                """
                INSERT INTO contact_messages (name, email, subject, message, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, email, subject, message, now_str),
            )
            db.commit()
            _send_contact_email(name, email, subject, message, now_str)
            submitted_success = True
            form_data = {"name": "", "email": "", "subject": "", "message": ""}
            flash("Thank you! Your message has been sent to CodeBase Support.", "success")

    return render_template(
        "contact.html",
        form_data=form_data,
        submitted_success=submitted_success,
    )


@main_bp.route("/search")
def search():
    """Global search across courses, lessons, tutorials, and quizzes."""
    query = request.args.get("q", "").strip()
    db = get_db()

    results = {"courses": [], "lessons": [], "tutorials": [], "quizzes": []}
    if query:
        like = f"%{query.lower()}%"
        results["courses"] = db.execute(
            """
            SELECT slug, title, description, level, language
            FROM courses
            WHERE LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(language) LIKE ?
            ORDER BY display_order ASC
            """,
            (like, like, like),
        ).fetchall()
        results["lessons"] = db.execute(
            """
            SELECT l.slug AS lesson_slug, l.title, l.summary, c.slug AS course_slug, c.title AS course_title
            FROM lessons l
            JOIN courses c ON c.id = l.course_id
            WHERE LOWER(l.title) LIKE ? OR LOWER(l.summary) LIKE ?
            ORDER BY c.display_order ASC, l.lesson_order ASC
            """,
            (like, like),
        ).fetchall()
        results["tutorials"] = db.execute(
            """
            SELECT slug, title, summary, category, difficulty
            FROM tutorials
            WHERE LOWER(title) LIKE ? OR LOWER(summary) LIKE ? OR LOWER(category) LIKE ?
            ORDER BY display_order ASC
            """,
            (like, like, like),
        ).fetchall()
        results["quizzes"] = db.execute(
            """
            SELECT slug, title, description, category, difficulty
            FROM quizzes
            WHERE LOWER(title) LIKE ? OR LOWER(description) LIKE ? OR LOWER(category) LIKE ?
            ORDER BY display_order ASC
            """,
            (like, like, like),
        ).fetchall()

    total_matches = sum(len(v) for v in results.values())
    return render_template(
        "search.html",
        query=query,
        results=results,
        total_matches=total_matches,
    )
