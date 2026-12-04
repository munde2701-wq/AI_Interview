"""Interview page: setup -> question/answer -> instant feedback -> finish."""
import time

import streamlit as st
import streamlit.components.v1 as components

import ai_engine
import config
import database as db
import speech
import ui

TIMER_HTML = """
<div style="font-family:sans-serif;padding:8px 16px;border-radius:12px;background:#1E2547;
color:#A5B4FC;font-weight:700;display:inline-block;font-size:18px;" id="t"></div>
<script>
let r = __REMAINING__;
const el = document.getElementById('t');
function tick(){
  if (r > 0) {
    const m = String(Math.floor(r/60)).padStart(2,'0'), s = String(r%60).padStart(2,'0');
    el.textContent = '\\u23F1\\uFE0F Time left: ' + m + ':' + s;
    r--; setTimeout(tick, 1000);
  } else { el.textContent = '\\u23F0 Time is up - finish your answer!'; el.style.color = '#F87171'; }
}
tick();
</script>
"""


def render(user):
    ui.page_header("🎤 Mock Interview", "Pick a role, answer AI-generated questions and get instant feedback")
    iv = st.session_state.get("iv")
    if iv is None:
        _setup(user)
    else:
        _run(user, iv)


# ---------------------------------------------------------------- setup
def _setup(user):
    provider = ai_engine.active_provider()
    if provider == "Offline":
        st.info("Running in **offline mode** (built-in question bank + rule-based scoring). "
                "Add a Gemini or OpenAI key in your `.env` file for AI-generated questions and deeper feedback.")
    else:
        st.success(f"AI engine: **{provider}**")

    default_idx = config.CATEGORIES.index(user["target_role"]) if user["target_role"] in config.CATEGORIES else 0
    with st.form("setup_form"):
        c1, c2 = st.columns(2)
        category = c1.selectbox("Interview category", config.CATEGORIES, index=default_idx)
        difficulty = c2.selectbox("Difficulty", config.DIFFICULTIES, index=1)
        n = c1.slider("Number of questions", 3, 10, 5)
        seconds = c2.slider("Time per question (seconds)", 30, 300, 120, step=15)
        followups = c1.checkbox("Enable AI follow-up questions", value=True)
        voice = c2.checkbox("Enable voice answers (speech-to-text)", value=False)
        start = st.form_submit_button("🚀 Start Interview")

    if start:
        with st.spinner("Generating your questions..."):
            asked = db.get_asked_questions(user["id"])
            questions = ai_engine.generate_questions(category, difficulty, n, asked, user)
        interview_id = db.create_interview(user["id"], category, difficulty, len(questions))
        st.session_state["iv"] = {
            "id": interview_id, "category": category, "difficulty": difficulty,
            "questions": questions, "idx": 0, "stage": "answer", "seconds": seconds,
            "followups": followups, "voice": voice, "q_start": time.time(),
            "eval": None, "followup_q": None, "answered": 0,
        }
        st.rerun()


# ------------------------------------------------------------- running
def _run(user, iv):
    total, idx = len(iv["questions"]), iv["idx"]
    st.progress(idx / total if iv["stage"] == "answer" else (idx + 1) / total)
    st.markdown(
        f"<span class='badge'>{iv['category']}</span><span class='badge'>{iv['difficulty']}</span> "
        f"Question **{idx + 1}** of **{total}**", unsafe_allow_html=True)
    question = iv["questions"][idx]
    ui.question_card(question)

    if iv["stage"] == "answer":
        _answer_stage(iv, question, idx)
    else:
        _feedback_stage(user, iv, idx, total)

    st.divider()
    if st.button("🛑 End interview early", key=f"end_{iv['id']}_{idx}"):
        if iv["answered"] > 0:
            _finish(iv)
        else:
            db.delete_interview(iv["id"], user["id"])
            st.session_state.pop("iv", None)
            st.rerun()


def _answer_stage(iv, question, idx):
    key = f"ans_{iv['id']}_{idx}"
    remaining = max(0, iv["seconds"] - int(time.time() - iv["q_start"]))
    components.html(TIMER_HTML.replace("__REMAINING__", str(remaining)), height=60)

    if iv["voice"]:
        with st.expander("🎙️ Record or upload your spoken answer", expanded=True):
            if hasattr(st, "audio_input"):
                audio = st.audio_input("Record your answer", key=f"aud_{iv['id']}_{idx}")
            else:
                audio = st.file_uploader("Upload a WAV recording", type=["wav", "flac", "aiff"],
                                         key=f"aud_{iv['id']}_{idx}")
            if audio is not None and st.button("📝 Convert speech to text", key=f"stt_{iv['id']}_{idx}"):
                with st.spinner("Transcribing..."):
                    text, err = speech.transcribe_audio(audio.getvalue())
                if err:
                    st.error(err)
                else:
                    st.session_state[key] = text  # set BEFORE the text area below is created
                    st.success("Transcribed. You can edit the text below before submitting.")

    answer = st.text_area("Your answer", key=key, height=200,
                          placeholder="Type your answer here. Tip: definition -> example -> trade-off.")
    if st.button("✅ Submit answer", key=f"submit_{iv['id']}_{idx}"):
        taken = int(time.time() - iv["q_start"])
        with st.spinner("AI is evaluating your answer..."):
            scores, fb = ai_engine.evaluate_answer(question, answer, iv["category"], iv["difficulty"])
            db.save_answer(iv["id"], idx + 1, question, answer.strip(), False, scores, fb, taken)
            follow = ai_engine.generate_followup(question, answer, iv["category"], iv["difficulty"]) \
                if iv["followups"] else None
        iv.update(stage="feedback", eval={"scores": scores, "feedback": fb, "time": taken},
                  followup_q=follow, answered=iv["answered"] + 1)
        st.rerun()


def _feedback_stage(user, iv, idx, total):
    ev = iv["eval"]
    st.subheader("📝 Your Feedback")
    if ev["time"] > iv["seconds"]:
        st.warning(f"You took {ev['time']}s - the limit was {iv['seconds']}s. Practise answering faster.")
    ui.render_feedback(ev["scores"], ev["feedback"])

    fkey = f"fup_{iv['id']}_{idx}"
    if iv["followup_q"]:
        st.divider()
        st.markdown("#### 💬 AI Follow-up Question")
        st.info(iv["followup_q"])
        st.text_area("Your follow-up answer (optional)", key=fkey, height=120)

    is_last = idx == total - 1
    if st.button("🏁 Finish interview" if is_last else "Next question ➡️", key=f"next_{iv['id']}_{idx}"):
        fa = (st.session_state.get(fkey) or "").strip() if iv["followup_q"] else ""
        if fa:
            with st.spinner("Evaluating your follow-up answer..."):
                s, f = ai_engine.evaluate_answer(iv["followup_q"], fa, iv["category"], iv["difficulty"])
                db.save_answer(iv["id"], idx + 1, iv["followup_q"], fa, True, s, f, 0)
        if is_last:
            _finish(iv)
        else:
            iv.update(idx=idx + 1, stage="answer", eval=None, followup_q=None, q_start=time.time())
            st.rerun()


def _finish(iv):
    db.finish_interview(iv["id"])
    st.session_state["last_interview_id"] = iv["id"]
    st.session_state.pop("iv", None)
    st.session_state["_goto"] = "Results"
    st.rerun()
