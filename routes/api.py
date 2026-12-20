"""
JSON API routes for CodeBase Tutor:
- Course enrollment & lesson completion tracking
- Quiz evaluation and score persistence
- Safe Python playground execution & practice stat tracking
- Instant search suggestions
"""

from __future__ import annotations

import json
from datetime import datetime

from flask import Blueprint, g, jsonify, request

from database import get_db, log_activity
from executor import execute_python_code

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/courses/<slug>/enroll", methods=["POST"])
def enroll_course(slug: str):
    """Enroll the authenticated student in a course."""
    if g.user is None:
        return jsonify({"ok": False, "error": "Please sign in to enroll."}), 401

    db = get_db()
    course = db.execute("SELECT id, title, level FROM courses WHERE slug = ?", (slug,)).fetchone()
    if course is None:
        return jsonify({"ok": False, "error": "Course not found."}), 404

    existing = db.execute(
        "SELECT id FROM enrollments WHERE user_id = ? AND course_id = ?",
        (g.user["id"], course["id"]),
    ).fetchone()
    if existing is None:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            "INSERT INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
            (g.user["id"], course["id"], now_str),
        )
        log_activity(db, g.user["id"], "enroll", f"Enrolled in {course['title']}", course["level"])
        db.commit()

    return jsonify({"ok": True, "enrolled": True})


@api_bp.route("/lessons/<int:lesson_id>/toggle", methods=["POST"])
def toggle_lesson_completion(lesson_id: int):
    """Toggle completion status of a lesson and return updated course progress."""
    if g.user is None:
        return jsonify({"ok": False, "error": "Sign in to save your lesson progress."}), 401

    db = get_db()
    lesson = db.execute(
        """
        SELECT l.id, l.title, l.course_id, c.title AS course_title
        FROM lessons l
        JOIN courses c ON c.id = l.course_id
        WHERE l.id = ?
        """,
        (lesson_id,),
    ).fetchone()
    if lesson is None:
        return jsonify({"ok": False, "error": "Lesson not found."}), 404

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Ensure enrollment exists
    db.execute(
        "INSERT OR IGNORE INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
        (g.user["id"], lesson["course_id"], now_str),
    )

    existing = db.execute(
        "SELECT id FROM lesson_progress WHERE user_id = ? AND lesson_id = ?",
        (g.user["id"], lesson_id),
    ).fetchone()

    if existing:
        db.execute("DELETE FROM lesson_progress WHERE id = ?", (existing["id"],))
        completed = False
    else:
        db.execute(
            """
            INSERT INTO lesson_progress (user_id, lesson_id, course_id, completed_at)
            VALUES (?, ?, ?, ?)
            """,
            (g.user["id"], lesson_id, lesson["course_id"], now_str),
        )
        log_activity(
            db,
            g.user["id"],
            "lesson",
            f"Completed {lesson['title']}",
            lesson["course_title"],
        )
        completed = True

    db.commit()

    total_lessons = db.execute(
        "SELECT COUNT(*) FROM lessons WHERE course_id = ?", (lesson["course_id"],)
    ).fetchone()[0]
    done_lessons = db.execute(
        "SELECT COUNT(*) FROM lesson_progress WHERE user_id = ? AND course_id = ?",
        (g.user["id"], lesson["course_id"]),
    ).fetchone()[0]
    progress_pct = round((done_lessons / total_lessons) * 100) if total_lessons > 0 else 0

    return jsonify(
        {
            "ok": True,
            "completed": completed,
            "completed_count": done_lessons,
            "total_lessons": total_lessons,
            "progress_pct": progress_pct,
        }
    )


