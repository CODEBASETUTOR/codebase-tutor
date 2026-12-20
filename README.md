# CodeBase Tutor – Learn Coding Smartly

CodeBase Tutor is a full-stack educational web application built with **Python Flask**, **SQLite**, **HTML5/CSS3**, and **JavaScript**. Designed for students and beginners, it delivers structured programming courses, beginner-friendly tutorials, an interactive coding playground, multiple-choice quizzes, and a student learning dashboard.

---

## Features

- **Modern Dark Navy & Purple Glassmorphism UI**: Responsive layout for desktop, tablet, and mobile devices with custom SVG illustrations.
- **6 Structured Courses (30 Lessons)**:
  - Python Programming (Beginner)
  - Java Programming (Intermediate)
  - C Programming (Beginner)
  - C++ Programming (Intermediate)
  - HTML & CSS (Beginner)
  - JavaScript (Intermediate)
- **9 Beginner-Friendly Tutorials**: Introduction to Programming, Variables & Data Types, Operators, Conditional Statements, Loops, Functions, Arrays, Object-Oriented Programming, and Data Structures—each with code examples and interactive practice checks.
- **Interactive Code Editor (Playground)**:
  - Powered by Monaco Editor (with an automatic built-in editor fallback).
  - **Python**: Real sandboxed backend execution (`POST /api/execute`) with AST security checks and timeout protection.
  - **JavaScript**: Real isolated browser Web Worker execution with console capture.
  - **HTML & CSS**: Real live rendering inside a sandboxed `<iframe>`.
  - **Java / C / C++**: Clearly labeled **Simulated Output** mode (since no native compiler runner is attached to the web sandbox).
- **Interactive Multiple-Choice Quizzes**: Automatic grading, instant per-question explanations, final score summary, retry support, and SQLite score persistence.
- **Student Authentication & Learning Dashboard**:
  - Secure password hashing (`werkzeug.security`) and Flask session management.
  - Enrolled courses, overall progress bars, daily learning streak, coding practice stats, recent activity feed, and interactive Canvas charts.
- **Global Search, About Us & Validated Contact Form**: Search across courses, lessons, tutorials, and quizzes; contact submissions saved to SQLite.

---

## Project Structure

```text
codebase-tutor/
├── app.py                  # Flask application factory & entrypoint
├── database.py             # SQLite schema initialization, streak & activity helpers
├── seed_data.py            # Sample courses, lessons, tutorials, quizzes & demo user
├── executor.py             # Sandboxed Python code execution engine
├── requirements.txt        # Python dependencies (Flask, Werkzeug)
├── routes/
│   ├── __init__.py
│   ├── main.py             # Home, Courses, Tutorials, Quizzes, Playground, About, Contact, Search
│   ├── auth.py             # Register, Login, Logout, Dashboard, Profile
│   └── api.py              # JSON endpoints for progress, quizzes, code execution & search
├── static/
│   ├── css/style.css       # Dark navy & purple glassmorphism design system
│   └── js/
│       ├── main.js         # Navigation, live search, lesson toggle, tutorial checks
│       ├── playground.js   # Monaco/fallback editor & multi-language execution
│       ├── quiz.js         # Quiz grading & feedback UI
│       └── dashboard.js    # Canvas 2D weekly activity & progress charts
├── templates/              # Modular Jinja2 templates
└── tests/
    └── test_app.py         # Automated backend & integration tests
```

---

## Setup & Running Locally

### 1. Create and Activate Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
python app.py
```

On first startup, `codebase_tutor.db` is created and seeded automatically.

Open your browser and visit:
- **URL:** `http://127.0.0.1:5000`

### Demo Student Account (for Quick Demonstration)

- **Email:** `student@codebasetutor.edu`
- **Password:** `Tutor1234`

You can also click **Sign Up** to create a brand-new student account.

---

## Running Automated Tests

```bash
python -m unittest discover -s tests -v
```
