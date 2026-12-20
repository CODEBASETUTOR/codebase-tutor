"""
Initial educational seed data for CodeBase Tutor:
- 6 structured programming courses with 5 lessons each (30 lessons total)
- 9 beginner-friendly core tutorials with interactive practice questions
- 6 multiple-choice quizzes (6-7 questions each)
- 1 demo student account for instant faculty demonstration
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from werkzeug.security import generate_password_hash

from database import get_db_path


COURSES_DATA = [
    {
        "slug": "python-programming",
        "title": "Python Programming",
        "description": "Learn Python from scratch—clean syntax, data structures, functions, and problem solving for modern software & AI.",
        "level": "Beginner",
        "language": "Python",
        "icon_key": "python",
        "accent_color": "#38bdf8",
        "display_order": 1,
        "lessons": [
            {
                "slug": "python-getting-started",
                "title": "Getting Started with Python",
                "summary": "Write your first Python script, understand print() output, comments, and dynamic variables.",
                "duration_minutes": 12,
                "playground_lang": "python",
                "code_sample": '# Welcome to Python Programming!\nname = "Maya"\ncourse = "CodeBase Tutor"\nlesson = 1\n\nprint(f"Hello, {name}! Welcome to {course}.")\nprint("Current Lesson:", lesson)\nprint("2 + 3 * 4 =", 2 + 3 * 4)',
                "content_html": """
                <h3>Why Learn Python?</h3>
                <p>Python is famous for its clean, readable syntax that reads almost like plain English. It powers web backends, data science, automation, and machine learning.</p>
                <h3>Your First Program</h3>
                <p>Use the built-in <code>print()</code> function to display text or numbers. Comments start with <code>#</code> and are ignored by Python when running your code.</p>
                <ul>
                    <li><strong>Variables</strong> store values without needing explicit type declarations.</li>
                    <li><strong>f-strings</strong> like <code>f"Hello, {name}"</code> embed variables cleanly inside strings.</li>
                    <li><strong>Indentation</strong> defines code blocks in Python—always use 4 spaces consistently.</li>
                </ul>
                """,
            },
            {
                "slug": "python-variables-types",
                "title": "Variables & Core Data Types",
                "summary": "Explore integers, floats, strings, booleans, and type conversion in Python.",
                "duration_minutes": 15,
                "playground_lang": "python",
                "code_sample": 'age = 20               # int\ngpa = 3.85             # float\nstudent = "Alex"       # str\nis_enrolled = True     # bool\n\nprint(type(age), type(gpa), type(student), type(is_enrolled))\nscore_text = "95"\nscore_num = int(score_text) + 5\nprint("Updated score:", score_num)',
                "content_html": """
                <h3>Core Built-in Types</h3>
                <p>Every value in Python has a data type. Knowing the four fundamental types lets you model real-world information:</p>
                <ul>
                    <li><code>int</code>: Whole numbers like <code>42</code> or <code>-7</code></li>
                    <li><code>float</code>: Decimal numbers like <code>3.14</code></li>
                    <li><code>str</code>: Text wrapped in single or double quotes</li>
                    <li><code>bool</code>: Logical values <code>True</code> or <code>False</code></li>
                </ul>
                <p>Use <code>int()</code>, <code>float()</code>, and <code>str()</code> to convert between compatible types.</p>
                """,
            },
            {
                "slug": "python-control-flow",
                "title": "Conditionals & Loops",
                "summary": "Make decisions with if/elif/else and automate repetition with for and while loops.",
                "duration_minutes": 18,
                "playground_lang": "python",
                "code_sample": 'marks = 84\n\nif marks >= 90:\n    grade = "A+"\nelif marks >= 80:\n    grade = "A"\nelse:\n    grade = "B"\n\nprint("Grade:", grade)\n\nfor i in range(1, 6):\n    print(f"Square of {i} is {i * i}")',
                "content_html": """
                <h3>Decision Making with if / elif / else</h3>
                <p>Python evaluates conditions from top to bottom and runs the first indented block whose condition is <code>True</code>.</p>
                <h3>Repeating Work with Loops</h3>
                <p>A <code>for</code> loop iterates over sequences such as <code>range(1, 6)</code>, lists, or strings. A <code>while</code> loop continues as long as a condition remains true.</p>
                """,
            },
            {
                "slug": "python-lists-dicts",
                "title": "Lists & Dictionaries",
                "summary": "Store ordered collections in lists and key-value records in dictionaries.",
                "duration_minutes": 20,
                "playground_lang": "python",
                "code_sample": 'languages = ["Python", "JavaScript", "C++"]\nlanguages.append("Java")\nprint("Languages:", languages)\n\nstudent = {\n    "name": "Riya",\n    "completed": 4,\n    "streak": 7\n}\nprint(f"{student[\'name\']} has a {student[\'streak\']}-day streak!")',
                "content_html": """
                <h3>Python Lists</h3>
                <p>Lists hold ordered, mutable items inside square brackets <code>[...]</code>. Access items using zero-based indices like <code>languages[0]</code>.</p>
                <h3>Dictionaries</h3>
                <p>Dictionaries map unique keys to values inside curly braces <code>{"key": value}</code>, enabling fast lookups by name instead of position.</p>
                """,
            },
            {
                "slug": "python-functions",
                "title": "Reusable Functions",
                "summary": "Organize logic into clean functions with parameters, default arguments, and return values.",
                "duration_minutes": 16,
                "playground_lang": "python",
                "code_sample": 'def calculate_average(scores):\n    if not scores:\n        return 0\n    return sum(scores) / len(scores)\n\nquiz_scores = [88, 92, 79, 95]\navg = calculate_average(quiz_scores)\nprint(f"Average Quiz Score: {avg:.2f}%")',
                "content_html": """
                <h3>Defining Functions with def</h3>
                <p>Functions break large programs into small, testable building blocks. Use <code>return</code> to send a computed result back to the caller.</p>
                <p>Keeping functions focused on one clear job makes your codebase easier to debug and reuse.</p>
                """,
            },
        ],
    },
    {
        "slug": "java-programming",
        "title": "Java Programming",
        "description": "Master strongly-typed object-oriented programming, classes, interfaces, and robust backend patterns in Java.",
        "level": "Intermediate",
        "language": "Java",
        "icon_key": "java",
        "accent_color": "#f97316",
        "display_order": 2,
        "lessons": [
            {
                "slug": "java-class-structure",
                "title": "Anatomy of a Java Program",
                "summary": "Understand classes, the main() entry point, compilation to bytecode, and System.out.println.",
                "duration_minutes": 15,
                "playground_lang": "java",
                "code_sample": 'public class Main {\n    public static void main(String[] args) {\n        String platform = "CodeBase Tutor";\n        int modules = 5;\n        System.out.println("Welcome to Java on " + platform);\n        System.out.println("Total modules: " + modules);\n    }\n}',
                "content_html": """
                <h3>Write Once, Run Anywhere</h3>
                <p>Java compiles source code (<code>.java</code>) into platform-independent bytecode (<code>.class</code>) executed by the Java Virtual Machine (JVM).</p>
                <h3>The main() Method</h3>
                <p>Every standalone Java application begins execution inside <code>public static void main(String[] args)</code>.</p>
                """,
            },
            {
                "slug": "java-types-operators",
                "title": "Primitive Types & Operators",
                "summary": "Work with int, double, char, boolean, String objects, and strong static typing.",
                "duration_minutes": 16,
                "playground_lang": "java",
                "code_sample": 'public class Main {\n    public static void main(String[] args) {\n        int credits = 4;\n        double gpa = 3.92;\n        boolean passed = gpa >= 2.0;\n        System.out.println("Credits: " + credits + ", Passed: " + passed);\n    }\n}',
                "content_html": """
                <h3>Static Typing in Java</h3>
                <p>Java checks variable types at compile time, catching type mismatches early before your program runs.</p>
                <ul>
                    <li><code>int</code> (32-bit integer) and <code>long</code> (64-bit integer)</li>
                    <li><code>double</code> for floating-point math</li>
                    <li><code>boolean</code> for <code>true</code> / <code>false</code> flags</li>
                </ul>
                """,
            },
            {
                "slug": "java-control-arrays",
                "title": "Control Flow & Arrays",
                "summary": "Use switch expressions, enhanced for-each loops, and fixed-size typed arrays.",
                "duration_minutes": 18,
                "playground_lang": "java",
                "code_sample": 'public class Main {\n    public static void main(String[] args) {\n        int[] scores = {85, 90, 78, 94};\n        int total = 0;\n        for (int s : scores) {\n            total += s;\n        }\n        System.out.println("Total score: " + total);\n    }\n}',
                "content_html": """
                <h3>Typed Arrays</h3>
                <p>Arrays in Java hold a fixed number of elements of the same type, such as <code>int[] scores</code>. The enhanced <code>for (int s : scores)</code> loop cleanly traverses every element.</p>
                """,
            },
            {
                "slug": "java-oop-classes",
                "title": "Classes, Constructors & Objects",
                "summary": "Design custom blueprints with fields, constructors, encapsulation, and instance methods.",
                "duration_minutes": 22,
                "playground_lang": "java",
                "code_sample": 'class Student {\n    String name;\n    int streak;\n\n    Student(String name, int streak) {\n        this.name = name;\n        this.streak = streak;\n    }\n\n    void greet() {\n        System.out.println(name + " streak: " + streak + " days");\n    }\n}\n\npublic class Main {\n    public static void main(String[] args) {\n        Student s = new Student("Arjun", 12);\n        s.greet();\n    }\n}',
                "content_html": """
                <h3>Object-Oriented Thinking</h3>
                <p>A <strong>class</strong> is a blueprint, and an <strong>object</strong> is a concrete instance created with <code>new</code>. Constructors initialize object state cleanly when created.</p>
                """,
            },
            {
                "slug": "java-inheritance-collections",
                "title": "Inheritance & ArrayList",
                "summary": "Extend parent classes, override methods, and store dynamic data in ArrayList.",
                "duration_minutes": 20,
                "playground_lang": "java",
                "code_sample": 'import java.util.ArrayList;\n\npublic class Main {\n    public static void main(String[] args) {\n        ArrayList<String> topics = new ArrayList<>();\n        topics.add("Classes");\n        topics.add("Inheritance");\n        topics.add("Interfaces");\n        System.out.println("Topics count: " + topics.size());\n    }\n}',
                "content_html": """
                <h3>Dynamic Collections</h3>
                <p>Unlike fixed arrays, <code>ArrayList&lt;T&gt;</code> grows dynamically as you add items, making it ideal for real-world applications.</p>
                """,
            },
        ],
    },
    {
        "slug": "c-programming",
        "title": "C Programming",
        "description": "Build rock-solid systems foundations with pointers, memory layout, structs, and fast procedural programming.",
        "level": "Beginner",
        "language": "C",
        "icon_key": "c",
        "accent_color": "#60a5fa",
        "display_order": 3,
        "lessons": [
            {
                "slug": "c-basics-stdio",
                "title": "Hello C & Standard I/O",
                "summary": "Learn #include directives, printf formatting specifiers, and the C compilation pipeline.",
                "duration_minutes": 14,
                "playground_lang": "c",
                "code_sample": '#include <stdio.h>\n\nint main(void) {\n    int year = 2026;\n    printf("Hello from C Programming!\\n");\n    printf("CodeBase Tutor %d\\n", year);\n    return 0;\n}',
                "content_html": """
                <h3>The Foundation of Modern Computing</h3>
                <p>C gives you direct control over memory and hardware. Operating systems, embedded firmware, and language runtimes are built in C.</p>
                <p>Include <code>&lt;stdio.h&gt;</code> to use <code>printf()</code> with format specifiers like <code>%d</code> (integers), <code>%f</code> (floats), and <code>%s</code> (strings).</p>
                """,
            },
            {
                "slug": "c-variables-loops",
                "title": "Data Types, Conditions & Loops",
                "summary": "Use int, float, char, conditional branching, and for/while loops in C.",
                "duration_minutes": 16,
                "playground_lang": "c",
                "code_sample": '#include <stdio.h>\n\nint main(void) {\n    int sum = 0;\n    for (int i = 1; i <= 5; i++) {\n        sum += i;\n    }\n    printf("Sum 1..5 = %d\\n", sum);\n    return 0;\n}',
                "content_html": """
                <h3>Fast Execution</h3>
                <p>C compiles directly to native machine instructions. Notice how loop counters like <code>int i = 1</code> can be scoped directly inside the <code>for</code> statement.</p>
                """,
            },
            {
                "slug": "c-arrays-strings",
                "title": "Arrays & Null-Terminated Strings",
                "summary": "Work with contiguous memory arrays and character arrays ending with '\\0'.",
                "duration_minutes": 18,
                "playground_lang": "c",
                "code_sample": '#include <stdio.h>\n\nint main(void) {\n    int nums[4] = {10, 20, 30, 40};\n    char lang[] = "C99";\n    printf("Language: %s, First: %d\\n", lang, nums[0]);\n    return 0;\n}',
                "content_html": """
                <h3>Contiguous Memory</h3>
                <p>In C, strings are simply <code>char</code> arrays terminated by a special null character <code>'\\0'</code>.</p>
                """,
            },
            {
                "slug": "c-pointers-intro",
                "title": "Pointers & Memory Addresses",
                "summary": "Demystify & (address-of) and * (dereference) operators to understand memory.",
                "duration_minutes": 22,
                "playground_lang": "c",
                "code_sample": '#include <stdio.h>\n\nint main(void) {\n    int value = 42;\n    int *ptr = &value;\n    *ptr = 99;\n    printf("Updated value via pointer: %d\\n", value);\n    return 0;\n}',
                "content_html": """
                <h3>What Is a Pointer?</h3>
                <p>A pointer is a variable that stores the memory address of another variable. Using <code>*ptr</code> lets a function modify caller variables directly.</p>
                """,
            },
            {
                "slug": "c-structs-functions",
                "title": "Functions & Structs",
                "summary": "Group related data fields with struct and write modular C functions.",
                "duration_minutes": 18,
                "playground_lang": "c",
                "code_sample": '#include <stdio.h>\n\nstruct Point {\n    int x;\n    int y;\n};\n\nint main(void) {\n    struct Point p = {3, 4};\n    printf("Point(%d, %d)\\n", p.x, p.y);\n    return 0;\n}',
                "content_html": """
                <h3>User-Defined Records</h3>
                <p>A <code>struct</code> groups variables of different types under one name, forming the conceptual ancestor of classes in C++ and Java.</p>
                """,
            },
        ],
    },
    {
        "slug": "cpp-programming",
        "title": "C++ Programming",
        "description": "Level up to high-performance C++ with STL containers, references, OOP, and competitive programming techniques.",
        "level": "Intermediate",
        "language": "C++",
        "icon_key": "cpp",
        "accent_color": "#a855f7",
        "display_order": 4,
        "lessons": [
            {
                "slug": "cpp-iostream-basics",
                "title": "C++ Streams & Namespaces",
                "summary": "Get productive with std::cout, std::string, and modern C++ program structure.",
                "duration_minutes": 14,
                "playground_lang": "cpp",
                "code_sample": '#include <iostream>\n#include <string>\n\nint main() {\n    std::string topic = "Modern C++";\n    std::cout << "Learning " << topic << " on CodeBase Tutor!" << std::endl;\n    return 0;\n}',
                "content_html": """
                <h3>Type-Safe I/O</h3>
                <p>C++ replaces format specifiers with type-safe streams (<code>std::cout</code> and <code>std::cin</code>) and provides <code>std::string</code> for safe text handling.</p>
                """,
            },
            {
                "slug": "cpp-references-functions",
                "title": "References & Function Overloading",
                "summary": "Pass arguments efficiently by reference and overload functions cleanly.",
                "duration_minutes": 17,
                "playground_lang": "cpp",
                "code_sample": '#include <iostream>\n\nvoid doubleValue(int& num) {\n    num *= 2;\n}\n\nint main() {\n    int score = 25;\n    doubleValue(score);\n    std::cout << "Doubled score: " << score << std::endl;\n    return 0;\n}',
                "content_html": """
                <h3>References vs. Pointers</h3>
                <p>A reference (<code>int&amp;</code>) creates an alias to an existing variable without pointer syntax, avoiding unnecessary copies of large objects.</p>
                """,
            },
            {
                "slug": "cpp-stl-vectors",
                "title": "STL Vectors & Algorithms",
                "summary": "Harness std::vector, range-based loops, and std::sort for fast problem solving.",
                "duration_minutes": 20,
                "playground_lang": "cpp",
                "code_sample": '#include <iostream>\n#include <vector>\n\nint main() {\n    std::vector<int> nums = {5, 2, 9, 1};\n    nums.push_back(7);\n    for (int n : nums) {\n        std::cout << n << " ";\n    }\n    std::cout << std::endl;\n    return 0;\n}',
                "content_html": """
                <h3>Standard Template Library (STL)</h3>
                <p>The STL gives you battle-tested generic containers like <code>std::vector</code>, <code>std::map</code>, and algorithms like <code>std::sort</code>.</p>
                """,
            },
            {
                "slug": "cpp-oop-classes",
                "title": "Classes & Access Specifiers",
                "summary": "Encapsulate state with private members, public methods, and initializer lists.",
                "duration_minutes": 20,
                "playground_lang": "cpp",
                "code_sample": '#include <iostream>\n#include <string>\n\nclass Course {\nprivate:\n    std::string title;\npublic:\n    Course(std::string t) : title(t) {}\n    void printTitle() { std::cout << "Course: " << title << std::endl; }\n};\n\nint main() {\n    Course c("Data Structures in C++");\n    c.printTitle();\n    return 0;\n}',
                "content_html": """
                <h3>Zero-Overhead Abstractions</h3>
                <p>C++ classes combine high-level object-oriented modeling with deterministic resource management and zero runtime bloat.</p>
                """,
            },
            {
                "slug": "cpp-templates-intro",
                "title": "Generic Programming with Templates",
                "summary": "Write type-independent functions and containers using C++ templates.",
                "duration_minutes": 18,
                "playground_lang": "cpp",
                "code_sample": '#include <iostream>\n\ntemplate <typename T>\nT maxVal(T a, T b) {\n    return (a > b) ? a : b;\n}\n\nint main() {\n    std::cout << maxVal(10, 25) << std::endl;\n    std::cout << maxVal(3.14, 2.71) << std::endl;\n    return 0;\n}',
                "content_html": """
                <h3>Compile-Time Polymorphism</h3>
                <p>Templates let you write one generic algorithm that works across integers, floats, and custom classes alike.</p>
                """,
            },
        ],
    },
    {
        "slug": "html-and-css",
        "title": "HTML & CSS",
        "description": "Design modern, responsive web interfaces using semantic HTML5, CSS Flexbox, Grid, and glassmorphism styling.",
        "level": "Beginner",
        "language": "HTML & CSS",
        "icon_key": "htmlcss",
        "accent_color": "#ec4899",
        "display_order": 5,
        "lessons": [
            {
                "slug": "html-semantic-structure",
                "title": "Semantic HTML5 Elements",
                "summary": "Build accessible web pages using header, nav, main, section, article, and footer tags.",
                "duration_minutes": 12,
                "playground_lang": "html",
                "code_sample": '<style>\n  body { font-family: system-ui; background: #0f172a; color: #f8fafc; padding: 24px; }\n  .card { background: rgba(124,58,237,0.18); border: 1px solid rgba(167,139,250,0.4); border-radius: 14px; padding: 20px; }\n</style>\n<article class="card">\n  <h2>Semantic HTML5 Card</h2>\n  <p>Clean tags improve accessibility and SEO.</p>\n</article>',
                "content_html": """
                <h3>Meaningful Markup</h3>
                <p>Semantic tags describe the role of content—<code>&lt;header&gt;</code>, <code>&lt;nav&gt;</code>, <code>&lt;main&gt;</code>, and <code>&lt;footer&gt;</code>—making pages clear to browsers and screen readers.</p>
                """,
            },
            {
                "slug": "css-box-model",
                "title": "The CSS Box Model & Typography",
                "summary": "Master margin, border, padding, box-sizing: border-box, and clean font scales.",
                "duration_minutes": 15,
                "playground_lang": "html",
                "code_sample": '<style>\n  * { box-sizing: border-box; }\n  body { background: #0b1120; color: #e2e8f0; font-family: sans-serif; padding: 20px; }\n  .box { width: 260px; padding: 18px; border: 2px solid #8b5cf6; border-radius: 12px; background: #1e1b4b; }\n</style>\n<div class="box">\n  <strong>Box Model Demo</strong>\n  <p>Padding + border stay inside 260px with border-box!</p>\n</div>',
                "content_html": """
                <h3>Understanding Layout Spacing</h3>
                <p>Every HTML element is a rectangular box made of content, padding, border, and margin. Setting <code>box-sizing: border-box;</code> keeps widths predictable.</p>
                """,
            },
            {
                "slug": "css-flexbox-layouts",
                "title": "Modern Layouts with Flexbox",
                "summary": "Align navbars, cards, and hero sections effortlessly using display: flex.",
                "duration_minutes": 18,
                "playground_lang": "html",
                "code_sample": '<style>\n  body { background: #090d16; color: #fff; font-family: sans-serif; padding: 20px; }\n  .row { display: flex; gap: 12px; flex-wrap: wrap; }\n  .pill { flex: 1 1 120px; padding: 16px; border-radius: 12px; background: linear-gradient(135deg, #4f46e5, #9333ea); text-align: center; font-weight: 600; }\n</style>\n<div class="row">\n  <div class="pill">HTML5</div>\n  <div class="pill">Flexbox</div>\n  <div class="pill">Responsive</div>\n</div>',
                "content_html": """
                <h3>One-Dimensional Alignment</h3>
                <p>Flexbox aligns items along a row or column with <code>justify-content</code>, <code>align-items</code>, and <code>gap</code>.</p>
                """,
            },
            {
                "slug": "css-grid-responsive",
                "title": "CSS Grid & Responsive Media Queries",
                "summary": "Create multi-column card grids that automatically adapt to mobile, tablet, and desktop.",
                "duration_minutes": 20,
                "playground_lang": "html",
                "code_sample": '<style>\n  body { background: #0f172a; color: #f8fafc; font-family: sans-serif; padding: 20px; }\n  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; }\n  .tile { background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.16); padding: 18px; border-radius: 12px; text-align: center; }\n</style>\n<div class="grid">\n  <div class="tile">Grid 1</div>\n  <div class="tile">Grid 2</div>\n  <div class="tile">Grid 3</div>\n</div>',
                "content_html": """
                <h3>Two-Dimensional Power</h3>
                <p><code>repeat(auto-fit, minmax(220px, 1fr))</code> builds responsive card grids without needing dozens of manual breakpoints.</p>
                """,
            },
            {
                "slug": "css-glassmorphism-transitions",
                "title": "Glassmorphism & Smooth Animations",
                "summary": "Combine backdrop-filter, translucent borders, gradients, and CSS hover transitions.",
                "duration_minutes": 16,
                "playground_lang": "html",
                "code_sample": '<style>\n  body { margin: 0; min-height: 180px; display: grid; place-items: center; background: radial-gradient(circle at top left, #6d28d9, #070b19); font-family: sans-serif; }\n  .glass { padding: 22px 28px; color: #fff; background: rgba(255,255,255,0.1); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.22); border-radius: 16px; transition: transform 0.25s ease; }\n  .glass:hover { transform: translateY(-4px); }\n</style>\n<div class="glass">Hover over this Glassmorphism Card!</div>',
                "content_html": """
                <h3>Polished UI Details</h3>
                <p>Subtle translucent backgrounds paired with <code>backdrop-filter: blur()</code> and smooth <code>transform</code> transitions create a modern, tactile interface.</p>
                """,
            },
        ],
    },
    {
        "slug": "javascript-programming",
        "title": "JavaScript",
        "description": "Bring web pages to life with ES6+ JavaScript, DOM manipulation, events, asynchronous code, and interactive UI logic.",
        "level": "Intermediate",
        "language": "JavaScript",
        "icon_key": "javascript",
        "accent_color": "#facc15",
        "display_order": 6,
        "lessons": [
            {
                "slug": "js-es6-basics",
                "title": "Modern JS: let, const & Arrow Functions",
                "summary": "Write clean ES6+ JavaScript using block-scoped variables, template literals, and arrow functions.",
                "duration_minutes": 14,
                "playground_lang": "javascript",
                "code_sample": 'const student = "Aarav";\nlet completedLessons = 3;\ncompletedLessons += 1;\n\nconst greet = (name, count) => `Hello ${name}, you completed ${count} lessons!`;\nconsole.log(greet(student, completedLessons));',
                "content_html": """
                <h3>Modern JavaScript Essentials</h3>
                <p>Prefer <code>const</code> by default and use <code>let</code> only when a value must be reassigned. Arrow functions provide concise syntax for callbacks.</p>
                """,
            },
            {
                "slug": "js-arrays-objects",
                "title": "Arrays, Objects & Higher-Order Methods",
                "summary": "Transform data cleanly using map(), filter(), reduce(), and object destructuring.",
                "duration_minutes": 18,
                "playground_lang": "javascript",
                "code_sample": 'const courses = [\n  { title: "Python", progress: 100 },\n  { title: "JavaScript", progress: 65 },\n  { title: "C++", progress: 40 }\n];\n\nconst active = courses.filter(c => c.progress < 100).map(c => c.title);\nconsole.log("In progress:", active);',
                "content_html": """
                <h3>Functional Array Pipelines</h3>
                <p>Methods like <code>.filter()</code> and <code>.map()</code> produce new arrays without mutating original state—an essential pattern in React and modern JS.</p>
                """,
            },
            {
                "slug": "js-dom-events",
                "title": "DOM Manipulation & Event Listeners",
                "summary": "Query elements, update text/styles dynamically, and respond to clicks and form input.",
                "duration_minutes": 18,
                "playground_lang": "javascript",
                "code_sample": '// Conceptual DOM pattern + console simulation\nconst buttonState = { clicks: 0, label: "Start Learning" };\nfunction handleClick() {\n  buttonState.clicks += 1;\n  console.log(`Clicked "${buttonState.label}" ${buttonState.clicks} time(s)`);\n}\nhandleClick();\nhandleClick();',
                "content_html": """
                <h3>Interactive Web Pages</h3>
                <p>Use <code>document.querySelector()</code> and <code>element.addEventListener("click", handler)</code> to connect user actions to live UI updates.</p>
                """,
            },
            {
                "slug": "js-async-promises",
                "title": "Promises & Async / Await",
                "summary": "Fetch API data cleanly without callback hell using Promises, async/await, and try/catch.",
                "duration_minutes": 20,
                "playground_lang": "javascript",
                "code_sample": 'function mockFetchCourse() {\n  return Promise.resolve({ course: "JavaScript", lessons: 5 });\n}\n\nasync function loadCourse() {\n  const data = await mockFetchCourse();\n  console.log("Loaded:", data.course, "| Lessons:", data.lessons);\n}\n\nloadCourse();',
                "content_html": """
                <h3>Non-Blocking JavaScript</h3>
                <p><code>async</code> functions let you write asynchronous API calls that read sequentially, while <code>try/catch</code> handles network failures gracefully.</p>
                """,
            },
            {
                "slug": "js-localstorage-json",
                "title": "JSON & Browser APIs",
                "summary": "Serialize structured data with JSON.stringify / JSON.parse and work with Web APIs.",
                "duration_minutes": 15,
                "playground_lang": "javascript",
                "code_sample": 'const progress = { user: "Neha", streak: 5, badges: ["Fast Learner"] };\nconst serialized = JSON.stringify(progress);\nconsole.log("JSON String:", serialized);\nconst parsed = JSON.parse(serialized);\nconsole.log("Parsed Streak:", parsed.streak);',
                "content_html": """
                <h3>Data Interchange with JSON</h3>
                <p>JSON (JavaScript Object Notation) is the universal format for exchanging structured data between frontend apps and Flask/Node backends.</p>
                """,
            },
        ],
    },
]


TUTORIALS_DATA = [
    {
        "slug": "introduction-to-programming",
        "title": "Introduction to Programming",
        "category": "Foundations",
        "difficulty": "Beginner",
        "read_minutes": 8,
        "display_order": 1,
        "summary": "Understand what code is, how computers execute instructions, compilers vs. interpreters, and algorithmic thinking.",
        "playground_lang": "python",
        "code_example": '# Algorithm: Greet a student and compute study minutes\nstudent_name = "Beginner Coder"\nlessons_per_day = 2\nminutes_each = 15\n\ntotal_minutes = lessons_per_day * minutes_each\nprint(f"Welcome, {student_name}!")\nprint(f"Daily practice plan: {total_minutes} minutes")',
        "content_html": """
        <h3>What Is Programming?</h3>
        <p>Programming is the art of writing clear, step-by-step instructions (an <strong>algorithm</strong>) that a computer can follow to solve a problem.</p>
        <h3>Compilers vs. Interpreters</h3>
        <ul>
            <li><strong>Compiled languages (C, C++)</strong> translate the entire program into native machine code before execution.</li>
            <li><strong>Interpreted languages (Python, JavaScript)</strong> execute instructions line-by-line or via a just-in-time runtime, making iteration fast.</li>
            <li><strong>Hybrid (Java)</strong> compiles to bytecode that runs inside the JVM.</li>
        </ul>
        <h3>Think Like a Developer</h3>
        <p>Every program follows three steps: <strong>Input</strong> (data coming in) &rarr; <strong>Process</strong> (logic &amp; calculations) &rarr; <strong>Output</strong> (results shown to the user).</p>
        """,
        "practice_questions": [
            {
                "question": "Which step converts high-level C/C++ code into machine instructions before running?",
                "options": ["Compilation", "Indentation", "Styling", "Pagination"],
                "answer_index": 0,
                "explanation": "A compiler translates the full source code into machine code ahead of execution.",
            },
            {
                "question": "What is an algorithm?",
                "options": [
                    "A hardware component inside the CPU",
                    "A step-by-step procedure to solve a problem",
                    "A database table",
                    "A CSS color gradient",
                ],
                "answer_index": 1,
                "explanation": "An algorithm is a well-defined sequence of steps that solves a problem.",
            },
        ],
    },
    {
        "slug": "variables-and-data-types",
        "title": "Variables and Data Types",
        "category": "Core Syntax",
        "difficulty": "Beginner",
        "read_minutes": 10,
        "display_order": 2,
        "summary": "Learn how programs store numbers, text, and true/false flags in named memory containers called variables.",
        "playground_lang": "python",
        "code_example": 'course_title = "Python 101"   # String\nlesson_count = 12             # Integer\nrating = 4.9                  # Float\nis_free = True                # Boolean\n\nprint(course_title, "| Lessons:", lesson_count)\nprint("Rating:", rating, "| Free:", is_free)',
        "content_html": """
        <h3>Variables: Labeled Containers</h3>
        <p>Think of a variable as a labeled box in memory. You choose a meaningful name like <code>student_score</code> and store a value inside it.</p>
        <h3>Common Data Types Across Languages</h3>
        <ul>
            <li><strong>Integer (<code>int</code>)</strong>: Whole numbers like <code>10</code>, <code>-3</code>, <code>2026</code>.</li>
            <li><strong>Floating-point (<code>float</code> / <code>double</code>)</strong>: Decimal values like <code>98.6</code>.</li>
            <li><strong>String (<code>str</code> / <code>String</code>)</strong>: Text sequences like <code>"CodeBase Tutor"</code>.</li>
            <li><strong>Boolean (<code>bool</code> / <code>boolean</code>)</strong>: Truth values <code>true</code> or <code>false</code>.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "Which data type is best suited for storing whether a user is logged in?",
                "options": ["Integer", "Boolean", "Float", "Character"],
                "answer_index": 1,
                "explanation": "A Boolean stores true/false states such as logged-in status.",
            },
            {
                "question": "Which value is a valid floating-point number?",
                "options": ['"3.14"', "True", "3.14", "42"],
                "answer_index": 2,
                "explanation": "3.14 without quotes is a numeric floating-point value.",
            },
        ],
    },
    {
        "slug": "operators",
        "title": "Operators",
        "category": "Core Syntax",
        "difficulty": "Beginner",
        "read_minutes": 9,
        "display_order": 3,
        "summary": "Combine values and evaluate conditions using arithmetic, comparison, assignment, and logical operators.",
        "playground_lang": "python",
        "code_example": 'a = 17\nb = 5\n\nprint("Addition:", a + b)\nprint("Remainder (Modulo):", a % b)\nprint("Is a greater than b?", a > b)\nprint("Both positive?", a > 0 and b > 0)',
        "content_html": """
        <h3>Categories of Operators</h3>
        <ul>
            <li><strong>Arithmetic</strong>: <code>+</code>, <code>-</code>, <code>*</code>, <code>/</code>, and modulo <code>%</code> (remainder after division).</li>
            <li><strong>Comparison</strong>: <code>==</code> (equal), <code>!=</code> (not equal), <code>&gt;</code>, <code>&lt;</code>, <code>&gt;=</code>, <code>&lt;=</code>.</li>
            <li><strong>Logical</strong>: <code>and</code> / <code>&amp;&amp;</code>, <code>or</code> / <code>||</code>, <code>not</code> / <code>!</code>.</li>
            <li><strong>Assignment</strong>: <code>=</code>, <code>+=</code>, <code>-=</code>.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "What does 17 % 5 evaluate to?",
                "options": ["3", "2", "3.4", "12"],
                "answer_index": 1,
                "explanation": "17 divided by 5 is 3 with a remainder of 2, so 17 % 5 == 2.",
            },
            {
                "question": "Which operator checks if two values are equal in Python, Java, and C?",
                "options": ["=", "==", ":=", "<>"],
                "answer_index": 1,
                "explanation": "Single = assigns a value, while == compares two values for equality.",
            },
        ],
    },
    {
        "slug": "conditional-statements",
        "title": "Conditional Statements",
        "category": "Control Flow",
        "difficulty": "Beginner",
        "read_minutes": 10,
        "display_order": 4,
        "summary": "Write smart branching logic with if, else if / elif, else, and switch statements.",
        "playground_lang": "python",
        "code_example": 'quiz_score = 78\n\nif quiz_score >= 90:\n    print("Badge: Gold Scholar")\nelif quiz_score >= 70:\n    print("Badge: Silver Coder")\nelse:\n    print("Keep practicing—you got this!")',
        "content_html": """
        <h3>Making Decisions in Code</h3>
        <p>Conditionals let your program choose different execution paths depending on input or state.</p>
        <h3>Best Practices</h3>
        <ul>
            <li>Order mutually exclusive conditions from most specific to most general.</li>
            <li>Keep conditions readable—extract complex checks into well-named boolean variables.</li>
            <li>Always include an <code>else</code> branch when a fallback behavior is needed.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "If score is 85, what runs in: if score >= 90 ... elif score >= 80 ... else ...?",
                "options": ["The if block", "The elif block", "The else block", "All three blocks"],
                "answer_index": 1,
                "explanation": "85 fails >= 90, passes >= 80, so only the elif block runs.",
            },
        ],
    },
    {
        "slug": "loops",
        "title": "Loops",
        "category": "Control Flow",
        "difficulty": "Beginner",
        "read_minutes": 11,
        "display_order": 5,
        "summary": "Repeat tasks efficiently using for loops, while loops, break, and continue statements.",
        "playground_lang": "python",
        "code_example": 'total = 0\nfor day in range(1, 6):\n    total += day * 10\n    print(f"Day {day} XP: {total}")\n\ncountdown = 3\nwhile countdown > 0:\n    print("Launching in", countdown)\n    countdown -= 1',
        "content_html": """
        <h3>Why Loops Matter</h3>
        <p>Instead of copying and pasting the same line 100 times, loops let you repeat operations cleanly over ranges or collections.</p>
        <ul>
            <li><strong>for loop</strong>: Best when you know how many times to repeat or are iterating over items.</li>
            <li><strong>while loop</strong>: Best when repeating until a condition changes.</li>
            <li><strong>break / continue</strong>: Exit early or skip to the next iteration.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "Which keyword immediately exits the nearest enclosing loop?",
                "options": ["skip", "continue", "break", "pass"],
                "answer_index": 2,
                "explanation": "The break statement terminates the loop immediately.",
            },
        ],
    },
    {
        "slug": "functions",
        "title": "Functions",
        "category": "Modularity",
        "difficulty": "Beginner",
        "read_minutes": 12,
        "display_order": 6,
        "summary": "Encapsulate reusable logic using parameters, return values, and local variable scope.",
        "playground_lang": "python",
        "code_example": 'def format_progress(completed, total):\n    percent = round((completed / total) * 100)\n    return f"{completed}/{total} lessons ({percent}%)"\n\nprint(format_progress(4, 5))\nprint(format_progress(2, 5))',
        "content_html": """
        <h3>DRY: Don't Repeat Yourself</h3>
        <p>Functions give a name to a block of reusable code. You pass inputs via <strong>parameters</strong> and receive outputs via <code>return</code>.</p>
        <h3>Parameters vs. Arguments</h3>
        <p>A <em>parameter</em> is the variable listed in the function definition; an <em>argument</em> is the actual value passed when calling the function.</p>
        """,
        "practice_questions": [
            {
                "question": "What keyword sends a computed value back from a function to its caller?",
                "options": ["print", "output", "return", "yield_back"],
                "answer_index": 2,
                "explanation": "return exits the function and hands back the resulting value.",
            },
        ],
    },
    {
        "slug": "arrays",
        "title": "Arrays",
        "category": "Data Collections",
        "difficulty": "Beginner",
        "read_minutes": 12,
        "display_order": 7,
        "summary": "Store, index, traverse, and update ordered sequences of values in memory.",
        "playground_lang": "javascript",
        "code_example": 'const scores = [75, 88, 92, 84, 96];\nconsole.log("First score:", scores[0]);\nconsole.log("Last score:", scores[scores.length - 1]);\n\nlet highest = scores[0];\nfor (const s of scores) {\n  if (s > highest) highest = s;\n}\nconsole.log("Highest score:", highest);',
        "content_html": """
        <h3>Zero-Based Indexing</h3>
        <p>In nearly all programming languages (Python lists, JS arrays, C/C++/Java arrays), the first element sits at index <code>0</code> and the last element sits at <code>length - 1</code>.</p>
        <h3>Common Operations</h3>
        <ul>
            <li><strong>Access by index</strong>: Instant <code>O(1)</code> lookup via <code>arr[i]</code>.</li>
            <li><strong>Traversal</strong>: Visit every element in <code>O(n)</code> time using a loop.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "In an array of 5 elements, what is the index of the last element?",
                "options": ["5", "4", "1", "0"],
                "answer_index": 1,
                "explanation": "With zero-based indexing, 5 elements occupy indices 0, 1, 2, 3, and 4.",
            },
        ],
    },
    {
        "slug": "object-oriented-programming",
        "title": "Object-Oriented Programming",
        "category": "Software Design",
        "difficulty": "Intermediate",
        "read_minutes": 15,
        "display_order": 8,
        "summary": "Model real-world systems using classes, objects, encapsulation, inheritance, and polymorphism.",
        "playground_lang": "python",
        "code_example": 'class Learner:\n    def __init__(self, name, language):\n        self.name = name\n        self.language = language\n        self.xp = 0\n\n    def complete_lesson(self, points=50):\n        self.xp += points\n        print(f"{self.name} earned {points} XP in {self.language}! Total: {self.xp}")\n\nlearner = Learner("Kiran", "Python")\nlearner.complete_lesson()\nlearner.complete_lesson(75)',
        "content_html": """
        <h3>The Four Pillars of OOP</h3>
        <ul>
            <li><strong>Encapsulation</strong>: Bundle data and methods inside a class and protect internal state.</li>
            <li><strong>Abstraction</strong>: Expose simple interfaces while hiding complex implementation details.</li>
            <li><strong>Inheritance</strong>: Reuse and extend behavior from a parent class.</li>
            <li><strong>Polymorphism</strong>: Allow different classes to respond to the same method call in specialized ways.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "Which OOP pillar bundles data and the methods that operate on it into a single class?",
                "options": ["Recursion", "Encapsulation", "Compilation", "Sorting"],
                "answer_index": 1,
                "explanation": "Encapsulation groups state and behavior together within a class.",
            },
        ],
    },
    {
        "slug": "data-structures",
        "title": "Data Structures",
        "category": "Computer Science",
        "difficulty": "Intermediate",
        "read_minutes": 16,
        "display_order": 9,
        "summary": "Choose the right structure—Stacks, Queues, Linked Lists, Hash Maps, and Trees—for fast algorithms.",
        "playground_lang": "python",
        "code_example": '# Stack (LIFO) & Queue (FIFO) demo in Python\nstack = []\nstack.append("Page 1")\nstack.append("Page 2")\nprint("Stack pop (LIFO):", stack.pop())\n\nfrom collections import deque\nqueue = deque(["Student A", "Student B"])\nprint("Queue popleft (FIFO):", queue.popleft())',
        "content_html": """
        <h3>Why Data Structures Matter</h3>
        <p>Choosing the right data structure turns a slow program into an instant one.</p>
        <ul>
            <li><strong>Stack (LIFO)</strong>: Last-In, First-Out—used in Undo buttons and function call stacks.</li>
            <li><strong>Queue (FIFO)</strong>: First-In, First-Out—used in task scheduling and print queues.</li>
            <li><strong>Hash Map / Dictionary</strong>: Fast average <code>O(1)</code> key-to-value lookup.</li>
            <li><strong>Tree / Graph</strong>: Represent hierarchies, file systems, and networks.</li>
        </ul>
        """,
        "practice_questions": [
            {
                "question": "Which data structure follows Last-In, First-Out (LIFO) ordering?",
                "options": ["Queue", "Stack", "Linked List", "Hash Table"],
                "answer_index": 1,
                "explanation": "A Stack pops the most recently pushed element first (LIFO).",
            },
        ],
    },
]


QUIZZES_DATA = [
    {
        "slug": "python-fundamentals-quiz",
        "title": "Python Fundamentals Quiz",
        "description": "Test your grasp of Python syntax, data types, loops, lists, and functions.",
        "category": "Python",
        "difficulty": "Beginner",
        "course_slug": "python-programming",
        "display_order": 1,
        "questions": [
            {
                "question": "Which keyword defines a function in Python?",
                "options": ["func", "define", "def", "function"],
                "answer_index": 2,
                "explanation": "Python uses the 'def' keyword followed by the function name and parentheses.",
            },
            {
                "question": "What is the output of print(len(['a', 'b', 'c']))?",
                "options": ["2", "3", "4", "Error"],
                "answer_index": 1,
                "explanation": "len() returns the number of items in the list, which is 3.",
            },
            {
                "question": "Which data structure stores key-value pairs in Python?",
                "options": ["tuple", "list", "set", "dict"],
                "answer_index": 3,
                "explanation": "Dictionaries (dict) map unique keys to values.",
            },
            {
                "question": "How do you write a single-line comment in Python?",
                "options": ["// comment", "# comment", "/* comment */", "-- comment"],
                "answer_index": 1,
                "explanation": "Comments in Python begin with the hash symbol #.",
            },
            {
                "question": "What does range(1, 4) produce when iterated?",
                "options": ["1, 2, 3, 4", "0, 1, 2, 3", "1, 2, 3", "1, 4"],
                "answer_index": 2,
                "explanation": "range(start, stop) includes start (1) and excludes stop (4).",
            },
            {
                "question": "Which expression converts the string '42' to an integer?",
                "options": ["str('42')", "int('42')", "float('42')", "num('42')"],
                "answer_index": 1,
                "explanation": "int('42') parses the numeric string into integer 42.",
            },
        ],
    },
    {
        "slug": "javascript-essentials-quiz",
        "title": "JavaScript Essentials Quiz",
        "description": "Challenge yourself on ES6 variables, arrays, DOM concepts, and async JavaScript.",
        "category": "JavaScript",
        "difficulty": "Intermediate",
        "course_slug": "javascript-programming",
        "display_order": 2,
        "questions": [
            {
                "question": "Which keyword declares a block-scoped variable that cannot be reassigned?",
                "options": ["var", "let", "const", "static"],
                "answer_index": 2,
                "explanation": "const creates a block-scoped binding that cannot be reassigned.",
            },
            {
                "question": "Which array method returns a new array containing only items that pass a test?",
                "options": ["forEach()", "filter()", "push()", "join()"],
                "answer_index": 1,
                "explanation": "filter() returns a new array of elements matching the predicate function.",
            },
            {
                "question": "What does === check in JavaScript?",
                "options": [
                    "Value only with type coercion",
                    "Strict equality (both value and type)",
                    "Variable assignment",
                    "Reference creation",
                ],
                "answer_index": 1,
                "explanation": "=== checks strict equality without implicit type conversion.",
            },
            {
                "question": "Which method parses a JSON string into a JavaScript object?",
                "options": ["JSON.stringify()", "JSON.parse()", "JSON.decode()", "Object.fromJSON()"],
                "answer_index": 1,
                "explanation": "JSON.parse() converts a valid JSON string into a JS value/object.",
            },
            {
                "question": "Inside an async function, which keyword pauses until a Promise settles?",
                "options": ["wait", "yield", "await", "defer"],
                "answer_index": 2,
                "explanation": "await pauses execution inside an async function until the Promise resolves or rejects.",
            },
            {
                "question": "Which DOM method selects the first element matching a CSS selector?",
                "options": ["document.querySelector()", "document.findCSS()", "document.getStyle()", "document.selectAll()"],
                "answer_index": 0,
                "explanation": "document.querySelector() returns the first matching Element or null.",
            },
        ],
    },
    {
        "slug": "html-css-web-design-quiz",
        "title": "HTML & CSS Web Design Quiz",
        "description": "Verify your skills in semantic HTML5, Flexbox, Grid, and responsive CSS styling.",
        "category": "HTML & CSS",
        "difficulty": "Beginner",
        "course_slug": "html-and-css",
        "display_order": 3,
        "questions": [
            {
                "question": "Which HTML5 tag best represents the main navigation links of a site?",
                "options": ["<div class='top'>", "<nav>", "<links>", "<menu-bar>"],
                "answer_index": 1,
                "explanation": "<nav> semantically identifies major navigation blocks.",
            },
            {
                "question": "What does box-sizing: border-box do?",
                "options": [
                    "Removes all borders",
                    "Includes padding and border inside an element's declared width/height",
                    "Centers text vertically",
                    "Adds a drop shadow",
                ],
                "answer_index": 1,
                "explanation": "border-box prevents padding and border from inflating the declared width.",
            },
            {
                "question": "Which CSS property turns a container into a Flexbox layout?",
                "options": ["layout: flex", "position: flex", "display: flex", "align: flex"],
                "answer_index": 2,
                "explanation": "display: flex activates the Flexbox formatting context.",
            },
            {
                "question": "Which CSS unit is relative to the root html element's font size?",
                "options": ["px", "rem", "cm", "vh"],
                "answer_index": 1,
                "explanation": "rem stands for 'root em' and scales with the root font-size.",
            },
            {
                "question": "Which CSS property creates frosted-glass blur behind a translucent element?",
                "options": ["backdrop-filter: blur()", "opacity: glass", "shadow-blur", "filter: transparent"],
                "answer_index": 0,
                "explanation": "backdrop-filter: blur(...) blurs content behind an element for glassmorphism.",
            },
            {
                "question": "Which HTML attribute provides alternative text for an image if it fails to load?",
                "options": ["title", "src", "alt", "caption"],
                "answer_index": 2,
                "explanation": "The alt attribute supplies accessible fallback text for screen readers and broken images.",
            },
        ],
    },
    {
        "slug": "java-oop-quiz",
        "title": "Java & Object-Oriented Quiz",
        "description": "Assess your understanding of Java types, classes, constructors, and OOP concepts.",
        "category": "Java",
        "difficulty": "Intermediate",
        "course_slug": "java-programming",
        "display_order": 4,
        "questions": [
            {
                "question": "What is the exact entry-point method signature for a standard Java application?",
                "options": [
                    "public void start()",
                    "public static void main(String[] args)",
                    "static int main()",
                    "void run(String arg)",
                ],
                "answer_index": 1,
                "explanation": "The JVM launches programs from public static void main(String[] args).",
            },
            {
                "question": "Which keyword creates a new object instance from a class in Java?",
                "options": ["create", "alloc", "new", "make"],
                "answer_index": 2,
                "explanation": "The 'new' operator allocates memory and invokes the class constructor.",
            },
            {
                "question": "Which Java collection grows dynamically when adding elements?",
                "options": ["int[]", "ArrayList<String>", "char[10]", "String"],
                "answer_index": 1,
                "explanation": "ArrayList resizes automatically as items are added or removed.",
            },
            {
                "question": "Which keyword lets a subclass inherit from a superclass in Java?",
                "options": ["implements", "inherits", "extends", "derives"],
                "answer_index": 2,
                "explanation": "Java uses 'extends' for class inheritance and 'implements' for interfaces.",
            },
            {
                "question": "What does the 'this' keyword refer to inside an instance method?",
                "options": [
                    "The parent class file",
                    "The current object instance",
                    "The static main method",
                    "The garbage collector",
                ],
                "answer_index": 1,
                "explanation": "'this' references the current object on which the method/constructor was invoked.",
            },
        ],
    },
    {
        "slug": "c-cpp-systems-quiz",
        "title": "C & C++ Foundations Quiz",
        "description": "Check your knowledge of pointers, memory addresses, structs, and C++ STL vectors.",
        "category": "C / C++",
        "difficulty": "Intermediate",
        "course_slug": "c-programming",
        "display_order": 5,
        "questions": [
            {
                "question": "In C, which operator retrieves the memory address of a variable?",
                "options": ["*", "&", "->", "::"],
                "answer_index": 1,
                "explanation": "& is the address-of operator, while * dereferences a pointer.",
            },
            {
                "question": "What character marks the end of a standard C string?",
                "options": ["'\\n'", "'\\0'", "EOF", "';'"],
                "answer_index": 1,
                "explanation": "C strings are null-terminated using the '\\0' character.",
            },
            {
                "question": "Which C++ STL container provides a dynamic resizable array?",
                "options": ["std::vector", "std::pair", "std::stack", "std::bitset"],
                "answer_index": 0,
                "explanation": "std::vector stores contiguous elements and grows dynamically.",
            },
            {
                "question": "Which header provides std::cout in C++?",
                "options": ["<stdio.h>", "<iostream>", "<string.h>", "<math.h>"],
                "answer_index": 1,
                "explanation": "<iostream> declares standard input/output streams like std::cout.",
            },
            {
                "question": "What does 'int& ref = x;' create in C++?",
                "options": [
                    "A copy of x",
                    "A reference alias to x",
                    "A null pointer",
                    "A heap allocation",
                ],
                "answer_index": 1,
                "explanation": "int& declares a reference—an alias bound to the existing variable x.",
            },
        ],
    },
    {
        "slug": "core-cs-dsa-quiz",
        "title": "Core Programming & Data Structures Quiz",
        "description": "Measure your readiness in loops, OOP principles, Stacks, Queues, and algorithm logic.",
        "category": "Computer Science",
        "difficulty": "Beginner",
        "course_slug": None,
        "display_order": 6,
        "questions": [
            {
                "question": "Which data structure removes elements in First-In, First-Out (FIFO) order?",
                "options": ["Stack", "Queue", "Binary Tree", "Heap"],
                "answer_index": 1,
                "explanation": "A Queue serves elements in the exact order they arrived (FIFO).",
            },
            {
                "question": "What is the time complexity of accessing an array element by index arr[i]?",
                "options": ["O(n)", "O(log n)", "O(1)", "O(n^2)"],
                "answer_index": 2,
                "explanation": "Contiguous array indexing computes the address directly in constant O(1) time.",
            },
            {
                "question": "Which OOP concept allows a subclass to provide its own implementation of an inherited method?",
                "options": ["Method Overriding / Polymorphism", "Compilation", "Encapsulation", "Tokenization"],
                "answer_index": 0,
                "explanation": "Polymorphism via method overriding lets subclasses customize inherited behavior.",
            },
            {
                "question": "Which structure is commonly used to implement browser Back-button history?",
                "options": ["Queue", "Stack", "Graph", "Matrix"],
                "answer_index": 1,
                "explanation": "Browser history pushes visited pages onto a Stack and pops the latest on Back.",
            },
            {
                "question": "What does the DRY principle stand for in software engineering?",
                "options": [
                    "Debug Rapidly Yearly",
                    "Don't Repeat Yourself",
                    "Dynamic Runtime Yield",
                    "Data Registry YAML",
                ],
                "answer_index": 1,
                "explanation": "Don't Repeat Yourself encourages extracting shared logic into reusable functions/modules.",
            },
        ],
    },
]


def seed_database() -> None:
    """Populate courses, lessons, tutorials, quizzes, and demo student if empty."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    existing_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    if existing_courses == 0:
        for course in COURSES_DATA:
            cur = conn.execute(
                """
                INSERT INTO courses (slug, title, description, level, language, icon_key, accent_color, display_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    course["slug"],
                    course["title"],
                    course["description"],
                    course["level"],
                    course["language"],
                    course["icon_key"],
                    course["accent_color"],
                    course["display_order"],
                ),
            )
            course_id = cur.lastrowid
            for idx, lesson in enumerate(course["lessons"], start=1):
                conn.execute(
                    """
                    INSERT INTO lessons (
                        course_id, slug, title, summary, content_html,
                        code_sample, playground_lang, duration_minutes, lesson_order
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        lesson["slug"],
                        lesson["title"],
                        lesson["summary"],
                        lesson["content_html"].strip(),
                        lesson["code_sample"],
                        lesson["playground_lang"],
                        lesson["duration_minutes"],
                        idx,
                    ),
                )

    existing_tutorials = conn.execute("SELECT COUNT(*) FROM tutorials").fetchone()[0]
    if existing_tutorials == 0:
        for tut in TUTORIALS_DATA:
            conn.execute(
                """
                INSERT INTO tutorials (
                    slug, title, category, difficulty, read_minutes, summary,
                    content_html, code_example, playground_lang, practice_questions_json, display_order
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tut["slug"],
                    tut["title"],
                    tut["category"],
                    tut["difficulty"],
                    tut["read_minutes"],
                    tut["summary"],
                    tut["content_html"].strip(),
                    tut["code_example"],
                    tut["playground_lang"],
                    json.dumps(tut["practice_questions"]),
                    tut["display_order"],
                ),
            )

    existing_quizzes = conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
    if existing_quizzes == 0:
        for quiz in QUIZZES_DATA:
            conn.execute(
                """
                INSERT INTO quizzes (
                    slug, title, description, category, difficulty,
                    course_slug, questions_json, display_order
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz["slug"],
                    quiz["title"],
                    quiz["description"],
                    quiz["category"],
                    quiz["difficulty"],
                    quiz["course_slug"],
                    json.dumps(quiz["questions"]),
                    quiz["display_order"],
                ),
            )

    # Seed one demo student account for easy faculty demonstration
    existing_demo = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("student@codebasetutor.edu",)
    ).fetchone()
    if existing_demo is None:
        today_str = date.today().isoformat()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur = conn.execute(
            """
            INSERT INTO users (
                full_name, email, password_hash, bio, preferred_language,
                streak_days, last_active_date, practice_runs, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Aarav Sharma",
                "student@codebasetutor.edu",
                generate_password_hash("Tutor1234"),
                "Computer Science student practicing Python, Web Design, and Data Structures.",
                "Python",
                5,
                today_str,
                14,
                now_str,
            ),
        )
        demo_user_id = cur.lastrowid

        # Enroll demo student in Python, HTML & CSS, and JavaScript
        demo_courses = conn.execute(
            "SELECT id, slug FROM courses WHERE slug IN ('python-programming', 'html-and-css', 'javascript-programming')"
        ).fetchall()
        for c in demo_courses:
            conn.execute(
                "INSERT OR IGNORE INTO enrollments (user_id, course_id, enrolled_at) VALUES (?, ?, ?)",
                (demo_user_id, c["id"], now_str),
            )
            # Mark initial lessons complete for realistic progress
            limit = 3 if c["slug"] == "python-programming" else 2
            lessons = conn.execute(
                "SELECT id FROM lessons WHERE course_id = ? ORDER BY lesson_order LIMIT ?",
                (c["id"], limit),
            ).fetchall()
            for l_row in lessons:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO lesson_progress (user_id, lesson_id, course_id, completed_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (demo_user_id, l_row["id"], c["id"], now_str),
                )

        # Sample quiz attempt & activity timeline across recent days
        py_quiz = conn.execute(
            "SELECT id FROM quizzes WHERE slug = 'python-fundamentals-quiz'"
        ).fetchone()
        if py_quiz:
            conn.execute(
                """
                INSERT INTO quiz_attempts (user_id, quiz_id, score, total_questions, percentage, attempted_at)
                VALUES (?, ?, 5, 6, 83, ?)
                """,
                (demo_user_id, py_quiz["id"], now_str),
            )

        sample_activities = [
            ("lesson", "Completed Python: Conditionals & Loops", "Python Programming", 0),
            ("quiz", "Scored 83% on Python Fundamentals Quiz", "5/6 correct answers", 1),
            ("practice", "Ran Python code in Playground", "Interactive Practice", 1),
            ("lesson", "Completed CSS Flexbox Layouts", "HTML & CSS", 2),
            ("lesson", "Completed ES6 Basics", "JavaScript", 3),
        ]
        for act_type, title, detail, days_ago in sample_activities:
            ts = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                """
                INSERT INTO activities (user_id, activity_type, title, detail, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (demo_user_id, act_type, title, detail, ts),
            )

    conn.commit()
    conn.close()
