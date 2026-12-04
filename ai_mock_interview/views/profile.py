"""Profile page."""
import streamlit as st

import ui

import config
import database as db


def render(user):
    ui.page_header("👤 My Profile", "Keep your details and target role up to date")
    st.caption(f"Email: {user['email']}  |  Member since {user['created_at'][:10]}")
    role_idx = config.CATEGORIES.index(user["target_role"]) if user["target_role"] in config.CATEGORIES else 0
    exp_idx = config.EXPERIENCE_LEVELS.index(user["experience_level"]) \
        if user["experience_level"] in config.EXPERIENCE_LEVELS else 0
    with st.form("profile_form"):
        name = st.text_input("Full name", value=user["name"])
        education = st.text_input("Education", value=user["education"], placeholder="B.Sc. Data Science, XYZ College")
        skills = st.text_area("Skills (comma separated)", value=user["skills"], placeholder="Python, SQL, Pandas")
        c1, c2 = st.columns(2)
        exp = c1.selectbox("Experience level", config.EXPERIENCE_LEVELS, index=exp_idx)
        role = c2.selectbox("Target job role", config.CATEGORIES, index=role_idx)
        saved = st.form_submit_button("💾 Save profile")
    if saved:
        if len(name.strip()) < 2:
            st.error("Name must have at least 2 characters.")
        else:
            db.update_profile(user["id"], name.strip(), education.strip(), skills.strip(), exp, role)
            st.session_state["user"] = db.get_user(user["id"])
            st.success("Profile updated.")
            st.rerun()
