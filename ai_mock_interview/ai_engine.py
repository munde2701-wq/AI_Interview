"""AI layer: question generation, follow-ups, answer evaluation and resume analysis.

Provider order: Gemini (GEMINI_API_KEY) -> OpenAI (OPENAI_API_KEY) -> offline mode.
If an API call fails for ANY reason, the function silently falls back to offline mode,
so the app never crashes because of a missing key, no internet or a quota error.
"""
import json
import random
import re

import requests

import config
from question_bank import BANK, ROLE_SKILLS

TIMEOUT = 40


# ------------------------------------------------------------ providers
def active_provider() -> str:
    if config.get_gemini_key():
        return "Gemini"
    if config.get_openai_key():
        return "OpenAI"
    return "Offline"


def _call_gemini(prompt: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.gemini_model()}:generateContent"
    resp = requests.post(
        url,
        headers={"x-goog-api-key": config.get_gemini_key(), "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"}},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def _call_openai(prompt: str) -> str:
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {config.get_openai_key()}", "Content-Type": "application/json"},
        json={"model": config.openai_model(), "temperature": 0.8,
              "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": "You are an expert interviewer. Reply with valid JSON only."},
                           {"role": "user", "content": prompt}]},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _ask_json(prompt: str):
    """Returns parsed JSON (dict/list) or None when AI is unavailable or fails."""
    provider = active_provider()
    if provider == "Offline":
        return None
    try:
        text = _call_gemini(prompt) if provider == "Gemini" else _call_openai(prompt)
        return _parse_json(text)
    except Exception:
        return None


def _parse_json(text: str):
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
    return None


# ------------------------------------------------------------ questions
def _bank_lookup(question: str):
    for cat in BANK.values():
        for items in cat.values():
            for q, kws, ideal in items:
                if q.strip().lower() == (question or "").strip().lower():
                    return kws, ideal
    return None


def _offline_questions(category, difficulty, n, asked):
    pool = BANK.get(category, BANK["Technical Interview"])
    order = [difficulty] + [d for d in ("Easy", "Medium", "Hard") if d != difficulty]
    asked_l = {a.lower() for a in asked}
    picked = []
    for d in order:
        items = [q for q, _, _ in pool.get(d, []) if q.lower() not in asked_l and q not in picked]
        random.shuffle(items)
        picked.extend(items)
        if len(picked) >= n:
            break
    if not picked:  # everything asked before: allow repeats rather than fail
        picked = [q for d in order for q, _, _ in pool.get(d, [])]
        random.shuffle(picked)
    return picked[:n]


def generate_questions(category, difficulty, n=5, asked=None, profile=None):
    """Returns a list of question strings (always at least 1)."""
    asked = asked or []
    n = max(1, int(n))
    profile = profile or {}
    prompt = (
        f"Generate {n} DIFFERENT interview questions for a '{category}' interview at {difficulty} difficulty. "
        f"Candidate level: {profile.get('experience_level', 'Fresher')}; skills: {profile.get('skills', 'n/a')}. "
        "Mix technical and practical questions (HR category = behavioural questions). "
        f"Do NOT repeat any of these earlier questions: {json.dumps(asked[-30:])}. "
        'Return JSON exactly like {"questions": ["question 1", "question 2"]}.'
    )
    data = _ask_json(prompt)
    questions = []
    if isinstance(data, dict) and isinstance(data.get("questions"), list):
        questions = [str(q).strip() for q in data["questions"] if str(q).strip()]
    elif isinstance(data, list):
        questions = [str(q).strip() for q in data if str(q).strip()]
    if len(questions) < n:
        extra = _offline_questions(category, difficulty, n - len(questions), asked + questions)
        questions.extend(extra)
    return questions[:n]


FOLLOWUP_TEMPLATES = [
    "Can you explain that with a real-world example from a project you worked on?",
    "What challenges might you face when applying this in practice, and how would you handle them?",
    "What are the trade-offs or limitations of the approach you described?",
    "How would you explain this concept to a non-technical person?",
]


def generate_followup(question, answer, category, difficulty="Medium"):
    if not (answer or "").strip():
        return None
    prompt = (
        f"You are interviewing for a '{category}' role ({difficulty}). Question: {question}\n"
        f"Candidate answer: {answer}\n"
        "Ask ONE short, specific follow-up question that digs into something the candidate said "
        'or missed. Return JSON: {"followup": "..."}'
    )
    data = _ask_json(prompt)
    if isinstance(data, dict) and str(data.get("followup", "")).strip():
        return str(data["followup"]).strip()
    words = re.findall(r"[A-Za-z_]{5,}", answer)
    if words and random.random() < 0.5:
        return f"You mentioned '{random.choice(words)}'. Could you go deeper on that and give an example?"
    return random.choice(FOLLOWUP_TEMPLATES)


