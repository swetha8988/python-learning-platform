"""
Python Learning Platform (Tkinter Edition)  |  Programming with Python (01AP0303)

Run:      python python_learning_platform_tk.py
Tests:    python python_learning_platform_tk.py --test
Requires: Python 3.9+ (standard library only, tkinter comes with the normal
          Python installer for Windows/macOS; on Linux: sudo apt install python3-tk)

Same platform as the web version (Modules 1-7: fundamentals, control flow,
data structures, files/CSV/logging, OOP, SQLite CRUD, JSON/API/reporting),
now as a desktop window built with tkinter:

  Tkinter window (App class)  <-->  Python functions  <-->  SQLite + CSV + JSON files

All grading, grades, feedback, database work and reports are done in plain
Python functions; the App class only draws windows and calls those functions.

NOTE: Add your own name, enrollment number and project title in the report,
and acknowledge any AI assistance as the guideline requires. Make sure you
can explain every function below, since the viva may ask you to modify it.
"""

import contextlib
import csv
import io
import json
import logging
import os
import sqlite3
import sys
import tempfile
import threading
import urllib.request
from contextlib import contextmanager
from datetime import datetime

try:                                   # tkinter is optional so the tests can run anywhere
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    tk = None

# ---------------------------------------------------------------- CONFIG
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "platform_data")
DB_FILE = os.path.join(DATA_DIR, "learning.db")
CSV_FILE = os.path.join(DATA_DIR, "results.csv")
JSON_FILE = os.path.join(DATA_DIR, "report.json")
LOG_FILE = os.path.join(DATA_DIR, "platform.log")
PASS_MARK = 50.0                       # percent
GRADE_BANDS = ((90, "A+"), (75, "A"), (60, "B"), (50, "C"), (0, "F"))  # tuple

os.makedirs(DATA_DIR, exist_ok=True)
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

