# 🎯 AI Mock Interview System

A Streamlit app where you practise interviews, get AI scoring and feedback, and track progress.
Works **with or without** an API key (offline question bank + rule-based scoring is built in).

## 1. Architecture

```
Streamlit UI (app.py + views/)  ->  ai_engine.py  ->  Gemini / OpenAI (REST)  or  offline fallback
            |                                                     
            +--> database.py (SQLite)   +--> report.py (PDF)   +--> speech.py (voice)   +--> charts.py (Plotly)
```

## 2. Folder structure

| Path | Purpose |
|---|---|
| `app.py` | Entry point: login/register screen, sidebar navigation, page routing |
| `config.py` | Categories, difficulty levels, DB path, reads API keys from environment variables |
| `database.py` | SQLite tables (users, interviews, answers, resumes) and all queries |
| `auth.py` | Registration/login with salted PBKDF2 password hashing |
| `ai_engine.py` | Question generation, follow-ups, answer evaluation, resume analysis (+ offline fallback) |
| `question_bank.py` | 63 built-in questions (7 categories x 3 levels) with key concepts and model answers |
| `speech.py` | Speech-to-text with SpeechRecognition |
| `resume_utils.py` | Reads text from PDF/TXT resumes |
| `report.py` | PDF report with ReportLab |
| `charts.py` | Plotly charts (progress line, subject bars, skill radar) |
| `ui.py` | Shared styling and display helpers |
| `views/` | One file per page: dashboard, interview, results, history, profile, resume, leaderboard |
| `tests/test_core.py` | Automated tests for the non-UI modules |
| `data/` | The SQLite file `interview.db` is created here automatically |
| `.env.example` | Template for your API key |
| `requirements.txt` | Python dependencies |

## 3. Installation (Python 3.10+)

```bash
cd ai_mock_interview
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
```

## 4. API key (optional but recommended)

1. Copy `.env.example` to `.env`.
2. Paste ONE key: `GEMINI_API_KEY=...` (free at https://aistudio.google.com/app/apikey) or `OPENAI_API_KEY=...`.
3. Never commit `.env` (it is already in `.gitignore`).
4. If a model name is retired, change `GEMINI_MODEL` / `OPENAI_MODEL` in `.env`.

Without a key the sidebar/Interview page says "offline mode" and everything still works.
If an AI call ever fails (no internet, quota), the app silently falls back to offline mode.

## 4b. One-click start (Windows)

Double-click `run.bat`. It creates the virtual environment, installs the libraries (first time only) and starts the app.
Double-click `run_network.bat` to also let phones/laptops on the same WiFi open the app.

## 5. Test, then run

```bash
python tests/test_core.py      # should print "All tests passed."
streamlit run app.py           # opens http://localhost:8501
```

## 6. How scoring works

Every answer gets 0-10 for Accuracy, Technical Knowledge, Grammar, Communication and Relevance
(overall = their average), plus mistakes, explanation, model answer, a better way to answer and a tip.
With an API key the AI writes these; offline, keyword coverage, length, structure and grammar rules are used.

## 7. Voice interviews

Tick "Enable voice answers" when starting. Record in the browser, press "Convert speech to text", edit, submit.
Speech recognition uses Google's free web API, so it needs internet. (Older Streamlit versions show a WAV upload box instead.)

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `streamlit: command not found` | Activate the virtual environment, then `pip install -r requirements.txt` |
| Voice does not work | Needs internet; also allow microphone permission in the browser |
| Scanned PDF resume rejected | Use a text-based PDF or a .txt file |
| Want a clean start | Stop the app and delete `data/interview.db` |
