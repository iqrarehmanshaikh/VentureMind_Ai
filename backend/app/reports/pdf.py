"""PDF export rendering for completed venture reports."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

NAVY = colors.HexColor("#102A43")
WHITE = colors.white


def _text(value) -> str:
    if value is None or value == "":
        return "Not provided yet."
    if isinstance(value, bool):
        return "Yes" if value else "No"
    # ReportLab's built-in Helvetica fonts don't include several Unicode dash
    # glyphs. Replace typographic punctuation before writing Paragraphs so
    # the PDF viewer doesn't render missing glyphs as black squares.
    text = str(value).translate(str.maketrans({
        "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
        "\u2014": "-", "\u2212": "-", "\u2022": "-", "\u00b7": "|",
        "\u00a0": " ", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"',
    }))
    return escape(text).replace("\n", "<br/>")


def _sentences(value) -> list[str]:
    if isinstance(value, list):
        return [str(x) for x in value if x not in (None, "")]
    if value in (None, ""):
        return []
    return [str(value)]


def _render_simple_report(startup_name: str, report: dict) -> bytes:
    """Render the concise, currency-aware agent summaries shown in the UI."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=.7*inch, leftMargin=.7*inch,
                            topMargin=.65*inch, bottomMargin=.65*inch, title=f"{startup_name} Startup Report")
    base = getSampleStyleSheet()
    title = ParagraphStyle("SimpleTitle", parent=base["Title"], textColor=NAVY, fontSize=21,
                           leading=26, alignment=TA_LEFT, spaceAfter=8)
    heading = ParagraphStyle("SimpleHeading", parent=base["Heading2"], textColor=NAVY,
                             fontSize=13, leading=16, spaceBefore=10, spaceAfter=5, keepWithNext=True)
    body = ParagraphStyle("SimpleBody", parent=base["BodyText"], textColor=NAVY, fontSize=9.5,
                          leading=13.5, spaceAfter=5)
    small = ParagraphStyle("SimpleNote", parent=body, fontSize=8, leading=11)
    currency = report.get("currency", "PKR")
    story = [Paragraph("VENTUREMIND AI | STARTUP REPORT", heading), Paragraph(_text(startup_name), title),
             Paragraph(f"<b>Recommendation: {_text(report.get('feasibility_decision', 'REVISE'))}</b>", body),
             Paragraph(_text(report.get("executive_summary", "Review the findings below.")), body)]
    for agent in report.get("agent_summaries", []):
        story.append(Paragraph(_text(agent.get("name", "Agent findings")), heading))
        for item in agent.get("items", []):
            story.append(Paragraph(f"<b>{_text(item.get('label', 'Finding'))}:</b> {_text(item.get('text', 'No finding available.'))}", body))
        if agent.get("name") == "Financial Analyst":
            story.append(Paragraph(f"Estimates are rough planning figures in {_text(currency)}. Confirm them with local suppliers.", small))
    sources = report.get("market_research", {}).get("sources", [])
    if sources:
        story.append(Paragraph("Research sources", heading))
        for source in sources[:5]:
            if isinstance(source, dict):
                story.append(Paragraph(f"{_text(source.get('title') or source.get('url'))}<br/>{_text(source.get('url', ''))}", small))

    def footer(canvas, page):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(.7*inch, .4*inch, "VentureMind AI")
        canvas.drawRightString(letter[0]-.7*inch, .4*inch, f"Page {page.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buf.seek(0)
    return buf.getvalue()


def render_report_pdf(startup_name: str, report: dict, analysis_id: int) -> bytes:
    if report.get("agent_summaries"):
        return _render_simple_report(startup_name, report)
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=0.68*inch, leftMargin=0.68*inch,
                            topMargin=0.68*inch, bottomMargin=0.68*inch, title=f"{startup_name} Venture Report")
    base = getSampleStyleSheet()
    title = ParagraphStyle("VMTitle", parent=base["Title"], textColor=NAVY, fontName="Helvetica-Bold", fontSize=22, leading=27, alignment=TA_LEFT, spaceAfter=8)
    heading = ParagraphStyle("VMHeading", parent=base["Heading2"], textColor=NAVY, fontName="Helvetica-Bold", fontSize=14, leading=18, spaceBefore=14, spaceAfter=6, keepWithNext=True)
    sub = ParagraphStyle("VMSub", parent=base["Heading3"], textColor=NAVY, fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=9, spaceAfter=4, keepWithNext=True)
    body = ParagraphStyle("VMBody", parent=base["BodyText"], textColor=NAVY, fontName="Helvetica", fontSize=9.5, leading=14, spaceAfter=7)
    small = ParagraphStyle("VMSmall", parent=body, fontSize=8.5, leading=12)
    story = [Paragraph("VENTUREMIND AI · STARTUP REPORT", sub), Paragraph(_text(startup_name), title),
             Paragraph(f"Recommendation: <b>{_text(report.get('feasibility_decision', 'REVISE'))}</b>", body),
             Paragraph("Executive summary", heading), Paragraph(_text(report.get("executive_summary")), body)]

    def section(title_text, section):
        story.append(Paragraph(_text(title_text), heading))
        for key, value in section.items():
            if key in {"sources", "scenarios"}:
                continue
            label = key.replace("_", " ").title()
            if isinstance(value, dict):
                story.append(Paragraph(_text(label), sub))
                for nested, detail in value.items():
                    story.append(Paragraph(f"<b>{_text(nested.replace('_', ' ').title())}:</b> {_text('; '.join(map(str, detail)) if isinstance(detail, list) else detail)}", body))
            elif isinstance(value, list):
                if value:
                    story.append(Paragraph(_text(label), sub))
                    for item in value:
                        if isinstance(item, dict):
                            title_value = item.get("name") or item.get("title") or "Finding"
                            desc = "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in item.items() if k not in ("name", "title"))
                            story.append(Paragraph(f"<b>{_text(title_value)}.</b> {_text(desc)}", body))
                        else:
                            story.append(Paragraph(_text(item), body))
            else:
                story.append(Paragraph(f"<b>{_text(label)}:</b> {_text(value)}", body))
        sources = section.get("sources", [])
        if sources:
            story.append(Paragraph("Research sources", sub))
            for source in sources:
                if isinstance(source, dict):
                    story.append(Paragraph(f"<b>{_text(source.get('title') or source.get('url'))}</b><br/>{_text(source.get('url', ''))}<br/>{_text(source.get('snippet', ''))}", small))
        competitors = section.get("competitors", [])
        if competitors:
            story.append(Paragraph("Competitor comparison", sub))
            rows = [[Paragraph("Name", small), Paragraph("What the evidence says", small), Paragraph("Price", small)]]
            for competitor in competitors:
                if isinstance(competitor, dict):
                    rows.append([Paragraph(_text(competitor.get("name", "Unknown")), small), Paragraph(_text(competitor.get("summary", "No summary provided.")), small), Paragraph(_text(competitor.get("pricing", "Not found")), small)])
            table = Table(rows, colWidths=[1.35*inch, 4.15*inch, 1.1*inch], repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), WHITE), ("TEXTCOLOR", (0,0), (-1,-1), NAVY),
                                       ("TEXTCOLOR", (0,0), (-1,0), WHITE), ("BACKGROUND", (0,0), (-1,0), NAVY),
                                       ("GRID", (0,0), (-1,-1), .4, NAVY), ("VALIGN", (0,0), (-1,-1), "TOP"),
                                       ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
                                       ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
            story.extend([table, Spacer(1, 8)])
        scenarios = section.get("scenarios", [])
        if scenarios:
            story.append(Paragraph("Pricing scenarios", sub))
            rows = [["Scenario", "Price", "Variable cost", "Break-even units"]]
            rows += [[str(x.get("name", "Scenario")), str(x.get("price", "—")), str(x.get("variable_cost", "—")), str(x.get("break_even_units", "—"))] for x in scenarios if isinstance(x, dict)]
            table = Table(rows, colWidths=[1.75*inch, 1.3*inch, 1.6*inch, 1.95*inch], repeatRows=1)
            table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), NAVY), ("TEXTCOLOR", (0,0), (-1,0), WHITE),
                                       ("TEXTCOLOR", (0,1), (-1,-1), NAVY), ("GRID", (0,0), (-1,-1), .4, NAVY),
                                       ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("PADDING", (0,0), (-1,-1), 6)]))
            story.extend([table, Spacer(1, 8)])

    sections = report.get("report_sections", {})
    for key, label in (("idea", "Idea analysis"), ("market", "Market and competitors"), ("customers", "Customer insights"), ("financials", "Financial analysis"), ("strategy", "SWOT, risks, and recommendation")):
        if sections.get(key):
            section(label, sections[key])
    if not sections:
        for label, key in (("Market research", "market_research"), ("Customer intelligence", "customer_analysis"), ("Financial analysis", "financial_analysis"), ("Strategy and roadmap", "strategy")):
            if report.get(key):
                section(label, report[key])
    story.append(Paragraph("Glossary", heading))
    for term, meaning in report.get("glossary", {}).items():
        story.append(Paragraph(f"<b>{_text(term)}:</b> {_text(meaning)}", body))
    story.append(Paragraph("Limitations and assumptions", heading))
    for item in report.get("limitations", []) + report.get("assumptions", []):
        story.append(Paragraph(_text(item), small))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(0.68*inch, 0.4*inch, "VentureMind AI · Evidence and assumptions should be validated")
        canvas.drawRightString(letter[0] - 0.68*inch, 0.4*inch, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buf.seek(0)
    return buf.getvalue()
