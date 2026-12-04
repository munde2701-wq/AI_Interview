"""Dashboard page: totals, averages, weak areas, charts and previous results."""
import pandas as pd
import streamlit as st

import charts
import database as db
import ui


def render(user):
    ui.page_header("📊 Performance Dashboard", "Your scores, strengths and weak areas at a glance")
    interviews = db.get_interviews(user["id"])
    if not interviews:
        st.info("You have not completed any interview yet. Open the **Interview** page to start your first one!")
        return

    df = pd.DataFrame(interviews)
    df["created_at"] = pd.to_datetime(df["created_at"])
    df = df.sort_values("created_at").reset_index(drop=True)
    by_cat = df.groupby("category")["avg_score"].mean().round(2).sort_values()
    criteria = db.get_criteria_averages(user["id"])
    weakest_criterion = min(criteria, key=criteria.get) if criteria else "-"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Interviews", len(df))
    c2.metric("Average Score", f"{df['avg_score'].mean():.1f}/10")
    c3.metric("Highest Score", f"{df['avg_score'].max():.1f}/10")
    c4.metric("Weakest Skill", weakest_criterion)

    st.subheader("⚠️ Weak Areas")
    weak = [f"**{c}** - average {s:.1f}/10" for c, s in by_cat.items() if s < 6]
    weak += [f"Skill: **{k}** - average {v:.1f}/10" for k, v in criteria.items() if v < 6]
    if weak:
        for w in weak:
            st.warning(w)
    else:
        st.success("No weak areas found - all your averages are 6/10 or above. Try a harder difficulty!")

    left, right = st.columns(2)
    with left:
        labels = [f"#{i + 1}" for i in range(len(df))]
        ui.show_chart(charts.progress_line(labels, df["avg_score"].round(2).tolist()), "dash_progress")
    with right:
        cat_sorted = by_cat.sort_values(ascending=False)
        ui.show_chart(charts.category_bar(cat_sorted.index.tolist(), cat_sorted.tolist()), "dash_category")
    if criteria:
        ui.show_chart(charts.criteria_radar(criteria), "dash_radar")

    st.subheader("🕘 Previous Interview Results")
    table = df.sort_values("created_at", ascending=False)[
        ["id", "created_at", "category", "difficulty", "num_questions", "avg_score"]
    ].rename(columns={"id": "ID", "created_at": "Date", "category": "Category", "difficulty": "Difficulty",
                      "num_questions": "Questions", "avg_score": "Score"})
    table["Date"] = table["Date"].dt.strftime("%Y-%m-%d %H:%M")
    ui.show_table(table.head(10))
