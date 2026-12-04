"""Core tests (no Streamlit needed).  Run:  python tests/test_core.py   (or: pytest -q)"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_tmp = tempfile.mkdtemp()
os.environ["MOCK_DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["GEMINI_API_KEY"] = ""      # force offline mode for deterministic tests
os.environ["OPENAI_API_KEY"] = ""

import ai_engine  # noqa: E402
import auth  # noqa: E402
import config  # noqa: E402
import database as db  # noqa: E402
import report  # noqa: E402
import resume_utils  # noqa: E402
from question_bank import BANK  # noqa: E402

db.init_db()


def test_auth():
    user, err = auth.register("Test User", "test@example.com", "secret1", "BSc", "Python", "Fresher", "Data Analyst")
    assert err is None and user["email"] == "test@example.com"
    assert auth.register("Test User", "test@example.com", "secret1")[1] is not None   # duplicate
    assert auth.register("X", "bad-email", "secret1")[1] is not None
    assert auth.register("Valid", "v@example.com", "123")[1] is not None
    assert auth.login("test@example.com", "secret1")[0] is not None
    assert auth.login("test@example.com", "wrong")[0] is None


def test_question_bank():
    assert set(BANK) == set(config.CATEGORIES)
    for cat in config.CATEGORIES:
        qs = ai_engine.generate_questions(cat, "Easy", 5)
        assert len(qs) == 5 and len(set(qs)) == 5


def test_questions_differ_between_interviews():
    first = ai_engine.generate_questions("Python Developer", "Medium", 3)
    second = ai_engine.generate_questions("Python Developer", "Medium", 3, asked=first)
    assert not set(first) & set(second)


def test_evaluation():
    q = "What is the difference between a list and a tuple in Python?"
    good = ("A list is mutable so you can change it after creation, while a tuple is immutable. "
            "Tuples are faster and can be used as dictionary keys, for example coordinates.")
    s_good, fb = ai_engine.evaluate_answer(q, good, "Python Developer")
    s_bad, _ = ai_engine.evaluate_answer(q, "idk", "Python Developer")
    s_none, _ = ai_engine.evaluate_answer(q, "", "Python Developer")
    assert s_good["overall"] > s_bad["overall"] > s_none["overall"] == 0
    for key in ("accuracy", "technical", "grammar", "communication", "relevance", "overall"):
        assert 0 <= s_good[key] <= 10
    assert fb["correct_answer"] and fb["mistakes"]


def test_followup_and_resume():
    assert ai_engine.generate_followup("Q?", "", "HR Interview") is None
    assert ai_engine.generate_followup("Q?", "Some answer here about things", "HR Interview")
    r = ai_engine.analyze_resume("Skills: Python, SQL, Pandas. Projects: improved accuracy by 20%. "
                                 "Education: BSc. mail me@x.com " * 5, "Data Analyst")
    assert 0 <= r["ats_score"] <= 100 and r["suggestions"]


def test_database_and_report():
    user = auth.login("test@example.com", "secret1")[0]
    iid = db.create_interview(user["id"], "Python Developer", "Easy", 1)
    q = "What is the difference between a list and a tuple in Python?"
    scores, fb = ai_engine.evaluate_answer(q, "A list is mutable and a tuple is immutable.", "Python Developer")
    db.save_answer(iid, 1, q, "A list is mutable and a tuple is immutable.", False, scores, fb, 30)
    avg = db.finish_interview(iid)
    assert avg == scores["overall"]
    assert len(db.get_interviews(user["id"])) == 1
    assert db.get_criteria_averages(user["id"])["Accuracy"] == scores["accuracy"]
    assert db.get_leaderboard()[0]["name"] == "Test User"
    assert q in db.get_asked_questions(user["id"])
    pdf = report.build_pdf(user, db.get_interview(iid), db.get_answers(iid))
    assert pdf.startswith(b"%PDF")
    db.save_resume(user["id"], "cv.txt", 55.0, {"summary": "ok"})
    assert db.get_resumes(user["id"])[0]["analysis"]["summary"] == "ok"
    db.delete_interview(iid, user["id"])
    assert db.get_interviews(user["id"]) == []


def test_resume_reader():
    text, err = resume_utils.extract_text("cv.txt", b"Python developer with SQL and Pandas experience. " * 3)
    assert err is None and "Python" in text
    assert resume_utils.extract_text("cv.docx", b"x")[1] is not None


def test_json_parser():
    assert ai_engine._parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert ai_engine._parse_json('noise {"a": [1,2]} noise') == {"a": [1, 2]}
    assert ai_engine._parse_json("not json") is None


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                print(f"FAIL  {name}: {exc!r}")
    print("\nAll tests passed." if not failed else f"\n{failed} test(s) failed.")
    sys.exit(1 if failed else 0)
