"""
Automated integration tests for CodeBase Tutor covering routes, authentication,
progress persistence, quiz scoring, safe Python execution, search, and contact form.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

from app import create_app, ensure_admin_from_env
from database import init_db


class CodeBaseTutorTestCase(unittest.TestCase):
    """Test suite using an isolated temporary SQLite database per test run."""

    def setUp(self) -> None:
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.environ["CODEBASE_TUTOR_DB"] = self.db_path
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        os.close(self.db_fd)
        os.environ.pop("CODEBASE_TUTOR_DB", None)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_public_pages_render(self) -> None:
        """Verify all primary public pages load successfully with expected headings."""
        pages = [
            ("/", b"Learn to Code."),
            ("/courses", b"Python Programming"),
            ("/courses/python-programming", b"Getting Started with Python"),
            ("/tutorials", b"Introduction to Programming"),
            ("/tutorials/loops", b"Loops"),
            ("/quizzes", b"Python Fundamentals Quiz"),
            ("/quizzes/python-fundamentals-quiz", b"Question 1"),
            ("/practice", b"Interactive Code Editor"),
            ("/about", b"About CodeBase Tutor"),
            ("/contact", b"Contact CodeBase Tutor"),
            ("/search?q=Python", b"Python Programming"),
        ]
        for url, expected in pages:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed GET {url}")
            self.assertIn(expected, resp.data, f"Missing expected text on {url}")

    def test_auth_registration_login_and_dashboard(self) -> None:
        """Verify student registration, password validation, dashboard access, and logout."""
        # Unauthenticated dashboard redirects to login
        dash_anon = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(dash_anon.status_code, 302)

        # Weak password rejected
        bad_reg = self.client.post(
            "/register",
            data={
                "full_name": "Test Student",
                "email": "weak@example.com",
                "password": "short",
                "confirm_password": "short",
                "preferred_language": "Python",
            },
            follow_redirects=True,
        )
        self.assertIn(b"at least 8 characters", bad_reg.data)

        # Valid registration logs user in and opens dashboard
        ok_reg = self.client.post(
            "/register",
            data={
                "full_name": "Riya Patel",
                "email": "riya@example.com",
                "password": "Password123",
                "confirm_password": "Password123",
                "preferred_language": "Python",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_reg.status_code, 200)
        self.assertIn(b"Welcome back, Riya Patel!", ok_reg.data)

        # Logout clears session
        self.client.get("/logout", follow_redirects=True)
        dash_after_logout = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(dash_after_logout.status_code, 302)

        # Demo student login works
        demo_login = self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
            follow_redirects=True,
        )
        self.assertIn(b"Aarav Sharma", demo_login.data)

    def test_lesson_completion_and_quiz_scoring(self) -> None:
        """Verify toggling lesson completion and submitting quizzes persist to SQLite."""
        self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
        )

        # Toggle lesson 4 in Python course (index 4)
        toggle_resp = self.client.post("/api/lessons/4/toggle")
        self.assertEqual(toggle_resp.status_code, 200)
        toggle_data = toggle_resp.get_json()
        self.assertTrue(toggle_data["ok"])
        self.assertTrue(toggle_data["completed"])
        self.assertGreaterEqual(toggle_data["progress_pct"], 80)

        # Submit Python quiz with all correct answers: [2, 1, 3, 1, 2, 1]
        quiz_resp = self.client.post(
            "/api/quizzes/python-fundamentals-quiz/submit",
            json={"answers": {"0": 2, "1": 1, "2": 3, "3": 1, "4": 2, "5": 1}},
        )
        self.assertEqual(quiz_resp.status_code, 200)
        quiz_data = quiz_resp.get_json()
        self.assertTrue(quiz_data["ok"])
        self.assertEqual(quiz_data["score"], 6)
        self.assertEqual(quiz_data["total"], 6)
        self.assertEqual(quiz_data["percentage"], 100)
        self.assertTrue(quiz_data["saved"])

    def test_python_sandbox_execution(self) -> None:
        """Verify safe Python execution works and unsafe imports are blocked."""
        ok_resp = self.client.post(
            "/api/execute",
            json={"language": "python", "code": "print(6 * 7)"},
        )
        self.assertEqual(ok_resp.status_code, 200)
        ok_data = ok_resp.get_json()
        self.assertTrue(ok_data["ok"])
        self.assertEqual(ok_data["stdout"].strip(), "42")

        blocked_resp = self.client.post(
            "/api/execute",
            json={"language": "python", "code": "import os\nprint(os.getcwd())"},
        )
        self.assertEqual(blocked_resp.status_code, 200)
        blocked_data = blocked_resp.get_json()
        self.assertFalse(blocked_data["ok"])
        self.assertIn("Restricted module 'os'", blocked_data["stderr"])

    def test_contact_form_validation_and_submission(self) -> None:
        """Verify contact form rejects invalid input and accepts valid submissions."""
        bad_resp = self.client.post(
            "/contact",
            data={"name": "A", "email": "bad-email", "subject": "Hi", "message": "short"},
            follow_redirects=True,
        )
        self.assertIn(b"at least 2 characters", bad_resp.data)

        ok_resp = self.client.post(
            "/contact",
            data={
                "name": "Meera Nair",
                "email": "meera@example.com",
                "subject": "Faculty Demo",
                "message": "Excited to evaluate the CodeBase Tutor mini project!",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertIn(b"Your message has been received and saved!", ok_resp.data)

    def test_contact_form_resend_forwarding(self) -> None:
        """Verify contact form prefers Resend HTTPS API when RESEND_API_KEY is set."""
        env = {"RESEND_API_KEY": "re_test_key_123"}
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.__enter__.return_value = mock_resp

        with patch.dict(os.environ, env, clear=False), patch(
            "routes.main.urllib.request.urlopen", return_value=mock_resp
        ) as mock_urlopen, patch("routes.main.smtplib.SMTP") as mock_smtp:
            resp = self.client.post(
                "/contact",
                data={
                    "name": "Ananya Iyer",
                    "email": "ananya@example.com",
                    "subject": "Java Course Question",
                    "message": "Where should I start with Java OOP concepts?",
                },
                follow_redirects=True,
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"Your message has been received and saved!", resp.data)
            mock_smtp.assert_not_called()
            mock_urlopen.assert_called_once()
            sent_req = mock_urlopen.call_args[0][0]
            self.assertEqual(sent_req.full_url, "https://api.resend.com/emails")
            self.assertEqual(
                sent_req.get_header("Authorization"), "Bearer re_test_key_123"
            )
            payload = json.loads(sent_req.data.decode("utf-8"))
            self.assertEqual(payload["to"], ["3mrakesh29@gmail.com"])
            self.assertEqual(payload["reply_to"], "ananya@example.com")
            self.assertEqual(payload["subject"], "[CodeBase Support] Java Course Question")
            self.assertIn("Where should I start with Java OOP concepts?", payload["text"])

    def test_forgot_password_resend_otp(self) -> None:
        """Verify forgot-password OTP uses Resend HTTPS API with Idempotency-Key when RESEND_API_KEY is set."""
        env = {"RESEND_API_KEY": "re_otp_test_key"}
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.__enter__.return_value = mock_resp

        with patch.dict(os.environ, env, clear=False), patch(
            "routes.auth.urllib.request.urlopen", return_value=mock_resp
        ) as mock_urlopen, patch("routes.auth.smtplib.SMTP") as mock_smtp:
            resp = self.client.post(
                "/forgot-password",
                data={"email": "student@codebasetutor.edu"},
                follow_redirects=True,
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"6-digit verification code has been sent", resp.data)
            mock_smtp.assert_not_called()
            mock_urlopen.assert_called_once()
            sent_req = mock_urlopen.call_args[0][0]
            self.assertEqual(sent_req.full_url, "https://api.resend.com/emails")
            self.assertEqual(
                sent_req.get_header("Authorization"), "Bearer re_otp_test_key"
            )
            self.assertTrue(sent_req.get_header("Idempotency-key"))
            payload = json.loads(sent_req.data.decode("utf-8"))
            self.assertEqual(payload["to"], ["student@codebasetutor.edu"])
            self.assertIn("Password Reset Code", payload["subject"])
            self.assertRegex(payload["text"], r"\b\d{6}\b")

    def test_contact_form_email_forwarding(self) -> None:
        """Verify contact form forwards submissions to 3mrakesh29@gmail.com when SMTP is configured."""
        smtp_env = {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "587",
            "SMTP_USER": "sender@example.com",
            "SMTP_PASSWORD": "secret",
            "SMTP_FROM": "sender@example.com",
        }
        with patch.dict(os.environ, smtp_env, clear=False), patch(
            "routes.main.smtplib.SMTP"
        ) as mock_smtp:
            mock_server = MagicMock()
            mock_smtp.return_value.__enter__.return_value = mock_server

            resp = self.client.post(
                "/contact",
                data={
                    "name": "Kiran Rao",
                    "email": "kiran@example.com",
                    "subject": "Python Help",
                    "message": "I need help understanding loops in Python.",
                },
                follow_redirects=True,
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn(b"Your message has been received and saved!", resp.data)
            mock_server.starttls.assert_called_once()
            mock_server.login.assert_called_once_with("sender@example.com", "secret")
            mock_server.send_message.assert_called_once()
            sent_msg = mock_server.send_message.call_args[0][0]
            self.assertEqual(sent_msg["To"], "3mrakesh29@gmail.com")
            self.assertEqual(sent_msg["Reply-To"], "kiran@example.com")
            self.assertEqual(sent_msg["Subject"], "[CodeBase Support] Python Help")
            self.assertIn("I need help understanding loops in Python.", sent_msg.get_body(("plain",)).get_content())

    def test_api_search(self) -> None:
        """Verify JSON quick-search endpoint returns relevant items."""
        resp = self.client.get("/api/search?q=loops")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        titles = [item["title"] for item in data["items"]]
        self.assertIn("Loops", titles)

    def test_additive_migration_preserves_existing_data(self) -> None:
        """Verify init_db() adds new columns/tables without altering existing student progress."""
        fd, legacy_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            conn = sqlite3.connect(legacy_path)
            conn.executescript(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    bio TEXT DEFAULT '',
                    preferred_language TEXT DEFAULT 'Python',
                    streak_days INTEGER DEFAULT 0,
                    last_active_date TEXT DEFAULT NULL,
                    practice_runs INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE courses (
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
                CREATE TABLE lessons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    course_id INTEGER NOT NULL,
                    slug TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    content_html TEXT NOT NULL,
                    code_sample TEXT NOT NULL,
                    playground_lang TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL DEFAULT 15,
                    lesson_order INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE enrollments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    course_id INTEGER NOT NULL,
                    enrolled_at TEXT NOT NULL
                );
                CREATE TABLE lesson_progress (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    lesson_id INTEGER NOT NULL,
                    course_id INTEGER NOT NULL,
                    completed_at TEXT NOT NULL
                );
                INSERT INTO users (full_name, email, password_hash, created_at)
                VALUES ('Legacy Student', 'legacy@example.com', 'hash123', '2026-01-01 00:00:00');
                INSERT INTO courses (slug, title, description, level, language, icon_key, accent_color)
                VALUES ('py', 'Python', 'Desc', 'Beginner', 'Python', 'py', '#38bdf8');
                INSERT INTO lessons (course_id, slug, title, summary, content_html, code_sample, playground_lang)
                VALUES (1, 'l1', 'Lesson 1', 'Sum', '<p>Hi</p>', 'print(1)', 'python');
                INSERT INTO enrollments (user_id, course_id, enrolled_at)
                VALUES (1, 1, '2026-01-01 00:00:00');
                INSERT INTO lesson_progress (user_id, lesson_id, course_id, completed_at)
                VALUES (1, 1, 1, '2026-01-01 00:05:00');
                """
            )
            conn.commit()
            conn.close()

            prev_db = os.environ.get("CODEBASE_TUTOR_DB")
            os.environ["CODEBASE_TUTOR_DB"] = legacy_path
            try:
                init_db()
            finally:
                if prev_db is not None:
                    os.environ["CODEBASE_TUTOR_DB"] = prev_db
                else:
                    os.environ.pop("CODEBASE_TUTOR_DB", None)

            conn = sqlite3.connect(legacy_path)
            conn.row_factory = sqlite3.Row
            cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            self.assertTrue({"role", "last_login_at", "last_seen_at"}.issubset(cols))
            user = conn.execute("SELECT * FROM users WHERE email = 'legacy@example.com'").fetchone()
            self.assertEqual(user["role"], "student")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM lesson_progress").fetchone()[0], 1)
            login_table = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='login_logs'"
            ).fetchone()
            self.assertIsNotNone(login_table)
            conn.close()
        finally:
            if os.path.exists(legacy_path):
                os.remove(legacy_path)

    def test_create_admin_cli_and_admin_access_control(self) -> None:
        """Verify create-admin CLI command, student 403 restriction, and admin dashboard access."""
        # Register a dedicated admin candidate user
        self.client.post(
            "/register",
            data={
                "full_name": "Faculty Admin",
                "email": "admin@example.com",
                "password": "AdminPass123",
                "confirm_password": "AdminPass123",
                "preferred_language": "Python",
            },
        )
        self.client.get("/logout")

        runner = self.app.test_cli_runner()

        # Unknown email fails
        missing_res = runner.invoke(args=["create-admin", "--email", "nobody@example.com"], input="y\n")
        self.assertNotEqual(missing_res.exit_code, 0)
        self.assertIn("No account found", missing_res.output)

        # Declining confirmation aborts without promoting
        abort_res = runner.invoke(args=["create-admin", "--email", "admin@example.com"], input="n\n")
        self.assertNotEqual(abort_res.exit_code, 0)

        # Confirming promotes the existing user
        ok_res = runner.invoke(args=["create-admin", "--email", "admin@example.com"], input="y\n")
        self.assertEqual(ok_res.exit_code, 0)
        self.assertIn("promoted to admin", ok_res.output)

        # Anonymous user redirected from /admin/
        anon_resp = self.client.get("/admin/", follow_redirects=False)
        self.assertEqual(anon_resp.status_code, 302)

        # Student user receives 403 across admin pages and CSV exports
        self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
        )
        for path in (
            "/admin/",
            "/admin/students",
            "/admin/students/1",
            "/admin/login-history",
            "/admin/export/students.csv",
            "/admin/export/progress.csv",
            "/admin/export/login-history.csv",
        ):
            blocked = self.client.get(path)
            self.assertEqual(blocked.status_code, 403, f"Expected 403 for student on {path}")
        self.client.get("/logout")

        # Admin login succeeds and opens Admin Dashboard
        login_resp = self.client.post(
            "/login",
            data={"email": "admin@example.com", "password": "AdminPass123"},
            follow_redirects=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b"Admin Dashboard", login_resp.data)

    def test_login_tracking_progress_calculations_and_csv_exports(self) -> None:
        """Verify login count accuracy, page refresh non-counting, active status, progress, and CSVs."""
        # Create and promote admin account
        self.client.post(
            "/register",
            data={
                "full_name": "Site Admin",
                "email": "siteadmin@example.com",
                "password": "AdminPass123",
                "confirm_password": "AdminPass123",
                "preferred_language": "Python",
            },
        )
        self.client.get("/logout")
        runner = self.app.test_cli_runner()
        res = runner.invoke(args=["create-admin", "--email", "siteadmin@example.com"], input="y\n")
        self.assertEqual(res.exit_code, 0)

        # Demo student logs in twice, refreshing pages multiple times in between
        self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
        )
        self.client.get("/dashboard")
        self.client.get("/courses")
        self.client.get("/courses/python-programming")
        self.client.get("/logout")

        self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
        )
        self.client.get("/dashboard")
        self.client.get("/logout")

        # Verify DB login_logs count is exactly 2 for student@codebasetutor.edu
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        demo_user = conn.execute(
            "SELECT id, last_login_at, last_seen_at FROM users WHERE email = 'student@codebasetutor.edu'"
        ).fetchone()
        login_count = conn.execute(
            "SELECT COUNT(*) FROM login_logs WHERE user_id = ?", (demo_user["id"],)
        ).fetchone()[0]
        self.assertEqual(login_count, 2)
        self.assertIsNotNone(demo_user["last_login_at"])
        self.assertIsNotNone(demo_user["last_seen_at"])
        conn.close()

        # Log in as admin and inspect dashboard, students, student detail, login history, and CSV exports
        self.client.post(
            "/login",
            data={"email": "siteadmin@example.com", "password": "AdminPass123"},
        )

        dash = self.client.get("/admin/")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Total Registered Students", dash.data)
        self.assertIn(b"Aarav Sharma", dash.data)

        students_page = self.client.get("/admin/students?q=Aarav")
        self.assertEqual(students_page.status_code, 200)
        self.assertIn(b"student@codebasetutor.edu", students_page.data)
        self.assertIn(b"47%", students_page.data)  # 7 of 15 lessons = 47%

        detail_page = self.client.get(f"/admin/students/{demo_user['id']}")
        self.assertEqual(detail_page.status_code, 200)
        self.assertIn(b"Python Programming", detail_page.data)
        self.assertIn(b"60%", detail_page.data)  # 3 of 5 Python lessons

        history_page = self.client.get("/admin/login-history?role=student")
        self.assertEqual(history_page.status_code, 200)
        self.assertIn(b"student@codebasetutor.edu", history_page.data)

        # Verify 15-minute active window calculation when last_seen_at is pushed >15m ago
        conn = sqlite3.connect(self.db_path)
        stale_ts = (datetime.now(timezone.utc) - timedelta(minutes=25)).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute("UPDATE users SET last_seen_at = ? WHERE id = ?", (stale_ts, demo_user["id"]))
        conn.commit()
        conn.close()
        active_filter_page = self.client.get("/admin/students?status=active")
        self.assertEqual(active_filter_page.status_code, 200)
        self.assertNotIn(b"student@codebasetutor.edu", active_filter_page.data)

        # Verify CSV exports have accurate data and zero secrets/password hashes
        for export_url in (
            "/admin/export/students.csv",
            "/admin/export/progress.csv",
            "/admin/export/login-history.csv",
        ):
            csv_resp = self.client.get(export_url)
            self.assertEqual(csv_resp.status_code, 200)
            self.assertIn("text/csv", csv_resp.content_type)
            body = csv_resp.data.decode("utf-8")
            self.assertNotIn("password_hash", body)
            self.assertNotIn("scrypt:", body)
            self.assertNotIn("pbkdf2:", body)
            self.assertNotIn("codebase-tutor-dev-secret", body)
            parsed = list(csv.reader(io.StringIO(body)))
            self.assertGreaterEqual(len(parsed), 2)

        students_csv = list(csv.reader(io.StringIO(self.client.get("/admin/export/students.csv").data.decode("utf-8"))))
        self.assertEqual(len(students_csv[0]), len(students_csv[1]))
        aarav_row = next(r for r in students_csv[1:] if r[2] == "student@codebasetutor.edu")
        self.assertEqual(aarav_row[7], "7")   # completed_lessons
        self.assertEqual(aarav_row[8], "15")  # total_lessons
        self.assertEqual(aarav_row[9], "8")   # remaining_lessons
        self.assertEqual(aarav_row[11], "2")  # login_count

    def test_forgot_and_reset_password_flows(self) -> None:
        """Verify 6-digit email OTP verification, brute-force lockout, and admin reset link fallback."""
        # Login page includes Forgot password link
        login_page = self.client.get("/login")
        self.assertEqual(login_page.status_code, 200)
        self.assertIn(b"/forgot-password", login_page.data)
        self.assertIn(b"Forgot password?", login_page.data)

        # Without SMTP configured, /forgot-password warns and does not mutate or leak tokens
        no_smtp_resp = self.client.post(
            "/forgot-password",
            data={"email": "student@codebasetutor.edu"},
            follow_redirects=True,
        )
        self.assertEqual(no_smtp_resp.status_code, 200)
        self.assertIn(b"Email delivery is not configured", no_smtp_resp.data)

        # With SMTP configured, requesting a code emails a 6-digit OTP
        mock_smtp = MagicMock()
        mock_smtp_cm = MagicMock()
        mock_smtp_cm.__enter__.return_value = mock_smtp
        smtp_env = {
            "SMTP_HOST": "smtp.example.com",
            "SMTP_PORT": "587",
            "SMTP_USER": "mailer@example.com",
            "SMTP_PASSWORD": "secret",
        }
        with patch.dict(os.environ, smtp_env), patch(
            "routes.auth.smtplib.SMTP", return_value=mock_smtp_cm
        ):
            # Unknown email returns non-enumerating redirect without sending email
            unknown_resp = self.client.post(
                "/forgot-password",
                data={"email": "unknown@example.com"},
                follow_redirects=True,
            )
            self.assertEqual(unknown_resp.status_code, 200)
            self.assertFalse(mock_smtp.send_message.called)
            self.assertIn(b"6-digit verification code has been sent", unknown_resp.data)

            # Known student email sends 6-digit OTP
            ok_req = self.client.post(
                "/forgot-password",
                data={"email": "student@codebasetutor.edu"},
                follow_redirects=True,
            )
            self.assertEqual(ok_req.status_code, 200)
            self.assertTrue(mock_smtp.send_message.called)
            sent_msg = mock_smtp.send_message.call_args[0][0]
            plain_body = sent_msg.get_body(preferencelist=("plain",)).get_content()
            otp_match = re.search(r"verification code is:\s*(\d{6})", plain_body)
            self.assertIsNotNone(otp_match)
            otp_code = otp_match.group(1)

        # Ensure raw OTP is NOT stored in SQLite (stored as salted SHA-256)
        conn = sqlite3.connect(self.db_path)
        stored_hashes = [
            r[0] for r in conn.execute("SELECT token_hash FROM password_reset_tokens").fetchall()
        ]
        self.assertEqual(len(stored_hashes), 1)
        self.assertIn("$", stored_hashes[0])
        self.assertNotIn(otp_code, stored_hashes[0])
        conn.close()

        # Wrong OTP increments attempt counter and locks out after 5 failed tries
        wrong_code = "000000" if otp_code != "000000" else "999999"
        for attempt in range(4):
            bad_try = self.client.post(
                "/verify-reset-code",
                data={
                    "email": "student@codebasetutor.edu",
                    "otp_code": wrong_code,
                    "new_password": "VerifiedPass123",
                    "confirm_password": "VerifiedPass123",
                },
                follow_redirects=True,
            )
            self.assertIn(b"Invalid verification code", bad_try.data, f"Attempt {attempt + 1}")

        lockout_try = self.client.post(
            "/verify-reset-code",
            data={
                "email": "student@codebasetutor.edu",
                "otp_code": wrong_code,
                "new_password": "VerifiedPass123",
                "confirm_password": "VerifiedPass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Too many incorrect attempts", lockout_try.data)

        # Even the previously issued OTP cannot be used once locked out
        locked_valid = self.client.post(
            "/verify-reset-code",
            data={
                "email": "student@codebasetutor.edu",
                "otp_code": otp_code,
                "new_password": "VerifiedPass123",
                "confirm_password": "VerifiedPass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Invalid or expired verification code", locked_valid.data)

        # Request a fresh OTP, verify it, and log in with new password
        mock_smtp.reset_mock()
        with patch.dict(os.environ, smtp_env), patch(
            "routes.auth.smtplib.SMTP", return_value=mock_smtp_cm
        ):
            self.client.post(
                "/forgot-password",
                data={"email": "student@codebasetutor.edu"},
                follow_redirects=True,
            )
            fresh_body = mock_smtp.send_message.call_args[0][0].get_body(
                preferencelist=("plain",)
            ).get_content()
            fresh_otp = re.search(r"verification code is:\s*(\d{6})", fresh_body).group(1)

        ok_verify = self.client.post(
            "/verify-reset-code",
            data={
                "email": "student@codebasetutor.edu",
                "otp_code": fresh_otp,
                "new_password": "VerifiedPass123",
                "confirm_password": "VerifiedPass123",
            },
            follow_redirects=True,
        )
        self.assertEqual(ok_verify.status_code, 200)
        self.assertIn(b"Email verified and password updated!", ok_verify.data)

        # Reusing the consumed OTP fails
        reuse_otp = self.client.post(
            "/verify-reset-code",
            data={
                "email": "student@codebasetutor.edu",
                "otp_code": fresh_otp,
                "new_password": "AnotherPass123",
                "confirm_password": "AnotherPass123",
            },
            follow_redirects=True,
        )
        self.assertIn(b"Invalid or expired verification code", reuse_otp.data)

        # Old password fails, new password succeeds
        old_pw_login = self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "Tutor1234"},
            follow_redirects=True,
        )
        self.assertIn(b"Invalid email or password", old_pw_login.data)

        verified_login = self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "VerifiedPass123"},
            follow_redirects=True,
        )
        self.assertIn(b"Aarav Sharma", verified_login.data)
        self.client.get("/logout")

        # Register an admin and verify admin-issued reset link fallback still works
        self.client.post(
            "/register",
            data={
                "full_name": "Reset Admin",
                "email": "resetadmin@example.com",
                "password": "AdminPass123",
                "confirm_password": "AdminPass123",
                "preferred_language": "Python",
            },
        )
        self.client.get("/logout")
        res = self.app.test_cli_runner().invoke(
            args=["create-admin", "--email", "resetadmin@example.com"], input="y\n"
        )
        self.assertEqual(res.exit_code, 0)

        self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "VerifiedPass123"},
        )
        student_forbidden = self.client.post("/admin/students/1/reset-link")
        self.assertEqual(student_forbidden.status_code, 403)
        self.client.get("/logout")

        self.client.post(
            "/login",
            data={"email": "resetadmin@example.com", "password": "AdminPass123"},
        )
        gen_resp = self.client.post(
            "/admin/students/1/reset-link", follow_redirects=True
        )
        self.assertEqual(gen_resp.status_code, 200)
        match = re.search(rb"/reset-password/([A-Za-z0-9_-]+)", gen_resp.data)
        self.assertIsNotNone(match)
        raw_token = match.group(1).decode("utf-8")
        self.client.get("/logout")

        ok_reset = self.client.post(
            f"/reset-password/{raw_token}",
            data={"new_password": "NewTutor999", "confirm_password": "NewTutor999"},
            follow_redirects=True,
        )
        self.assertEqual(ok_reset.status_code, 200)
        self.assertIn(b"password has been reset successfully", ok_reset.data)

        new_login = self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "NewTutor999"},
            follow_redirects=True,
        )
        self.assertIn(b"Aarav Sharma", new_login.data)

    def test_ensure_admin_from_env_bootstrap_and_password_reset(self) -> None:
        """Verify ADMIN_EMAIL / ADMIN_PASSWORD env bootstrap creates, resets, and promotes admins."""
        # No admin exists by default when env vars are unset
        conn = sqlite3.connect(self.db_path)
        admin_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]
        conn.close()
        self.assertEqual(admin_cnt, 0)

        # Setting ADMIN_EMAIL + ADMIN_PASSWORD creates admin and allows login to /admin/
        with patch.dict(
            os.environ,
            {
                "ADMIN_EMAIL": "renderadmin@example.com",
                "ADMIN_PASSWORD": "RenderPass123",
                "ADMIN_NAME": "Render Admin",
            },
        ):
            ensure_admin_from_env()

        login_ok = self.client.post(
            "/login",
            data={"email": "renderadmin@example.com", "password": "RenderPass123"},
            follow_redirects=True,
        )
        self.assertEqual(login_ok.status_code, 200)
        self.assertIn(b"Admin Dashboard", login_ok.data)
        self.client.get("/logout")

        # Updating ADMIN_PASSWORD resets the admin password on next startup
        with patch.dict(
            os.environ,
            {
                "ADMIN_EMAIL": "renderadmin@example.com",
                "ADMIN_PASSWORD": "UpdatedPass999",
            },
        ):
            ensure_admin_from_env()

        old_pw = self.client.post(
            "/login",
            data={"email": "renderadmin@example.com", "password": "RenderPass123"},
            follow_redirects=True,
        )
        self.assertIn(b"Invalid email or password", old_pw.data)

        new_pw = self.client.post(
            "/login",
            data={"email": "renderadmin@example.com", "password": "UpdatedPass999"},
            follow_redirects=True,
        )
        self.assertIn(b"Admin Dashboard", new_pw.data)
        self.client.get("/logout")

        # Existing student email passed as ADMIN_EMAIL is promoted to admin
        with patch.dict(
            os.environ,
            {
                "ADMIN_EMAIL": "student@codebasetutor.edu",
                "ADMIN_PASSWORD": "PromotedPass123",
            },
        ):
            ensure_admin_from_env()

        promoted = self.client.post(
            "/login",
            data={"email": "student@codebasetutor.edu", "password": "PromotedPass123"},
            follow_redirects=True,
        )
        self.assertIn(b"Admin Dashboard", promoted.data)


if __name__ == "__main__":
    unittest.main()
