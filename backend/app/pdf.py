"""Monthly development report as a designed A4 PDF (ReportLab)."""
import datetime as dt
import io


def render_pdf(rep):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy, accent, line, muted = (colors.HexColor(c) for c in ("#1b2a4a", "#e8a33d", "#e3e7ef", "#6b7489"))
    tone = {"Good": ("#2e7d4f", "#e6f4ec"), "In progress": ("#b7791f", "#fdf3e2"), "Needs attention": ("#c0392b", "#fbe9e7")}
    W = 174 * mm

    def P(text, size=9.5, color="#1d2433", bold=False, align=0, leading=None):
        return Paragraph(text, ParagraphStyle("p", fontName="Helvetica-Bold" if bold else "Helvetica", fontSize=size,
                                              textColor=colors.HexColor(color), alignment=align, leading=leading or size * 1.35))

    def section(title):
        return [Spacer(1, 6 * mm), P(title.upper(), 8.5, "#6b7489", True), Spacer(1, 2 * mm)]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title="MBA360 Monthly Development Report", author="MBA360")
    s = rep["student"]
    month_label = dt.datetime.strptime(rep["month"], "%Y-%m").strftime("%B %Y")

    # Header band
    head = Table([[P("MBA360<font color='#e8a33d'>°</font>", 22, "#ffffff", True, leading=26),
                   P(f"MONTHLY DEVELOPMENT REPORT<br/><font size=13><b>{month_label}</b></font>", 8.5, "#cfd8ea", align=2, leading=16)],
                  [P(f"<b>{s['name']}</b> &nbsp;·&nbsp; {s['interest'] or '-'}" + (f" &nbsp;·&nbsp; Goal: {s['goal']}" if s.get("goal") else ""),
                     10, "#ffffff"), ""]], colWidths=[W * 0.55, W * 0.45])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), navy), ("SPAN", (0, 1), (1, 1)),
                              ("LEFTPADDING", (0, 0), (-1, -1), 14), ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                              ("TOPPADDING", (0, 0), (-1, 0), 14), ("BOTTOMPADDING", (0, 1), (-1, 1), 14),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, 1), 3, accent)]))
    story = [head]

    # Metric tiles
    m = rep["metrics"]
    ch = rep.get("readiness_change", 0)
    ch_txt = f"<font color='{'#2e7d4f' if ch > 0 else '#c0392b' if ch < 0 else '#6b7489'}'>{'+' if ch > 0 else ''}{ch} pts vs last month</font>"
    tiles = [(m["learning_activities"], "Learning activities"), (m["skills_developing"], "Skills developing"),
             (m["career_actions"], "Career actions"), (m["wellness_checkins"], "Well-being check-ins"),
             (f"{rep['career_readiness']}%", "Career readiness<br/>" + ch_txt)]
    t = Table([[P(f"{v:02d}" if isinstance(v, int) else v, 20, "#1b2a4a", True) for v, _ in tiles],
               [P(l, 8, "#6b7489") for _, l in tiles]], colWidths=[W / 5] * 5)
    t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 2.5, accent), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7f8fb")),
                           ("LINEAFTER", (0, 0), (-2, -1), 4, colors.white), ("TOPPADDING", (0, 0), (-1, 0), 8),
                           ("BOTTOMPADDING", (0, 1), (-1, 1), 8), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [Spacer(1, 5 * mm), t]

    # Status
    story += section("Status")
    data = []
    styles = [("LINEBELOW", (0, 0), (-1, -2), 0.5, line), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]
    for i, x in enumerate(rep["status"]):
        fg, bg = tone.get(x["status"], ("#333333", "#eeeeee"))
        data.append([P(x["label"], 10, bold=True), P(x["status"], 8.5, fg, True, align=1), P(x["detail"], 9, "#6b7489")])
        styles.append(("BACKGROUND", (1, i), (1, i), colors.HexColor(bg)))
    t = Table(data, colWidths=[46 * mm, 32 * mm, W - 78 * mm])
    t.setStyle(TableStyle(styles))
    story.append(t)

    # Strengths & gaps
    story += section("Strengths and gaps")
    strengths = "<br/>".join(f"• {x}" for x in rep["strengths"]) or "Not enough evidence yet"
    gaps = "<br/>".join(f"• {gp['skill']} <font color='#6b7489'>({gp['level']})</font>" for gp in rep["gaps"]) or "None"
    t = Table([[P("STRENGTHS", 8, "#2e7d4f", True), P("POTENTIAL GAPS", 8, "#c0392b", True)],
               [P(strengths, 9.5), P(gaps, 9.5)]], colWidths=[W / 2] * 2)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e6f4ec")),
                           ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#fbe9e7")),
                           ("LINEAFTER", (0, 0), (0, -1), 4, colors.white), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
    story.append(t)

    # Action plan
    story += section(f"{month_label} action plan")
    data = []
    for i, p in enumerate(rep["plan"], 1):
        state = P("DONE", 7.5, "#2e7d4f", True, align=1) if p["done"] else P("TO DO", 7.5, "#b7791f", True, align=1)
        data.append([P(str(i), 10, "#1b2a4a", True, align=1),
                     P(f"<b>{p['title']}</b><br/><font color='#6b7489' size=8.5>{p['reason'] or ''}</font>", 9.5),
                     P((p["category"] or "").upper(), 7.5, "#6b7489", True), state])
    if data:
        t = Table(data, colWidths=[10 * mm, W - 50 * mm, 22 * mm, 18 * mm])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -2), 0.5, line), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story.append(t)

    story += [Spacer(1, 10 * mm), P(rep["disclaimer"], 7.5, "#6b7489"),
              P(f"Generated {dt.date.today().strftime('%d %B %Y')} by MBA360° · Learn · Prepare · Thrive", 7.5, "#6b7489")]
    doc.build(story)
    buf.seek(0)
    return buf
