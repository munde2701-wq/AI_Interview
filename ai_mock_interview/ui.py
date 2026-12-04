"""Small Streamlit helpers shared by all pages."""
import streamlit as st

import config

CSS = """
<style>
:root{--accent:#8B5CF6;--accent2:#22D3EE;--card:#151C3A;--border:#26305A;--muted:#94A3B8;}
.stApp{background:
  radial-gradient(1100px 560px at 8% -10%, rgba(139,92,246,.20), transparent 60%),
  radial-gradient(900px 500px at 100% 0%, rgba(34,211,238,.12), transparent 55%), #0B1020;}
.block-container{padding-top:2rem;max-width:1200px;}
#MainMenu, footer{visibility:hidden;}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#10163A 0%,#0B1020 100%);
  border-right:1px solid var(--border);}
[data-testid="stMetric"]{background:var(--card);border:1px solid var(--border);border-radius:16px;
  padding:16px 18px;box-shadow:0 6px 24px rgba(0,0,0,.25);}
[data-testid="stMetricLabel"]{color:var(--muted);}
[data-testid="stExpander"]{background:var(--card);border:1px solid var(--border);border-radius:14px;}
[data-testid="stForm"]{background:rgba(21,28,58,.6);border:1px solid var(--border);border-radius:16px;}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{
  background:linear-gradient(90deg,#8B5CF6,#6366F1);color:#fff;border:0;border-radius:12px;
  font-weight:600;padding:.55rem 1.3rem;transition:all .15s ease;}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{
  filter:brightness(1.12);transform:translateY(-1px);color:#fff;}
.stTabs [data-baseweb="tab"]{font-weight:600;}
.page-header{padding:22px 28px;border-radius:18px;margin-bottom:20px;border:1px solid var(--border);
  background:linear-gradient(120deg,rgba(139,92,246,.35),rgba(34,211,238,.16));}
.page-header h1{margin:0;padding:0;font-size:1.9rem;}
.page-header p{margin:6px 0 0;color:#CBD5E1;}
.badge{display:inline-block;padding:4px 14px;border-radius:999px;margin-right:6px;font-size:.8rem;
  font-weight:600;background:linear-gradient(90deg,#8B5CF6,#22D3EE);color:#0B1020;}
.question-card{background:var(--card);border:1px solid var(--border);border-left:5px solid #8B5CF6;
  border-radius:14px;padding:18px 24px;font-size:1.25rem;font-weight:600;margin:12px 0 18px;}
.auth-hero{text-align:center;padding:10px 0 22px;}
.auth-hero h1{font-size:2.6rem;margin-bottom:4px;background:linear-gradient(90deg,#A78BFA,#22D3EE);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.auth-hero p{color:var(--muted);font-size:1.05rem;}
.side-brand{font-size:1.4rem;font-weight:800;background:linear-gradient(90deg,#A78BFA,#22D3EE);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;}
</style>
"""


def page_header(title: str, subtitle: str = ""):
    st.markdown(f"<div class='page-header'><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)


def question_card(text: str):
    import html
    st.markdown(f"<div class='question-card'>{html.escape(text)}</div>", unsafe_allow_html=True)


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def score_icon(score: float) -> str:
    return "🟢" if score >= 7 else "🟡" if score >= 5 else "🔴"


def show_table(df):
    """st.dataframe across Streamlit versions (the 'stretch' option name changed over time)."""
    for kwargs in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            st.dataframe(df, hide_index=True, **kwargs)
            return
        except Exception:
            continue


def show_chart(fig, key):
    for kwargs in ({"width": "stretch"}, {"use_container_width": True}, {}):
        try:
            st.plotly_chart(fig, key=key, **kwargs)
            return
        except Exception:
            continue


def render_feedback(scores: dict, fb: dict):
    cols = st.columns(6)
    names = [("Accuracy", "accuracy"), ("Technical", "technical"), ("Grammar", "grammar"),
             ("Communication", "communication"), ("Relevance", "relevance"), ("Overall", "overall")]
    for col, (label, key) in zip(cols, names):
        col.metric(label, f"{scores.get(key, 0):.1f}/10")
    mistakes = fb.get("mistakes") or []
    if mistakes:
        st.markdown("**❌ Mistakes found**")
        for m in mistakes:
            st.markdown(f"- {m}")
    for key, title, icon in (("explanation", "What was wrong", "🔍"),
                             ("correct_answer", "Model answer", "✅"),
                             ("better_way", "A better way to answer", "💡"),
                             ("tip", "Personalised improvement tip", "🎯")):
        if fb.get(key):
            st.markdown(f"**{icon} {title}**")
            st.write(fb[key])