@api_bp.route("/quizzes/<slug>/submit", methods=["POST"])
def submit_quiz(slug: str):
    """Score a submitted quiz, persist attempt if signed in, and return feedback."""
    db = get_db()
    quiz = db.execute("SELECT * FROM quizzes WHERE slug = ?", (slug,)).fetchone()
    if quiz is None:
        return jsonify({"ok": False, "error": "Quiz not found."}), 404

    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers", {})
    questions = json.loads(quiz["questions_json"])

    results = []
    score = 0
    for idx, q in enumerate(questions):
        selected = answers.get(str(idx))
        try:
            selected_idx = int(selected) if selected is not None else None
        except (TypeError, ValueError):
            selected_idx = None

        correct_idx = q["answer_index"]
        is_correct = selected_idx == correct_idx
        if is_correct:
            score += 1

        results.append(
            {
                "index": idx,
                "selected_index": selected_idx,
                "correct_index": correct_idx,
                "is_correct": is_correct,
                "explanation": q["explanation"],
            }
        )

    total = len(questions)
    percentage = round((score / total) * 100) if total > 0 else 0

    saved = False
    if g.user is not None:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            """
            INSERT INTO quiz_attempts (user_id, quiz_id, score, total_questions, percentage, attempted_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (g.user["id"], quiz["id"], score, total, percentage, now_str),
        )
        log_activity(
            db,
            g.user["id"],
            "quiz",
            f"Scored {percentage}% on {quiz['title']}",
            f"{score}/{total} correct answers",
        )
        db.commit()
        saved = True

    return jsonify(
        {
            "ok": True,
            "score": score,
            "total": total,
            "percentage": percentage,
            "passed": percentage >= 60,
            "saved": saved,
            "results": results,
        }
    )


@api_bp.route("/execute", methods=["POST"])
def execute_code():
    """Execute Python code safely on the backend for the Interactive Playground."""
    payload = request.get_json(silent=True) or {}
    language = (payload.get("language") or "python").strip().lower()
    code = payload.get("code") or ""

    if language != "python":
        return jsonify(
            {
                "ok": False,
                "mode": "unsupported",
                "stderr": (
                    f"Backend sandbox handles Python execution. "
                    f"Language '{language}' runs in browser or simulated mode."
                ),
            }
        ), 400

    result = execute_python_code(code)

    if g.user is not None:
        db = get_db()
        db.execute(
            "UPDATE users SET practice_runs = practice_runs + 1 WHERE id = ?",
            (g.user["id"],),
        )
        log_activity(
            db,
            g.user["id"],
            "practice",
            "Ran Python code in Playground",
            f"Completed in {result['elapsed_ms']} ms",
        )
        db.commit()

    return jsonify(result)


@api_bp.route("/practice/record", methods=["POST"])
def record_practice_run():
    """Record a client-side JavaScript or HTML/CSS playground run for signed-in users."""
    if g.user is None:
        return jsonify({"ok": True, "saved": False})

    payload = request.get_json(silent=True) or {}
    language = (payload.get("language") or "javascript").strip()
    mode_label = (payload.get("mode") or "live").strip()

    db = get_db()
    db.execute(
        "UPDATE users SET practice_runs = practice_runs + 1 WHERE id = ?",
        (g.user["id"],),
    )
    log_activity(
        db,
        g.user["id"],
        "practice",
        f"Practiced {language.upper()} in Playground",
        f"Mode: {mode_label}",
    )
    db.commit()
    return jsonify({"ok": True, "saved": True})


@api_bp.route("/search")
def api_search():
    """Provide fast JSON search results for the navbar search box."""
    q = request.args.get("q", "").strip().lower()
    if len(q) < 2:
        return jsonify({"items": []})

    db = get_db()
    like = f"%{q}%"
    items = []

    for row in db.execute(
        "SELECT slug, title, level FROM courses WHERE LOWER(title) LIKE ? OR LOWER(language) LIKE ? LIMIT 4",
        (like, like),
    ).fetchall():
        items.append(
            {
                "type": "Course",
                "title": row["title"],
                "subtitle": row["level"],
                "url": f"/courses/{row['slug']}",
            }
        )

    for row in db.execute(
        "SELECT slug, title, category FROM tutorials WHERE LOWER(title) LIKE ? OR LOWER(category) LIKE ? LIMIT 4",
        (like, like),
    ).fetchall():
        items.append(
            {
                "type": "Tutorial",
                "title": row["title"],
                "subtitle": row["category"],
                "url": f"/tutorials/{row['slug']}",
            }
        )

    for row in db.execute(
        "SELECT slug, title, category FROM quizzes WHERE LOWER(title) LIKE ? OR LOWER(category) LIKE ? LIMIT 3",
        (like, like),
    ).fetchall():
        items.append(
            {
                "type": "Quiz",
                "title": row["title"],
                "subtitle": row["category"],
                "url": f"/quizzes/{row['slug']}",
            }
        )

    return jsonify({"items": items[:10]})
