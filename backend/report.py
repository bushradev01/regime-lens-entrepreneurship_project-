# backend/report.py  -  builds the PDF and Word reports
import io
from datetime import datetime
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORD = {"CALM_MARKET": "Calm", "TRANSITIONAL_MARKET": "In-between", "VOLATILE_MARKET": "Turbulent"}
VERDICT = {"agrees": "Live prices agree with the AI", "conflicts": "Live prices disagree with the AI",
           "unavailable": "No live check was possible"}
DISCLAIMER = "For education only. Regime Lens explains market conditions and is not investment advice."


def sure(c):
    return "very sure" if c >= 0.7 else "fairly sure" if c >= 0.5 else "not very sure"


def content(out, ticker):
    r, t, f = out["regime"], out["technical"], out["final"]
    mood = WORD.get(r["regime_type"], "Unclassified")
    fits = "fits" if t["agrees_with_regime"] else "does not fit"
    src = "Based on live prices." if out["source"] == "live" else "Live prices were unavailable, so stored history was used."
    rows = [("Stock checked", ticker), ("Market mood tested (regime)", mood),
            ("How sure are we (confidence)", f"{f['confidence'] * 100:.0f}%, {sure(f['confidence'])}"),
            ("Normal daily swing for this mood", f"{(r['cluster_volatility'] or 0) * 100:.2f}%"),
            (f"Recent daily swing of {ticker} (volatility)", f"{t['current_volatility'] * 100:.2f}%"),
            ("Does today's market agree?", VERDICT[f["technical_validation"]])]
    agents = [tuple(x) for x in out["stories"]]
    return mood, rows, agents


def chart(out):
    s = out["series"]["vol"]
    if not s:
        return None
    ys = [float("nan") if p["v"] is None else p["v"] for p in s]
    fig, ax = plt.subplots(figsize=(7, 2.6))
    ax.axhspan(*out["band"], color="#00A884", alpha=0.15, label="Expected range for this mood")
    ax.plot(range(len(ys)), ys, color="#6D3DF2", lw=2, label="Daily price swing")
    k = max(1, len(s) // 5)
    ax.set_xticks(range(0, len(s), k))
    ax.set_xticklabels([s[i]["date"] for i in range(0, len(s), k)], fontsize=7)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.1f}%")
    ax.legend(fontsize=7, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=160)
    plt.close(fig)
    return buf.getvalue()


import re


def md_lines(text):
    for ln in text.splitlines():
        if not ln.strip() or re.match(r"^\s*\|?[-:| ]+\|?\s*$", ln):
            continue
        if ln.startswith("#"):
            yield "h", ln.lstrip("#").strip()
        elif re.match(r"^\s*([-*\u2022]|\d+\.)\s+", ln):
            yield "b", re.sub(r"^\s*([-*\u2022]|\d+\.)\s+", "", ln)
        else:
            yield "p", ln.strip().strip("|").replace("|", " - ")


def runs(s):
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\*.+?\*)", s):
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append((part[2:-2], True, False))
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append((part[1:-1], False, True))
        elif part:
            out.append((part, False, False))
    return out


def rich(s):
    return "".join(("<b>" if b else "") + ("<i>" if i else "") + escape(t) + ("</i>" if i else "") + ("</b>" if b else "")
                   for t, b, i in runs(s))


def make_pdf(out, ticker, ai_text=""):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image

    mood, rows, agents = content(out, ticker)
    ss = getSampleStyleSheet()
    body = ss["BodyText"]
    h = ParagraphStyle("h", parent=ss["Heading2"], textColor=colors.HexColor("#1B1340"), spaceBefore=14)
    P = lambda s, st=body: Paragraph(escape(s), st)
    el = [Paragraph("Regime Lens: Market Mood Report", ss["Title"]), P(datetime.now().strftime("%d %B %Y, %H:%M")),
          Paragraph("In simple words", h), P(out["plain"]), Paragraph("Key numbers", h)]
    tbl = Table([[P(a), P(b)] for a, b in rows], colWidths=[7 * cm, 10 * cm])
    tbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDD6F3")),
                             ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F6F3FF")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el.append(tbl)
    png = chart(out)
    if png:
        el += [Paragraph("Does the stock behave the way this mood predicts?", h), Image(io.BytesIO(png), width=16 * cm, height=5.9 * cm)]
    el.append(Paragraph("What each AI helper found", h))
    for n, x in agents:
        el += [Paragraph(f"<b>{escape(n)}</b>", body), P(x), Spacer(1, 4)]
    if ai_text:
        el.append(Paragraph("AI explanation", h))
        for k, x in md_lines(ai_text):
            st = {"h": ss["Heading3"], "b": ParagraphStyle("bl", parent=body, leftIndent=14, bulletIndent=2), "p": body}[k]
            el.append(Paragraph(rich(x), st, bulletText="\u2022" if k == "b" else None))
    el += [Spacer(1, 16), P(DISCLAIMER, ParagraphStyle("d", parent=body, fontSize=8, textColor=colors.grey))]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(el)
    return buf.getvalue()


def make_docx(out, ticker, ai_text=""):
    from docx import Document
    from docx.shared import Inches

    mood, rows, agents = content(out, ticker)
    d = Document()
    d.add_heading("Regime Lens: Market Mood Report", 0)
    d.add_paragraph(datetime.now().strftime("%d %B %Y, %H:%M"))
    d.add_heading("In simple words", 1)
    d.add_paragraph(out["plain"])
    d.add_heading("Key numbers", 1)
    t = d.add_table(rows=0, cols=2)
    t.style = "Light Grid Accent 1"
    for a, b in rows:
        c = t.add_row().cells
        c[0].text, c[1].text = a, b
    png = chart(out)
    if png:
        d.add_heading("Does the stock behave the way this mood predicts?", 1)
        d.add_picture(io.BytesIO(png), width=Inches(6.2))
    d.add_heading("What each AI helper found", 1)
    for n, x in agents:
        p = d.add_paragraph()
        p.add_run(n).bold = True
        p.add_run("\n" + x)
    if ai_text:
        d.add_heading("AI explanation", 1)
        for k, x in md_lines(ai_text):
            if k == "h":
                d.add_heading(x, 2)
                continue
            p = d.add_paragraph(style="List Bullet" if k == "b" else None)
            for tx, b, i in runs(x):
                run = p.add_run(tx)
                run.bold, run.italic = b, i
    d.add_paragraph(DISCLAIMER).italic = True
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()