# ------------------------------------------------------------ MODULE DATA
# Each module: lesson text, example code, practice task, quiz questions.
# A quiz question is (question, [options], correct_index, explanation).
MODULES = {
    1: {
        "title": "Python Fundamentals",
        "lesson": ("Variables store values. Core types: int, float, str, bool.\n"
                   "Operators: + - * / // % **, comparison (==, !=, <, >) and "
                   "logical (and, or, not).\n"
                   "input() reads text; print() shows output; int()/float() convert."),
        "example": "name = 'Asha'\nage = 19\nprint(f'{name} will be {age + 1} next year')",
        "practice": "Ask for two numbers and print their sum, difference and average.",
        "quiz": [
            ("Which type does 7 / 2 return?", ["int", "float", "str", "bool"], 1,
             "The / operator always returns a float (3.5)."),
            ("What is 7 // 2?", ["3.5", "3", "4", "2"], 1,
             "// is floor division, so the result is 3."),
            ("Which function reads keyboard input?", ["print()", "scan()", "input()", "read()"], 2,
             "input() returns what the user typed as a string."),
            ("What is 2 ** 3?", ["6", "8", "9", "5"], 1, "** is exponentiation: 2*2*2 = 8."),
        ],
    },
    2: {
        "title": "Control Flow and Functions",
        "lesson": ("if/elif/else choose between paths. for and while repeat work.\n"
                   "break exits a loop, continue skips to the next iteration.\n"
                   "def creates a function; return sends a value back."),
        "example": ("def is_even(n):\n    return n % 2 == 0\n\n"
                    "for i in range(1, 6):\n    print(i, is_even(i))"),
        "practice": "Write a function that returns the factorial of n using a loop.",
        "quiz": [
            ("What does range(3) produce?", ["1,2,3", "0,1,2", "0,1,2,3", "1,2"], 1,
             "range(3) starts at 0 and stops before 3."),
            ("Which keyword exits a loop immediately?", ["stop", "exit", "break", "continue"], 2,
             "break ends the loop; continue only skips one iteration."),
            ("A function with no return statement returns:", ["0", "None", "''", "False"], 1,
             "Python functions return None by default."),
            ("How many times does 'for i in range(5)' repeat?", ["4", "5", "6", "Endlessly"], 1,
             "range(5) gives 0,1,2,3,4, which is 5 iterations."),
        ],
    },
    3: {
        "title": "Data Structures",
        "lesson": ("list: ordered, mutable.  tuple: ordered, immutable.\n"
                   "set: unique, unordered.  dict: key -> value pairs.\n"
                   "Use comprehensions, slicing and methods like append(), get()."),
        "example": ("marks = {'DS': 78, 'PS': 85}\nmarks['DBMS'] = 90\n"
                    "print(sorted(marks.items(), key=lambda kv: kv[1], reverse=True))"),
        "practice": "Given a list with duplicates, print the unique items in sorted order.",
        "quiz": [
            ("Which structure does NOT allow duplicates?", ["list", "tuple", "set", "str"], 2,
             "A set keeps only unique elements."),
            ("Which is immutable?", ["list", "dict", "set", "tuple"], 3,
             "Tuples cannot be modified after creation."),
            ("How do you read a dict key safely?", ["d[k]", "d.get(k)", "d.read(k)", "d(k)"], 1,
             "d.get(k) returns None instead of raising KeyError."),
            ("What does [10, 20, 30][-1] return?", ["10", "20", "30", "Error"], 2,
             "Index -1 selects the last item."),
        ],
    },
    4: {
        "title": "Files, CSV, Exceptions and Logging",
        "lesson": ("Use 'with open(...)' so files close automatically.\n"
                   "csv.writer / csv.DictReader handle tabular data.\n"
                   "try / except / finally handle runtime errors; the logging module "
                   "records events to a file."),
        "example": ("try:\n    with open('data.txt') as f:\n        print(f.read())\n"
                    "except FileNotFoundError:\n    print('File missing')"),
        "practice": "Read a CSV of marks and print the average, handling a missing file.",
        "quiz": [
            ("Which mode appends to a file?", ["'r'", "'w'", "'a'", "'x'"], 2,
             "'a' appends; 'w' overwrites existing content."),
            ("Which block always runs?", ["try", "except", "else", "finally"], 3,
             "finally runs whether or not an exception occurred."),
            ("Which exception occurs for int('abc')?", ["TypeError", "ValueError", "KeyError", "IOError"], 1,
             "The string has the right type but an invalid value."),
            ("Which statement opens a file and closes it automatically?",
             ["open(f)", "with open(f) as x:", "file(f)", "read(f)"], 1,
             "The with statement closes the file even if an error occurs."),
        ],
    },
    5: {
        "title": "Object-Oriented Programming",
        "lesson": ("A class bundles data (attributes) and behaviour (methods).\n"
                   "__init__ initialises an object. Inheritance lets a child class reuse "
                   "a parent. Polymorphism lets different classes share a method name."),
        "example": ("class Animal:\n    def speak(self): return '...'\n"
                    "class Dog(Animal):\n    def speak(self): return 'Woof'\n"
                    "print(Dog().speak())"),
        "practice": "Create Shape with area(); subclasses Circle and Rectangle override it.",
        "quiz": [
            ("What is __init__?", ["destructor", "constructor", "decorator", "iterator"], 1,
             "It runs when an object is created."),
            ("A child class reusing a parent is called:", ["encapsulation", "inheritance",
                                                            "recursion", "casting"], 1,
             "Inheritance: class Child(Parent)."),
            ("Same method name, different behaviour per class is:", ["polymorphism", "slicing",
                                                                     "hashing", "looping"], 0,
             "That is polymorphism (method overriding)."),
            ("Which keyword defines a class?", ["def", "class", "object", "struct"], 1,
             "class Name: starts a new class definition."),
        ],
    },
    6: {
        "title": "Databases with SQLite",
        "lesson": ("SQLite ships with Python (sqlite3). CRUD = Create, Read, Update, Delete.\n"
                   "Always use ? placeholders instead of string formatting to avoid "
                   "SQL injection. Call commit() to save changes."),
        "example": ("import sqlite3\nc = sqlite3.connect(':memory:')\n"
                    "c.execute('CREATE TABLE t(id INTEGER PRIMARY KEY, n TEXT)')\n"
                    "c.execute('INSERT INTO t(n) VALUES (?)', ('a',))\n"
                    "print(c.execute('SELECT * FROM t').fetchall())"),
        "practice": "Create a students table and write insert, select, update, delete functions.",
        "quiz": [
            ("Which SQL command reads rows?", ["INSERT", "SELECT", "UPDATE", "DROP"], 1,
             "SELECT retrieves data."),
            ("Why use ? placeholders?", ["speed", "prevent SQL injection", "shorter code",
                                         "colour output"], 1,
             "Parameters keep user input separate from the SQL text."),
            ("Which call saves changes?", ["save()", "commit()", "flush()", "push()"], 1,
             "connection.commit() makes changes permanent."),
            ("Which SQL command removes rows?", ["DELETE", "SELECT", "INSERT", "CREATE"], 0,
             "DELETE FROM table WHERE ... removes the matching rows."),
        ],
    },
    7: {
        "title": "JSON, APIs, Automation and Reporting",
        "lesson": ("JSON is a text format for structured data: json.dumps / json.load.\n"
                   "APIs return data over HTTP (urllib or requests). Automation means "
                   "scripts that generate reports without manual work."),
        "example": ("import json\nd = {'score': 80}\ns = json.dumps(d)\nprint(json.loads(s)['score'])"),
        "practice": "Save a dictionary of quiz scores to a JSON file and load it back.",
        "quiz": [
            ("json.dumps() returns:", ["dict", "str", "file", "list"], 1,
             "dumps = dump to string."),
            ("An HTTP status of 200 means:", ["not found", "server error", "success", "redirect"], 2,
             "200 OK: the request succeeded."),
            ("Which module parses JSON?", ["csv", "json", "re", "os"], 1, "The json module."),
            ("Which HTTP status code means 'Not Found'?", ["200", "301", "404", "500"], 2,
             "404 means the requested resource was not found."),
        ],
    },
}

# ------------------------------------------------- MODULE 2: FUNCTIONS
def calculate_percentage(score, total):
    """Return score as a percentage. Raises ValueError for invalid totals."""
    if total <= 0:
        raise ValueError("Total must be greater than zero")
    if not 0 <= score <= total:
        raise ValueError("Score must be between 0 and total")
    return round(score * 100 / total, 2)


def get_grade(percentage):
    """Map a percentage to a letter grade using GRADE_BANDS."""
    for limit, grade in GRADE_BANDS:
        if percentage >= limit:
            return grade
    return "F"


def feedback_message(percentage):
    """Return personalised feedback text for the given percentage."""
    if percentage >= 90:
        return "Excellent! You have mastered this module."
    if percentage >= 75:
        return "Very good. Review the one or two questions you missed."
    if percentage >= PASS_MARK:
        return "Passed. Revisit the lesson and example once more."
    return "Needs improvement. Re-read the lesson and retry the quiz."


