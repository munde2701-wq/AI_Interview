"""SQLite layer. Every function opens and closes its own connection (safe for Streamlit reruns)."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    education TEXT DEFAULT '',
    skills TEXT DEFAULT '',
    experience_level TEXT DEFAULT 'Fresher',
    target_role TEXT DEFAULT 'Python Developer',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS interviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    num_questions INTEGER NOT NULL,
    avg_score REAL DEFAULT 0,
    status TEXT DEFAULT 'in_progress',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    interview_id INTEGER NOT NULL,
    q_no INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT DEFAULT '',
    is_followup INTEGER DEFAULT 0,
    accuracy REAL DEFAULT 0,
    technical REAL DEFAULT 0,
    grammar REAL DEFAULT 0,
    communication REAL DEFAULT 0,
    relevance REAL DEFAULT 0,
    overall REAL DEFAULT 0,
    feedback TEXT DEFAULT '{}',
    time_taken INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (interview_id) REFERENCES interviews(id)
);
CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT,
    ats_score REAL,
    analysis TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------- users
def create_user(name, email, password_hash, salt, education="", skills="",
                experience_level="Fresher", target_role="Python Developer") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (name,email,password_hash,salt,education,skills,"
            "experience_level,target_role,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (name, email.lower(), password_hash, salt, education, skills,
             experience_level, target_role, _now()),
        )
        return cur.lastrowid


def get_user_by_email(email: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()
        return dict(row) if row else None


def get_user(user_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def update_profile(user_id, name, education, skills, experience_level, target_role) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET name=?, education=?, skills=?, experience_level=?, target_role=? WHERE id=?",
            (name, education, skills, experience_level, target_role, user_id),
        )


# ----------------------------------------------------------- interviews
def create_interview(user_id, category, difficulty, num_questions) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO interviews (user_id,category,difficulty,num_questions,created_at) VALUES (?,?,?,?,?)",
            (user_id, category, difficulty, num_questions, _now()),
        )
        return cur.lastrowid


def save_answer(interview_id, q_no, question, answer, is_followup, scores: dict,
                feedback: dict, time_taken=0) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO answers (interview_id,q_no,question,answer,is_followup,accuracy,technical,"
            "grammar,communication,relevance,overall,feedback,time_taken,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (interview_id, q_no, question, answer, int(is_followup),
             scores["accuracy"], scores["technical"], scores["grammar"],
             scores["communication"], scores["relevance"], scores["overall"],
             json.dumps(feedback), int(time_taken), _now()),
        )
        return cur.lastrowid


def finish_interview(interview_id: int) -> float:
    """Average the 'overall' score of all answers and mark the interview completed."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT AVG(overall) AS a FROM answers WHERE interview_id = ?", (interview_id,)
        ).fetchone()
        avg = round(row["a"] or 0, 2)
        conn.execute(
            "UPDATE interviews SET avg_score=?, status='completed' WHERE id=?", (avg, interview_id)
        )
        return avg


def get_interview(interview_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM interviews WHERE id = ?", (interview_id,)).fetchone()
        return dict(row) if row else None


def get_interviews(user_id: int, completed_only=True):
    sql = "SELECT * FROM interviews WHERE user_id = ?"
    if completed_only:
        sql += " AND status = 'completed'"
    sql += " ORDER BY id DESC"
    with get_conn() as conn:
        return [dict(r) for r in conn.execute(sql, (user_id,)).fetchall()]


def get_answers(interview_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM answers WHERE interview_id = ? ORDER BY id", (interview_id,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["feedback"] = json.loads(d["feedback"] or "{}")
        except json.JSONDecodeError:
            d["feedback"] = {}
        out.append(d)
    return out


def delete_interview(interview_id: int, user_id: int) -> None:
    with get_conn() as conn:
        owner = conn.execute("SELECT user_id FROM interviews WHERE id=?", (interview_id,)).fetchone()
        if owner and owner["user_id"] == user_id:
            conn.execute("DELETE FROM answers WHERE interview_id=?", (interview_id,))
            conn.execute("DELETE FROM interviews WHERE id=?", (interview_id,))


def get_criteria_averages(user_id: int) -> dict:
    """Average score per evaluation criterion across all completed interviews."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT AVG(a.accuracy) acc, AVG(a.technical) tech, AVG(a.grammar) gram, "
            "AVG(a.communication) comm, AVG(a.relevance) rel "
            "FROM answers a JOIN interviews i ON i.id = a.interview_id "
            "WHERE i.user_id = ? AND i.status = 'completed'", (user_id,)
        ).fetchone()
    if not row or row["acc"] is None:
        return {}
    return {
        "Accuracy": round(row["acc"], 2), "Technical Knowledge": round(row["tech"], 2),
        "Grammar": round(row["gram"], 2), "Communication": round(row["comm"], 2),
        "Relevance": round(row["rel"], 2),
    }


def get_leaderboard(limit=20):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT u.id AS user_id, u.name, u.target_role, COUNT(i.id) AS interviews, "
            "ROUND(AVG(i.avg_score),2) AS avg_score, ROUND(MAX(i.avg_score),2) AS best_score "
            "FROM users u JOIN interviews i ON i.user_id = u.id AND i.status='completed' "
            "GROUP BY u.id ORDER BY avg_score DESC, interviews DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


# -------------------------------------------------------------- resumes
def save_resume(user_id, filename, ats_score, analysis: dict) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO resumes (user_id,filename,ats_score,analysis,created_at) VALUES (?,?,?,?,?)",
            (user_id, filename, ats_score, json.dumps(analysis), _now()),
        )
        return cur.lastrowid


def get_resumes(user_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["analysis"] = json.loads(d["analysis"] or "{}")
        except json.JSONDecodeError:
            d["analysis"] = {}
        out.append(d)
    return out


def get_asked_questions(user_id: int, limit: int = 60):
    """Questions this user has already seen (used so every interview gets new questions)."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT a.question FROM answers a JOIN interviews i ON i.id = a.interview_id "
            "WHERE i.user_id = ? AND a.is_followup = 0 ORDER BY a.id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [r["question"] for r in rows]
