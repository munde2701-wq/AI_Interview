"""AI Mock Interview System - main entry point.  Run with:  streamlit run app.py"""
import streamlit as st

import auth
import config
import database as db
import ui
from views import dashboard, history, interview, leaderboard, profile, resume, results

st.set_page_config(page_title="AI Mock Interview System", page_icon="🎯", layout="wide")
ui.inject_css()
db.init_db()

PAGES = {
    "Dashboard": (dashboard, "📊"), "Interview": (interview, "🎤"), "Results": (results, "🏆"),
    "History": (history, "🕘"), "Resume Analyzer": (resume, "📄"),
    "Leaderboard": (leaderboard, "🏅"), "Profile": (profile, "👤"),
}


def auth_screen():
    st.markdown("<div class='auth-hero'><h1>🎯 AI Mock Interview</h1>"
                "<p>Practise real interviews. Get AI feedback. Track your progress.</p></div>",
                unsafe_allow_html=True)
    _, centre, _ = st.columns([1, 2, 1])
    with centre:
        tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])
        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                go = st.form_submit_button("Login")
            if go:
                user, err = auth.login(email, password)
                if err:
                    st.error(err)
                else:
                    st.session_state["user"] = user
                    st.rerun()
        with tab_register:
            with st.form("register_form"):
                name = st.text_input("Full name")
                email_r = st.text_input("Email", key="reg_email")
                pw = st.text_input("Password (min 6 characters)", type="password", key="reg_pw")
                education = st.text_input("Education", placeholder="B.Sc. Data Science")
                skills = st.text_input("Skills (comma separated)", placeholder="Python, SQL, Pandas")
                c1, c2 = st.columns(2)
                exp = c1.selectbox("Experience level", config.EXPERIENCE_LEVELS)
                role = c2.selectbox("Target job role", config.CATEGORIES)
                reg = st.form_submit_button("Create account")
            if reg:
                user, err = auth.register(name, email_r, pw, education, skills, exp, role)
                if err:
                    st.error(err)
                else:
                    st.session_state["user"] = user
                    st.rerun()


def main():
    if "user" not in st.session_state:
        auth_screen()
        return

    user = st.session_state["user"]
    # Programmatic navigation (e.g. after finishing an interview) must happen BEFORE the radio is created.
    if "_goto" in st.session_state:
        st.session_state["nav_choice"] = st.session_state.pop("_goto")

    with st.sidebar:
        st.markdown("<div class='side-brand'>🎯 Mock Interview</div>", unsafe_allow_html=True)
        st.caption(f"Signed in as **{user['name']}**")
        page = st.radio("Navigate", list(PAGES.keys()), key="nav_choice",
                        format_func=lambda p: f"{PAGES[p][1]}  {p}")
        if "iv" in st.session_state:
            st.warning("An interview is in progress.")
        st.divider()
        if st.button("🚪 Logout"):
            st.session_state.clear()
            st.rerun()

    PAGES[page][0].render(user)


main()
