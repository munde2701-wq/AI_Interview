"""Results page: scores, feedback per question and PDF download."""
import streamlit as st

import charts
import database as db
import report
import ui


def render_interview(user, interview_id, key_prefix="res"):
    interview = db.get_interview(interview_id)
    if not interview or interview["user_id"] != user["id"]:
        st.error("Interview not found.")
        return
    answers = db.get_answers(interview_id)
    if not answers:
        st.info("This interview has no answers.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Category", interview["category"])
    c2.metric("Difficulty", interview["difficulty"])
    c3.metric("Overall Score", f"{interview['avg_score']:.1f}/10")
    c4.metric("Answers Evaluated", len(answers))

    n = len(answers)
    criteria = {
        "Accuracy": sum(a["accuracy"] for a in answers) / n,
        "Technical Knowledge": sum(a["technical"] for a in answers) / n,
        "Grammar": sum(a["grammar"] for a in answers) / n,
        "Communication": sum(a["communication"] for a in answers) / n,
        "Relevance": sum(a["relevance"] for a in answers) / n,
    }
    ui.show_chart(charts.criteria_radar({k: round(v, 2) for k, v in criteria.items()}),
                  f"{key_prefix}_radar_{interview_id}")

    try:
        pdf = report.build_pdf(user, interview, answers)
        st.download_button("📄 Download PDF Report", data=pdf,
                           file_name=f"interview_report_{interview_id}.pdf", mime="application/pdf",
                           key=f"{key_prefix}_pdf_{interview_id}")
    except Exception as exc:
        st.error(f"Could not generate the PDF: {exc}")

    st.subheader("Question-by-question review")
    for a in answers:
        tag = "Follow-up" if a["is_followup"] else f"Q{a['q_no']}"
        with st.expander(f"{ui.score_icon(a['overall'])} {tag}: {a['question']}  -  {a['overall']:.1f}/10"):
            st.markdown("**Your answer**")
            st.write(a["answer"] or "_(no answer)_")
            ui.render_feedback(a, a["feedback"])


def render(user):
    ui.page_header("🏆 Interview Results", "Detailed scores, feedback and your PDF report")
    interviews = db.get_interviews(user["id"])
    if not interviews:
        st.info("No completed interviews yet. Start one from the **Interview** page.")
        return
    ids = [i["id"] for i in interviews]
    last = st.session_state.get("last_interview_id")
    index = ids.index(last) if last in ids else 0
    info = {i["id"]: f"#{i['id']} - {i['category']} ({i['difficulty']}) - {i['avg_score']:.1f}/10 - {i['created_at']}"
            for i in interviews}
    chosen = st.selectbox("Select interview", ids, index=index, format_func=lambda x: info[x])
    render_interview(user, chosen, "res")