# ------------------------------------------------------ MODULE 5: OOP
class Question:
    """One multiple-choice question."""

    def __init__(self, text, options, answer_index, explanation):
        self.text = text
        self.options = options
        self.answer_index = answer_index
        self.explanation = explanation

    def is_correct(self, choice):
        """Return True if the chosen option index is the right one."""
        return choice == self.answer_index


class Quiz:
    """Base quiz. Subclasses override title_line() (polymorphism)."""

    def __init__(self, module_no):
        self.module_no = module_no
        data = MODULES[module_no]
        self.questions = [Question(*q) for q in data["quiz"]]

    def title_line(self):
        return f"Quiz - Module {self.module_no}"

    def score(self, answers):
        """Count correct answers for a list of chosen option indexes."""
        return sum(1 for q, a in zip(self.questions, answers) if q.is_correct(a))


class PracticeQuiz(Quiz):
    def title_line(self):
        return f"Practice Quiz - {MODULES[self.module_no]['title']}"


class GraduationQuiz(Quiz):
    """Final quiz that mixes one question from every module."""

    def __init__(self):
        self.module_no = 0
        self.questions = [Question(*MODULES[m]["quiz"][0]) for m in MODULES]

    def title_line(self):
        return "Graduation Quiz - All Modules"


class Learner:
    """A platform user holding progress in memory."""

    def __init__(self, name, user_id=None):
        self.name = name
        self.user_id = user_id
        self.scores = {}              # dict: module_no -> best percentage (modules 1-7)
        self.completed = set()        # set of module numbers passed
        self.graduation = 0.0         # best graduation-quiz percentage

    def record(self, module_no, percentage):
        if module_no not in MODULES:  # module 0 = graduation quiz, tracked separately
            self.graduation = max(percentage, self.graduation)
            return
        self.scores[module_no] = max(percentage, self.scores.get(module_no, 0))
        if percentage >= PASS_MARK:
            self.completed.add(module_no)

    def overall(self):
        return round(sum(self.scores.values()) / len(self.scores), 2) if self.scores else 0.0

    def summary(self):
        text = (f"{self.name}: {len(self.completed)}/{len(MODULES)} modules passed, "
                f"average {self.overall()}%")
        if self.graduation:
            text += f", graduation best {self.graduation}%"
        return text


class PremiumLearner(Learner):
    """Child class that overrides summary() (polymorphism) and adds a badge."""

    def badge(self):
        return "GOLD" if len(self.completed) == len(MODULES) else "IN PROGRESS"

    def summary(self):
        return super().summary() + f" [{self.badge()}]"

# ---------------------------------------------------- MODULE 6: DATABASE
@contextmanager
def get_connection():
    """Open the database, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    """Create tables if they do not exist."""
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users(
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT NOT NULL UNIQUE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS results(
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER NOT NULL REFERENCES users(id),
                            module_no INTEGER NOT NULL,
                            score INTEGER NOT NULL,
                            total INTEGER NOT NULL,
                            percentage REAL NOT NULL,
                            grade TEXT NOT NULL,
                            taken_at TEXT NOT NULL)""")


def create_user(name):
    """CREATE: add a user, or return the existing id."""
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM users WHERE name = ?", (name,)).fetchone()
        if row:
            return row["id"]
        cur = conn.execute("INSERT INTO users(name) VALUES (?)", (name,))
        logging.info("User created: %s", name)
        return cur.lastrowid


