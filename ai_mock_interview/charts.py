"""Plotly chart builders. Each function returns a Plotly figure."""
import plotly.graph_objects as go

PRIMARY = "#8B5CF6"
ACCENT = "#22D3EE"
TEXT = "#E5E7EB"
GRID = "#26305A"


def _style(fig, title, height=340):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16)), height=height,
        margin=dict(l=20, r=20, t=55, b=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TEXT),
    )
    return fig


def progress_line(labels, scores):
    fig = go.Figure(go.Scatter(x=labels, y=scores, mode="lines+markers",
                               line=dict(color=PRIMARY, width=3), marker=dict(size=9),
                               fill="tozeroy", fillcolor="rgba(139,92,246,0.15)"))
    fig.update_yaxes(range=[0, 10], title="Score / 10", gridcolor=GRID)
    fig.update_xaxes(title="Interview")
    return _style(fig, "Progress Over Time")


def category_bar(categories, scores):
    fig = go.Figure(go.Bar(x=categories, y=scores, marker_color=[PRIMARY, ACCENT] * 8,
                           text=[f"{s:.1f}" for s in scores], textposition="outside"))
    fig.update_yaxes(range=[0, 10.8], title="Avg score / 10", gridcolor=GRID)
    return _style(fig, "Subject-wise Performance")


def criteria_radar(criteria: dict, title="Skill Breakdown"):
    labels, values = list(criteria.keys()), list(criteria.values())
    fig = go.Figure(go.Scatterpolar(r=values + values[:1], theta=labels + labels[:1],
                                    fill="toself", line=dict(color=ACCENT),
                                    fillcolor="rgba(34,211,238,0.22)"))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(visible=True, range=[0, 10], gridcolor=GRID),
                                 angularaxis=dict(gridcolor=GRID)), showlegend=False)
    return _style(fig, title, height=360)
