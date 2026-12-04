"""Resume upload and analysis page."""
import streamlit as st

import ui

import ai_engine
import config
import database as db
import resume_utils


def _show(analysis):
    st.metric("ATS Score", f"{analysis.get('ats_score', 0):.0f}/100")
    st.write(analysis.get("summary", ""))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**✅ Strengths**")
        for s in analysis.get("strengths", []):
            st.markdown(f"- {s}")
    with c2:
        st.markdown("**⚠️ Missing keywords / gaps**")
        for g in analysis.get("gaps", []) or ["None found"]:
            st.markdown(f"- {g}")
    st.markdown("**💡 Suggestions**")
    for s in analysis.get("suggestions", []):
        st.markdown(f"- {s}")


def render(user):
    ui.page_header("📄 Resume Analyzer", "Get an ATS-style score and improvement suggestions")
    st.caption("Upload a text-based PDF or TXT resume. Your file is analysed in memory and is not stored - only the result is saved.")
    file = st.file_uploader("Upload resume", type=["pdf", "txt"])
    default = config.CATEGORIES.index(user["target_role"]) if user["target_role"] in config.CATEGORIES else 0
    role = st.selectbox("Analyse for role", config.CATEGORIES, index=default)
    if file is not None and st.button("🔍 Analyse resume"):
        text, err = resume_utils.extract_text(file.name, file.getvalue())
        if err:
            st.error(err)
        else:
            with st.spinner("Analysing..."):
                analysis = ai_engine.analyze_resume(text, role)
            db.save_resume(user["id"], file.name, analysis["ats_score"], analysis)
            st.success("Analysis complete.")
            _show(analysis)

    history = db.get_resumes(user["id"])
    if history:
        st.subheader("Previous analyses")
        for r in history[:5]:
            with st.expander(f"{r['filename']} - ATS {r['ats_score']:.0f}/100 - {r['created_at']}"):
                _show(r["analysis"])