def save_result(user_id, module_no, score, total):
    """CREATE: store a quiz attempt and return (percentage, grade)."""
    pct = calculate_percentage(score, total)
    grade = get_grade(pct)
    with get_connection() as conn:
        conn.execute("""INSERT INTO results(user_id, module_no, score, total,
                        percentage, grade, taken_at) VALUES (?,?,?,?,?,?,?)""",
                     (user_id, module_no, score, total, pct, grade,
                      datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    logging.info("Result saved user=%s module=%s pct=%s", user_id, module_no, pct)
    return pct, grade


def fetch_results(user_id=None):
    """READ: all results, or one user's results."""
    sql = ("SELECT r.id, u.name, r.module_no, r.score, r.total, r.percentage, "
           "r.grade, r.taken_at FROM results r JOIN users u ON u.id = r.user_id")
    params = ()
    if user_id is not None:
        sql += " WHERE r.user_id = ?"
        params = (user_id,)
    sql += " ORDER BY r.id"
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def rename_user(user_id, new_name):
    """UPDATE: rename a user. Returns True if a row changed."""
    with get_connection() as conn:
        cur = conn.execute("UPDATE users SET name = ? WHERE id = ?", (new_name, user_id))
        return cur.rowcount > 0


def delete_result(result_id, user_id):
    """DELETE: remove one of this user's results. Returns True if a row was removed."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM results WHERE id = ? AND user_id = ?",
                           (result_id, user_id))
        return cur.rowcount > 0


def load_learner(user_id, name):
    """Rebuild a Learner's progress from the database."""
    learner = PremiumLearner(name, user_id)
    for row in fetch_results(user_id):
        learner.record(row["module_no"], row["percentage"])
    return learner


def refresh_learner(learner):
    """Re-read progress from the database (used after a result is deleted)."""
    fresh = load_learner(learner.user_id, learner.name)
    learner.scores, learner.completed = fresh.scores, fresh.completed
    learner.graduation = fresh.graduation


# ---------------------------------------------- MODULE 4: FILES AND CSV
def export_csv(rows, path=None):
    """Write result rows to CSV. Returns number of rows written."""
    path = path or CSV_FILE
    if not rows:
        raise ValueError("No results to export")
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    except PermissionError:
        logging.error("Permission denied writing %s", path)
        raise
    logging.info("Exported %d rows to %s", len(rows), path)
    return len(rows)


def read_csv_average(path=None):
    """Read the CSV back and return the average percentage."""
    path = path or CSV_FILE
    try:
        with open(path, newline="", encoding="utf-8") as f:
            values = [float(r["percentage"]) for r in csv.DictReader(f)]
    except FileNotFoundError:
        print("  CSV not found. Export results first.")
        return None
    except (KeyError, ValueError):
        print("  CSV is damaged or in the wrong format.")
        return None
    return round(sum(values) / len(values), 2) if values else None


# ------------------------------------- MODULE 7: JSON, API, REPORTING
def build_report(rows):
    """Aggregate results into a dict used for JSON and the dashboard."""
    per_module = {}
    for r in rows:
        per_module.setdefault(r["module_no"], []).append(r["percentage"])
    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "attempts": len(rows),
        "modules": {str(m): {"attempts": len(v), "best": max(v),
                             "average": round(sum(v) / len(v), 2)}
                    for m, v in sorted(per_module.items(),
                                       key=lambda kv: (kv[0] == 0, kv[0]))},
    }


def export_json(report, path=None):
    """Write the report dict to a JSON file and return the path."""
    path = path or JSON_FILE
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return path


def fetch_python_tip(url="https://api.github.com/zen", timeout=3):
    """Fetch a short text from a public API; fail gracefully when offline."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read().decode("utf-8")
    except Exception as exc:       # network errors vary, so catch broadly here
        logging.warning("API call failed: %s", exc)
        return "Practice a little every day. (Offline tip: API unavailable)"


# ------------------------------------------------------ HELPER FUNCTIONS
def clean_name(raw):
    """Return a valid display name (2-30 characters) or raise ValueError."""
    if not isinstance(raw, str):
        raise ValueError("Name must be text")
    name = raw.strip()
    if not 2 <= len(name) <= 30:
        raise ValueError("Name must be 2-30 characters")
    return name


def get_quiz(module_no):
    """Return the quiz object for module 1-7, or the graduation quiz for 0."""
    if module_no == 0:
        return GraduationQuiz()
    if module_no in MODULES:
        return PracticeQuiz(module_no)
    raise LookupError("Unknown module")


def run_example(code):
    """Run one of the built-in example snippets and return what it printed."""
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            exec(code, {"__name__": "__example__"})       # only our own fixed examples
    except Exception as exc:                              # show the error instead of crashing
        buffer.write(f"Error: {exc}")
    return buffer.getvalue() or "(no output)"


# ------------------------------------------------------------ TKINTER GUI
NAVY, BLUE, BG, WHITE = "#123B70", "#1976D2", "#F4F7FB", "#FFFFFF"
GREEN, RED, GREY, TEXT = "#2E7D32", "#C62828", "#5F6B7A", "#1F2933"
FONT, MONO = "Segoe UI", "Consolas"


class App(tk.Tk if tk else object):
    """Main window. Every screen is a method: show_login, page_dashboard, ..."""

    def __init__(self):
        super().__init__()
        self.title("Python Learning Platform - 01AP0303")
        self.geometry("1060x720")
        self.minsize(920, 640)
        self.configure(bg=BG)
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=26, font=(FONT, 10))
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"))
        self.learner = None          # PremiumLearner object once logged in
        self.tip_text = None         # text fetched from the API
        self.tip_loading = False
        self.show_login()

    # ---------------------------------------------------------- helpers
    def _clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def _button(self, parent, text, command, color=BLUE):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground=color, activeforeground="white",
                         relief="flat", font=(FONT, 10, "bold"), padx=14, pady=6,
                         cursor="hand2")

    def _title(self, text, sub=None):
        tk.Label(self.body, text=text, font=(FONT, 20, "bold"), fg=NAVY,
                 bg=BG).pack(anchor="w")
        if sub:
            tk.Label(self.body, text=sub, font=(FONT, 11), fg=GREY, bg=BG,
                     wraplength=780, justify="left").pack(anchor="w", pady=(0, 10))

    def _section(self, text):
        tk.Label(self.body, text=text, font=(FONT, 12, "bold"), fg=BLUE,
                 bg=BG).pack(anchor="w")

    def _textbox(self, content, height, mono=False, bg=WHITE):
        """Read-only text area."""
        box = tk.Text(self.body, height=height, wrap="word", bg=bg, relief="flat",
                      font=(MONO, 10) if mono else (FONT, 11), padx=10, pady=8,
                      highlightbackground="#D9E2EC", highlightthickness=1)
        box.insert("1.0", content)
        box.config(state="disabled")
        box.pack(fill="x", pady=(2, 10))
        return box

    @staticmethod
    def _set_text(box, content):
        box.config(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", content)
        box.config(state="disabled")

    def go(self, page, *args):
        """Rebuild the window frame (header + menu) and show one page."""
        self._build_shell()
        page(*args)

    def _build_shell(self):
        self._clear_window()
        header = tk.Frame(self, bg=NAVY, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="Python Learning Platform", bg=NAVY, fg="white",
                 font=(FONT, 15, "bold")).pack(side="left", padx=18)
        tk.Label(header, text=f"{self.learner.name}   |   {self.learner.badge()}",
                 bg=NAVY, fg="#BBDEFB", font=(FONT, 10, "bold")).pack(side="right", padx=18)

        side = tk.Frame(self, bg=WHITE, width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        self.body = tk.Frame(self, bg=BG)
        self.body.pack(side="left", fill="both", expand=True, padx=22, pady=16)

        menu = [("Dashboard", lambda: self.go(self.page_dashboard))]
        for n in MODULES:
            tick = "\u2714 " if n in self.learner.completed else "    "
            menu.append((f"{tick}Module {n}", lambda n=n: self.go(self.page_lesson, n)))
        menu += [("Graduation Quiz", lambda: self.go(self.page_quiz, get_quiz(0))),
                 ("Results & Reports", lambda: self.go(self.page_results)),
                 ("My Profile", lambda: self.go(self.page_profile))]
        for text, command in menu:
            tk.Button(side, text=text, command=command, anchor="w", bg=WHITE, fg=TEXT,
                      activebackground="#E3F2FD", relief="flat", font=(FONT, 10),
                      padx=18, pady=7, cursor="hand2").pack(fill="x")
        self._button(side, "Logout", self.show_login, RED).pack(side="bottom", fill="x",
                                                                 padx=14, pady=14)

    # ------------------------------------------------------------ login
    def show_login(self):
        self.learner = None
        self._clear_window()
        card = tk.Frame(self, bg=WHITE, padx=50, pady=40,
                        highlightbackground="#D9E2EC", highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text="Python Learning Platform", bg=WHITE, fg=NAVY,
                 font=(FONT, 22, "bold")).pack()
        tk.Label(card, text="Programming with Python (01AP0303)", bg=WHITE, fg=GREY,
                 font=(FONT, 11)).pack(pady=(2, 22))
        tk.Label(card, text="Enter your name (2-30 characters)", bg=WHITE, fg=TEXT,
                 font=(FONT, 10)).pack(anchor="w")
        self.name_var = tk.StringVar()
        entry = ttk.Entry(card, textvariable=self.name_var, font=(FONT, 12), width=30)
        entry.pack(pady=(4, 16), ipady=4)
        entry.focus_set()
        entry.bind("<Return>", lambda event: self.login())
        self._button(card, "Start Learning", self.login).pack(fill="x")

    def login(self):
        try:
            name = clean_name(self.name_var.get())
        except ValueError as err:
            messagebox.showwarning("Invalid name", str(err))
            return
        user_id = create_user(name)                  # CREATE (or find existing user)
        self.learner = load_learner(user_id, name)   # progress rebuilt from SQLite
        self.go(self.page_dashboard)

    # -------------------------------------------------------- dashboard
    def page_dashboard(self):
        self._title("Dashboard", self.learner.summary())
        done = len(self.learner.completed)
        ttk.Progressbar(self.body, maximum=len(MODULES), value=done,
                        length=420).pack(anchor="w", pady=(0, 4))
        tk.Label(self.body, text=f"{done} of {len(MODULES)} modules passed "
                                 f"(pass mark {PASS_MARK:.0f}%)",
                 bg=BG, fg=GREY, font=(FONT, 10)).pack(anchor="w")

        grid = tk.Frame(self.body, bg=BG)
        grid.pack(fill="x", pady=14)
        for col in range(4):
            grid.columnconfigure(col, weight=1, uniform="card")
        cards = [(f"Module {n}", m["title"], self.learner.scores.get(n), n in self.learner.completed,
                  "Open", lambda n=n: self.go(self.page_lesson, n))
                 for n, m in MODULES.items()]
        grad = self.learner.graduation or None
        cards.append(("Final", "Graduation Quiz (one question per module)", grad,
                      bool(grad and grad >= PASS_MARK), "Start",
                      lambda: self.go(self.page_quiz, get_quiz(0))))
        for i, (tag, title, best, passed, label, command) in enumerate(cards):
            card = tk.Frame(grid, bg=WHITE, padx=12, pady=10,
                            highlightbackground="#D9E2EC", highlightthickness=1)
            card.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            tk.Label(card, text=tag, bg=WHITE, fg=BLUE, font=(FONT, 9, "bold")).pack(anchor="w")
            tk.Label(card, text=title, bg=WHITE, fg=TEXT, font=(FONT, 10, "bold"),
                     wraplength=170, justify="left", height=3, anchor="nw").pack(anchor="w")
            if best is None:
                status, color = "Not attempted", GREY
            else:
                status = f"Best {best}%  Grade {get_grade(best)}" + ("  \u2714" if passed else "")
                color = GREEN if passed else RED
            tk.Label(card, text=status, bg=WHITE, fg=color, font=(FONT, 9)).pack(anchor="w", pady=4)
            self._button(card, label, command).pack(anchor="w")

        tip = tk.Label(self.body, text="Tip: loading from the internet...", bg=BG, fg=GREY,
                       font=(FONT, 10, "italic"), wraplength=780, justify="left")
        tip.pack(anchor="w", pady=8)
        self._load_tip(tip)

    def _load_tip(self, label):
        """Fetch the API tip in a background thread so the window never freezes."""
        if self.tip_text:
            label.config(text=f"Tip: {self.tip_text}")
            return
        if not self.tip_loading:
            self.tip_loading = True

            def worker():
                self.tip_text = fetch_python_tip()
                self.tip_loading = False
            threading.Thread(target=worker, daemon=True).start()
        self._poll_tip(label)

    def _poll_tip(self, label):
        if not label.winfo_exists():            # user already left the dashboard
            return
        if self.tip_text:
            label.config(text=f"Tip: {self.tip_text}")
        else:
            self.after(300, self._poll_tip, label)

    # ----------------------------------------------------------- lesson
    def page_lesson(self, n):
        m = MODULES[n]
        self._title(f"Module {n}: {m['title']}")
        self._section("Lesson")
        self._textbox(m["lesson"], 5)
        self._section("Example")
        self._textbox(m["example"], m["example"].count("\n") + 1, mono=True, bg="#F1F5F9")
        output = None

        def run():
            self._set_text(output, run_example(m["example"]))

        self._button(self.body, "Run Example", run, "#455A64").pack(anchor="w")
        output = self._textbox("", 3, mono=True, bg="#F1F5F9")
        self._section("Practice task")
        tk.Label(self.body, text=m["practice"], bg=BG, fg=TEXT, font=(FONT, 11),
                 wraplength=780, justify="left").pack(anchor="w", pady=(2, 12))
        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w")
        self._button(row, f"Take Quiz ({len(m['quiz'])} questions)",
                     lambda: self.go(self.page_quiz, get_quiz(n))).pack(side="left")
        self._button(row, "Back to Dashboard", lambda: self.go(self.page_dashboard),
                     "#78909C").pack(side="left", padx=8)

    # ------------------------------------------------------------- quiz
    def page_quiz(self, quiz):
        self.quiz = quiz
        self.q_index = 0
        self.answers = []
        self.quiz_frame = tk.Frame(self.body, bg=BG)
        self.quiz_frame.pack(fill="both", expand=True)
        self._render_question()

    def _render_question(self):
        for widget in self.quiz_frame.winfo_children():
            widget.destroy()
        frame, quiz, i = self.quiz_frame, self.quiz, self.q_index
        q = quiz.questions[i]
        total = len(quiz.questions)
        tk.Label(frame, text=quiz.title_line(), font=(FONT, 20, "bold"), fg=NAVY,
                 bg=BG).pack(anchor="w")
        tk.Label(frame, text=f"Question {i + 1} of {total}", font=(FONT, 11), fg=GREY,
                 bg=BG).pack(anchor="w")
        ttk.Progressbar(frame, maximum=total, value=i, length=420).pack(anchor="w", pady=8)
        tk.Label(frame, text=q.text, font=(FONT, 14, "bold"), fg=TEXT, bg=BG,
                 wraplength=780, justify="left").pack(anchor="w", pady=(12, 8))
        self.choice = tk.IntVar(value=-1)
        self.radios = []
        for idx, option in enumerate(q.options):
            radio = tk.Radiobutton(frame, text=option, variable=self.choice, value=idx,
                                   font=(FONT, 12), bg=BG, activebackground=BG, fg=TEXT,
                                   disabledforeground=TEXT, anchor="w")
            radio.pack(fill="x", pady=2)
            self.radios.append(radio)
        self.feedback = tk.Label(frame, text="", font=(FONT, 11, "bold"), bg=BG,
                                 wraplength=780, justify="left")
        self.feedback.pack(anchor="w", pady=12)
        self.checked = False
        self.primary = self._button(frame, "Check Answer", self._quiz_primary)
        self.primary.pack(anchor="w")

    def _quiz_primary(self):
        """One button with three jobs: check the answer, go to next question, finish."""
        q = self.quiz.questions[self.q_index]
        last = self.q_index == len(self.quiz.questions) - 1
        if not self.checked:
            choice = self.choice.get()
            if choice < 0:
                messagebox.showinfo("Choose an answer", "Select one option first.")
                return
            self.answers.append(choice)
            correct = q.is_correct(choice)
            for radio in self.radios:
                radio.config(state="disabled")
            if correct:
                message = "Correct! " + q.explanation
            else:
                message = f"Not quite. Correct answer: {q.options[q.answer_index]}. {q.explanation}"
            self.feedback.config(text=message, fg=GREEN if correct else RED)
            self.checked = True
            self.primary.config(text="Finish Quiz" if last else "Next Question")
        elif last:
            self._finish_quiz()
        else:
            self.q_index += 1
            self._render_question()

    def _finish_quiz(self):
        quiz = self.quiz
        score, total = quiz.score(self.answers), len(quiz.questions)
        pct, grade = save_result(self.learner.user_id, quiz.module_no, score, total)
        self.learner.record(quiz.module_no, pct)
        self.go(self.page_result, quiz, list(self.answers), score, total, pct, grade)

    def page_result(self, quiz, answers, score, total, pct, grade):
        self._title("Quiz Result", quiz.title_line())
        color = GREEN if pct >= PASS_MARK else RED
        tk.Label(self.body, text=f"{score}/{total}    {pct}%    Grade {grade}",
                 font=(FONT, 26, "bold"), fg=color, bg=BG).pack(anchor="w")
        tk.Label(self.body, text=feedback_message(pct), font=(FONT, 12), fg=TEXT,
                 bg=BG).pack(anchor="w", pady=(0, 10))
        lines = []
        for number, (q, a) in enumerate(zip(quiz.questions, answers), 1):
            mark = "\u2714" if q.is_correct(a) else "\u2718"
            lines.append(f"{mark} Q{number}. {q.text}")
            lines.append(f"      Your answer: {q.options[a]}")
            if not q.is_correct(a):
                lines.append(f"      Correct answer: {q.options[q.answer_index]}")
            lines.append(f"      {q.explanation}\n")
        self._textbox("\n".join(lines), 14)
        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w")
        self._button(row, "Retry Quiz",
                     lambda: self.go(self.page_quiz, get_quiz(quiz.module_no))).pack(side="left")
        self._button(row, "Dashboard", lambda: self.go(self.page_dashboard),
                     "#78909C").pack(side="left", padx=8)

    # ---------------------------------------------------------- results
    def page_results(self):
        self._title("Results & Reports", "Your quiz attempts, stored in SQLite.")
        rows = fetch_results(self.learner.user_id)               # READ
        columns = (("id", "ID", 50), ("module", "Quiz", 120), ("score", "Score", 80),
                   ("pct", "Percentage", 100), ("grade", "Grade", 70), ("when", "Taken at", 180))
        self.tree = ttk.Treeview(self.body, columns=[c[0] for c in columns],
                                 show="headings", height=7, selectmode="browse")
        for key, heading, width in columns:
            self.tree.heading(key, text=heading)
            self.tree.column(key, width=width, anchor="center")
        for r in rows:
            quiz_name = "Graduation" if r["module_no"] == 0 else f"Module {r['module_no']}"
            self.tree.insert("", "end", iid=str(r["id"]),
                             values=(r["id"], quiz_name, f"{r['score']}/{r['total']}",
                                     f"{r['percentage']}%", r["grade"], r["taken_at"]))
        self.tree.pack(fill="x", pady=(0, 8))

        self._section("Report per module")
        report = build_report(rows)
        summary = ttk.Treeview(self.body, columns=("m", "a", "b", "v"), show="headings",
                               height=5, selectmode="none")
        for key, heading in (("m", "Quiz"), ("a", "Attempts"), ("b", "Best %"), ("v", "Average %")):
            summary.heading(key, text=heading)
            summary.column(key, width=120, anchor="center")
        for module, data in report["modules"].items():
            summary.insert("", "end", values=("Graduation" if module == "0" else f"Module {module}",
                                              data["attempts"], data["best"], data["average"]))
        summary.pack(fill="x", pady=(2, 10))

        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w")
        self._button(row, "Delete Selected", self.delete_selected, RED).pack(side="left")
        self._button(row, "Export CSV", self.export_results_csv).pack(side="left", padx=8)
        self._button(row, "Export JSON Report", self.export_results_json).pack(side="left")

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Nothing selected", "Click an attempt in the table first.")
            return
        if not messagebox.askyesno("Delete result", "Delete the selected attempt?"):
            return
        if delete_result(int(selected[0]), self.learner.user_id):          # DELETE
            refresh_learner(self.learner)
        self.go(self.page_results)

    def _ask_save_path(self, title, default_name, kind, pattern):
        return filedialog.asksaveasfilename(title=title, initialdir=DATA_DIR,
                                            initialfile=default_name,
                                            defaultextension=pattern[1:],
                                            filetypes=[(kind, pattern)])

    def export_results_csv(self):
        rows = fetch_results(self.learner.user_id)
        if not rows:
            messagebox.showinfo("Nothing to export", "Take a quiz first.")
            return
        path = self._ask_save_path("Save results as CSV", "results.csv", "CSV files", "*.csv")
        if not path:
            return
        try:
            count = export_csv(rows, path)
        except OSError as err:
            messagebox.showerror("Export failed", str(err))
            return
        average = read_csv_average(path)
        messagebox.showinfo("CSV exported",
                            f"{count} rows saved to:\n{path}\n\nAverage read back from the file: {average}%")

    def export_results_json(self):
        rows = fetch_results(self.learner.user_id)
        if not rows:
            messagebox.showinfo("Nothing to export", "Take a quiz first.")
            return
        path = self._ask_save_path("Save report as JSON", "report.json", "JSON files", "*.json")
        if not path:
            return
        try:
            export_json(build_report(rows), path)
        except OSError as err:
            messagebox.showerror("Export failed", str(err))
            return
        messagebox.showinfo("Report saved", f"JSON report saved to:\n{path}")

    # ---------------------------------------------------------- profile
    def page_profile(self):
        self._title("My Profile", self.learner.summary())
        card = tk.Frame(self.body, bg=WHITE, padx=24, pady=20,
                        highlightbackground="#D9E2EC", highlightthickness=1)
        card.pack(anchor="w", fill="x")
        for label, value in (("Name", self.learner.name),
                             ("Badge", self.learner.badge()),
                             ("Modules passed", f"{len(self.learner.completed)} / {len(MODULES)}"),
                             ("Average of best scores", f"{self.learner.overall()}%"),
                             ("Best graduation quiz", f"{self.learner.graduation}%")):
            line = tk.Frame(card, bg=WHITE)
            line.pack(fill="x", pady=3)
            tk.Label(line, text=label, width=24, anchor="w", bg=WHITE, fg=GREY,
                     font=(FONT, 11)).pack(side="left")
            tk.Label(line, text=value, bg=WHITE, fg=TEXT, font=(FONT, 11, "bold")).pack(side="left")

        self._section("Change my name")
        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w", pady=6)
        self.rename_var = tk.StringVar(value=self.learner.name)
        ttk.Entry(row, textvariable=self.rename_var, font=(FONT, 11), width=28).pack(side="left", ipady=3)
        self._button(row, "Rename", self.rename).pack(side="left", padx=8)

    def rename(self):
        try:
            new_name = clean_name(self.rename_var.get())
            rename_user(self.learner.user_id, new_name)                    # UPDATE
        except ValueError as err:
            messagebox.showwarning("Invalid name", str(err))
            return
        except sqlite3.IntegrityError:
            messagebox.showwarning("Name taken", "Another learner already uses that name.")
            return
        self.learner.name = new_name
        self.go(self.page_profile)


# ------------------------------------------------------- TEST CASES
def run_tests():
    """Seventeen test cases: normal, boundary, invalid, file/db, integrated, helpers."""
    global DB_FILE, CSV_FILE
    old_db, old_csv = DB_FILE, CSV_FILE
    results = []

    def check(tid, feature, cond):
        results.append((tid, feature, "Pass" if cond else "Fail"))

    def raises(exc_type, func, *args):
        try:
            func(*args)
        except exc_type:
            return True
        return False

    with tempfile.TemporaryDirectory() as tmp:      # tests never touch your real data
        DB_FILE = os.path.join(tmp, "test.db")
        CSV_FILE = os.path.join(tmp, "test.csv")
        try:
            init_db()
            check("TC01", "Normal: 8/10 = 80%", calculate_percentage(8, 10) == 80.0)
            check("TC02", "Boundary: 50% is grade C", get_grade(50) == "C")
            check("TC03", "Boundary: 0% is grade F", get_grade(0) == "F")
            check("TC04", "Boundary: 90% is grade A+", get_grade(90) == "A+")
            check("TC05", "Invalid: total 0 raises ValueError",
                  raises(ValueError, calculate_percentage, 5, 0))
            check("TC06", "Invalid: score above total raises ValueError",
                  raises(ValueError, calculate_percentage, 6, 5))
            uid = create_user("TestUser")
            save_result(uid, 1, 3, 4)
            rows = fetch_results(uid)
            check("TC07", "Database: save + fetch result (75.0%)",
                  len(rows) == 1 and rows[0]["percentage"] == 75.0)
            n = export_csv(rows)
            check("TC08", "CSV: export then read average",
                  n == 1 and read_csv_average() == 75.0)
            learner = load_learner(uid, "TestUser")
            check("TC09", "Integrated: summary uses DB data", "1/7" in learner.summary())
            extra = PremiumLearner("Extra")
            for m in range(1, 7):
                extra.record(m, 80)
            extra.record(0, 90)            # graduation quiz must not count as a module
            check("TC10", "Graduation quiz is not counted as a module",
                  "6/7" in extra.summary() and extra.badge() == "IN PROGRESS")
            other = create_user("OtherUser")
            check("TC11", "Security: cannot delete another user's result",
                  not delete_result(rows[0]["id"], other) and len(fetch_results(uid)) == 1)

            # ---- helpers used by the windows
            check("TC12", "Name check: trims spaces, rejects 1 and 31 characters",
                  clean_name("  Asha ") == "Asha"
                  and raises(ValueError, clean_name, "x")
                  and raises(ValueError, clean_name, "a" * 31))
            check("TC13", "Quiz factory: module 3, graduation (0) and unknown module",
                  isinstance(get_quiz(3), PracticeQuiz)
                  and isinstance(get_quiz(0), GraduationQuiz)
                  and raises(LookupError, get_quiz, 99))
            quiz = get_quiz(3)
            perfect = quiz.score([q.answer_index for q in quiz.questions])
            pct = calculate_percentage(perfect, len(quiz.questions))
            grade = get_grade(pct)
            check("TC14", "Quiz scoring: all correct = 100% / A+, all wrong = 0",
                  pct == 100.0 and grade == "A+"
                  and quiz.score([(q.answer_index + 1) % len(q.options) for q in quiz.questions]) == 0)
            rid = create_user("ReportUser")
            save_result(rid, 1, 4, 4)
            save_result(rid, 1, 2, 4)
            save_result(rid, 0, 3, 7)
            report = build_report(fetch_results(rid))
            check("TC15", "Report: attempts, best and average; graduation listed last",
                  report["attempts"] == 3 and report["modules"]["1"]["best"] == 100.0
                  and report["modules"]["1"]["average"] == 75.0
                  and list(report["modules"])[-1] == "0")
            json_path = export_json(report, os.path.join(tmp, "report.json"))
            with open(json_path, encoding="utf-8") as f:
                check("TC16", "JSON: export then load gives the same report",
                      json.load(f) == report)
            check("TC17", "Update: renaming to an existing name is rejected",
                  raises(sqlite3.IntegrityError, rename_user, other, "TestUser"))
        except Exception as exc:               # a crash inside a test counts as a failure
            check("ERR", f"Unexpected error: {exc}", False)
        finally:
            DB_FILE, CSV_FILE = old_db, old_csv

    print(f"\n{'ID':<6}{'Feature':<72}{'Status'}")
    for r in results:
        print(f"{r[0]:<6}{r[1]:<72}{r[2]}")
    return len(results) == 17 and all(r[2] == "Pass" for r in results)


def main():
    if "--test" in sys.argv:
        sys.exit(0 if run_tests() else 1)
    if tk is None:
        print("tkinter is not installed. On Linux run: sudo apt install python3-tk")
        sys.exit(1)
    init_db()
    try:
        app = App()
    except tk.TclError as err:
        print(f"Could not open a window: {err}")
        sys.exit(1)
    app.mainloop()


if __name__ == "__main__":
    main()