# ----------------------------------------------------------- evaluation
def _clamp(v, lo=0.0, hi=10.0) -> float:
    try:
        return round(max(lo, min(hi, float(v))), 1)
    except (TypeError, ValueError):
        return 0.0


def _tokens(text):
    return set(re.findall(r"[a-z0-9_+#@.-]{2,}", (text or "").lower()))


def _offline_evaluate(question, answer):
    answer = (answer or "").strip()
    found = _bank_lookup(question)
    keywords, ideal = found if found else ([], "")
    if not answer:
        zero = {"accuracy": 0, "technical": 0, "grammar": 0, "communication": 0, "relevance": 0, "overall": 0}
        return zero, {
            "mistakes": ["No answer was provided."],
            "explanation": "An unanswered question scores zero. Even a partial answer earns credit.",
            "correct_answer": ideal or "Review this topic and try writing a short, structured answer.",
            "better_way": "Start with a one-line definition, add an example, then mention a trade-off.",
            "tip": "Never skip a question: structure your thoughts as Definition -> Example -> Use case.",
        }
    words = answer.split()
    wc = len(words)
    ans_tokens, q_tokens = _tokens(answer), _tokens(question)
    kw_hits = [k for k in keywords if k.lower() in answer.lower()]
    missing = [k for k in keywords if k not in kw_hits]
    coverage = len(kw_hits) / len(keywords) if keywords else min(1.0, wc / 60)
    q_overlap = len(ans_tokens & q_tokens) / max(1, len(q_tokens))

    length_factor = min(1.0, wc / 40)
    accuracy = _clamp(1 + 9 * (0.75 * coverage + 0.25 * length_factor) * (0.5 + 0.5 * length_factor))
    technical = _clamp(1 + 9 * coverage * (0.6 + 0.4 * length_factor))
    relevance = _clamp(2 + 8 * min(1.0, 0.6 * coverage + 0.4 * min(1.0, q_overlap * 2)) * (0.4 + 0.6 * length_factor))

    # grammar heuristics
    grammar = 10.0
    sentences = [s.strip() for s in re.split(r"[.!?]+", answer) if s.strip()]
    if answer[0].islower():
        grammar -= 1.5
    if answer[-1] not in ".!?":
        grammar -= 1
    if re.search(r"\bi\b", answer):
        grammar -= 1.5
    if re.search(r"\b(\w+)\s+\1\b", answer.lower()):
        grammar -= 1.5
    if sentences and sum(1 for s in sentences if s[0].islower()) > len(sentences) / 2:
        grammar -= 1.5
    if wc < 8:
        grammar -= 2
    grammar = _clamp(grammar)

    # communication: length in a sensible range + structure words
    structure = len(re.findall(r"\b(first|second|because|for example|for instance|therefore|however|in conclusion|such as)\b",
                               answer.lower()))
    comm = 3 + 4 * (1 if 30 <= wc <= 200 else wc / 30 if wc < 30 else 0.7) + min(3, structure)
    comm = _clamp(comm)

    overall = _clamp((accuracy + technical + grammar + comm + relevance) / 5)
    mistakes = []
    if missing:
        mistakes.append("Important points were not covered: " + ", ".join(missing[:5]) + ".")
    if wc < 25:
        mistakes.append("The answer is too short to show real understanding.")
    if grammar < 7:
        mistakes.append("There are grammar or punctuation issues (capitalisation, repeated words or missing full stops).")
    if not mistakes:
        mistakes.append("No major mistakes found. Good answer.")
    feedback = {
        "mistakes": mistakes,
        "explanation": (f"You covered {len(kw_hits)} of {len(keywords)} key concepts. " if keywords
                        else "Offline mode cannot verify facts, so the score is based on depth, structure and clarity. ")
                       + "Add a concrete example to strengthen the answer.",
        "correct_answer": ideal or "Set GEMINI_API_KEY or OPENAI_API_KEY to get a model-written ideal answer.",
        "better_way": "Use this structure: 1) one-line definition, 2) how it works, 3) a short example, 4) when to use it or its limits.",
        "tip": "Practise speaking in 4-6 clear sentences and include the key terms: "
               + (", ".join(missing[:4]) if missing else "keep using precise technical terms") + ".",
    }
    scores = {"accuracy": accuracy, "technical": technical, "grammar": grammar,
              "communication": comm, "relevance": relevance, "overall": overall}
    return scores, feedback


