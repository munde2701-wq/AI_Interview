"""History page: all past interviews, details and delete."""
import pandas as pd
import streamlit as st

import config
import database as db
import ui
from views import results


def render(user):
    ui.page_header("🕘 Interview History", "Review or delete your previous interviews")
    interviews = db.get_interviews(user["id"])
    if not interviews:
        st.info("Your completed interviews will appear here.")
        return
    df = pd.DataFrame(interviews)
    cats = st.multiselect("Filter by category", config.CATEGORIES)
    if cats:
        df = df[df["category"].isin(cats)]
    if df.empty:
        st.warning("No interviews match this filter.")
        return
    table = df[["id", "created_at", "category", "difficulty", "num_questions", "avg_score"]].rename(
        columns={"id": "ID", "created_at": "Date", "category": "Category", "difficulty": "Difficulty",
                 "num_questions": "Questions", "avg_score": "Score"})
    ui.show_table(table)

    ids = df["id"].tolist()
    chosen = st.selectbox("Open interview details", ids, format_func=lambda x: f"Interview #{x}")
    results.render_interview(user, chosen, "hist")

    with st.expander("🗑️ Delete this interview"):
        confirm = st.checkbox("Yes, permanently delete this interview", key=f"del_ok_{chosen}")
        if st.button("Delete", key=f"del_{chosen}") and confirm:
            db.delete_interview(chosen, user["id"])
            st.rerun()
