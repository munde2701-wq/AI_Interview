"""PDF performance report built with ReportLab."""
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PRIMARY = colors.HexColor("#4F46E5")


def _p(text, style):
    return Paragraph(escape(str(text or "")).replace("\n", "<br/>"), style)


def build_pdf(user: dict, interview: dict, answers: list) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title="AI Mock Interview Report")
    ss = getSampleStyleSheet()
    title = ParagraphStyle("t", parent=ss["Title"], textColor=PRIMARY, fontSize=22)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=PRIMARY)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("s", parent=body, textColor=colors.HexColor("#475569"))

    story = [Paragraph("AI Mock Interview - Performance Report", title), Spacer(1, 6)]
    info = [
        ["Candidate", user.get("name", "")], ["Email", user.get("email", "")],
        ["Category", interview.get("category", "")], ["Difficulty", interview.get("difficulty", "")],
        ["Date", interview.get("created_at", "")],
        ["Overall Score", f"{interview.get('avg_score', 0):.1f} / 10"],
    ]
    t = Table(info, colWidths=[4 * cm, 12 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 10), ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [t, Spacer(1, 12)]

    main = [a for a in answers if not a.get("is_followup")] or answers
    n = max(1, len(answers))
    avg = lambda k: sum(a.get(k, 0) for a in answers) / n
    story.append(Paragraph("Score Summary (out of 10)", h2))
    rows = [["Accuracy", "Technical", "Grammar", "Communication", "Relevance"],
            [f"{avg('accuracy'):.1f}", f"{avg('technical'):.1f}", f"{avg('grammar'):.1f}",
             f"{avg('communication'):.1f}", f"{avg('relevance'):.1f}"]]
    st = Table(rows, colWidths=[3.4 * cm] * 5)
    st.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 10), ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [st, Spacer(1, 12), Paragraph("Question-by-Question Feedback", h2)]

    for i, a in enumerate(answers, 1):
        fb = a.get("feedback", {}) or {}
        label = "Follow-up" if a.get("is_followup") else f"Q{a.get('q_no', i)}"
        story.append(_p(f"{label}: {a.get('question', '')}", ParagraphStyle("q", parent=body, fontName="Helvetica-Bold")))
        story.append(_p(f"Your answer: {a.get('answer') or '(no answer)'}", body))
        story.append(_p(f"Score: {a.get('overall', 0):.1f}/10  |  Accuracy {a.get('accuracy', 0):.1f}, "
                        f"Technical {a.get('technical', 0):.1f}, Grammar {a.get('grammar', 0):.1f}, "
                        f"Communication {a.get('communication', 0):.1f}, Relevance {a.get('relevance', 0):.1f}", small))
        if fb.get("mistakes"):
            story.append(_p("Mistakes: " + " ".join(fb["mistakes"]), body))
        for key, name in (("explanation", "What was wrong"), ("correct_answer", "Model answer"),
                          ("better_way", "Better way to answer"), ("tip", "Improvement tip")):
            if fb.get(key):
                story.append(_p(f"{name}: {fb[key]}", body))
        story.append(Spacer(1, 10))

    doc.build(story)
    return buf.getvalue()