def evaluate_answer(question, answer, category, difficulty="Medium"):
    """Returns (scores_dict, feedback_dict). Scores are floats 0-10 and always present."""
    if not (answer or "").strip():
        return _offline_evaluate(question, answer)
    prompt = (
        f"You are a strict but fair interviewer for a '{category}' role ({difficulty} level).\n"
        f"Question: {question}\nCandidate answer: {answer}\n\n"
        "Score the answer from 0 to 10 for: accuracy, technical, grammar, communication, relevance. "
        "Then give feedback. Return JSON exactly in this shape:\n"
        '{"accuracy":0,"technical":0,"grammar":0,"communication":0,"relevance":0,'
        '"mistakes":["..."],"explanation":"what was wrong and why","correct_answer":"a model answer",'
        '"better_way":"how to structure a better answer","tip":"one personalised improvement tip"}'
    )
    data = _ask_json(prompt)
    if isinstance(data, dict) and all(k in data for k in ("accuracy", "technical", "grammar", "communication", "relevance")):
        scores = {k: _clamp(data[k]) for k in ("accuracy", "technical", "grammar", "communication", "relevance")}
        scores["overall"] = _clamp(sum(scores.values()) / 5)
        mistakes = data.get("mistakes", [])
        if isinstance(mistakes, str):
            mistakes = [mistakes]
        feedback = {
            "mistakes": [str(m) for m in mistakes] or ["No major mistakes found."],
            "explanation": str(data.get("explanation", "")),
            "correct_answer": str(data.get("correct_answer", "")),
            "better_way": str(data.get("better_way", "")),
            "tip": str(data.get("tip", "")),
        }
        return scores, feedback
    return _offline_evaluate(question, answer)


# --------------------------------------------------------------- resume
def _offline_resume(text, role):
    wanted = ROLE_SKILLS.get(role, ROLE_SKILLS["Technical Interview"])
    low = (text or "").lower()
    found = [s for s in wanted if s in low]
    missing = [s for s in wanted if s not in low]
    sections = [s for s in ("education", "experience", "projects", "skills", "certification", "summary") if s in low]
    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text or ""))
    has_numbers = len(re.findall(r"\d+%|\d+\+|\$\d+|\b\d{2,}\b", text or "")) >= 3
    ats = 30 * len(found) / max(1, len(wanted)) + 5 * min(len(sections), 5) + (10 if has_email else 0) \
        + (10 if has_numbers else 0) + (10 if 150 <= len((text or "").split()) <= 900 else 0)
    ats = round(max(0, min(100, ats)), 1)
    suggestions = []
    if missing:
        suggestions.append("Add or learn these role keywords if you have them: " + ", ".join(missing[:6]) + ".")
    if not has_numbers:
        suggestions.append("Quantify achievements (e.g. 'improved accuracy by 12%').")
    if not has_email:
        suggestions.append("Add a professional email address in the header.")
    if len(sections) < 4:
        suggestions.append("Include clear sections: Summary, Skills, Projects, Education, Experience.")
    return {
        "ats_score": ats,
        "summary": f"Your resume matches {len(found)} of {len(wanted)} key skills for {role}.",
        "strengths": [f"Mentions {s}" for s in found[:6]] or ["Add more role-specific skills."],
        "gaps": missing[:8],
        "suggestions": suggestions or ["Looks solid. Tailor it to each job description."],
    }


def analyze_resume(text, role):
    """Returns dict: ats_score, summary, strengths, gaps, suggestions."""
    base = _offline_resume(text, role)
    prompt = (
        f"Review this resume for a '{role}' position.\nRESUME:\n{(text or '')[:6000]}\n\n"
        'Return JSON: {"ats_score": 0-100, "summary": "...", "strengths": ["..."], '
        '"gaps": ["..."], "suggestions": ["..."]}'
    )
    data = _ask_json(prompt)
    if isinstance(data, dict) and "ats_score" in data:
        try:
            return {
                "ats_score": round(max(0, min(100, float(data["ats_score"]))), 1),
                "summary": str(data.get("summary", base["summary"])),
                "strengths": [str(x) for x in data.get("strengths", [])] or base["strengths"],
                "gaps": [str(x) for x in data.get("gaps", [])],
                "suggestions": [str(x) for x in data.get("suggestions", [])] or base["suggestions"],
            }
        except (TypeError, ValueError):
            pass
    return base
