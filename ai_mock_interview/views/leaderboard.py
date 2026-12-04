"""Leaderboard page."""
import pandas as pd
import streamlit as st

import database as db
import ui


def render(user):
    ui.page_header("🏅 Leaderboard", "See how you rank against other candidates")
    rows = db.get_leaderboard(20)
    if not rows:
        st.info("No completed interviews yet. Be the first on the board!")
        return
    df = pd.DataFrame(rows)
    df.insert(0, "Rank", range(1, len(df) + 1))
    mine_id = df["user_id"] == user["id"]
    df = df.drop(columns=["user_id"]).rename(columns={"name": "Name", "target_role": "Target Role", "interviews": "Interviews",
                            "avg_score": "Avg Score", "best_score": "Best Score"})
    ui.show_table(df)
    mine = df[mine_id]
    if not mine.empty:
        st.success(f"Your rank: **#{int(mine.iloc[0]['Rank'])}** with an average of {mine.iloc[0]['Avg Score']}/10")
