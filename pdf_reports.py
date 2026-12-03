
from io import BytesIO
from datetime import datetime

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)


def create_business_pdf(report_text, summary):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=22 * mm,
        bottomMargin=20 * mm,
        title="Tengesa AI Business Intelligence Report",
        author="Tengesa AI",
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="Brand",
        parent=styles["Title"],
        fontSize=23,
        leading=28,
        textColor=colors.HexColor("#087F5B"),
        alignment=TA_CENTER,
        spaceAfter=4,
    ))

    styles.add(ParagraphStyle(
        name="Subtitle",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#64748B"),
        alignment=TA_CENTER,
        spaceAfter=15,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#087F5B"),
        spaceBefore=12,
        spaceAfter=6,
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#263445"),
        spaceAfter=6,
    ))

    story = []

    # Branding
    story.append(Paragraph("TENGESA AI", styles["Brand"]))
    story.append(Paragraph(
        "BUSINESS INTELLIGENCE REPORT",
        styles["Subtitle"],
    ))

    story.append(HRFlowable(
        width="100%",
        thickness=1.5,
        color=colors.HexColor("#087F5B"),
    ))

    story.append(Spacer(1, 12))

    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}",
        styles["Normal"],
    ))

    story.append(Spacer(1, 12))

    # Financial summary
    story.append(Paragraph(
        "FINANCIAL OVERVIEW",
        styles["SectionHeading"],
    ))

    metrics = [
        ["BUSINESS METRIC", "AMOUNT (USD)"],
        ["Revenue", f"${float(summary.get('revenue', 0) or 0):,.2f}"],
        ["Gross Profit", f"${float(summary.get('gross_profit', 0) or 0):,.2f}"],
        ["Expenses", f"${float(summary.get('expenses', 0) or 0):,.2f}"],
        ["Net Profit", f"${float(summary.get('net_profit', 0) or 0):,.2f}"],
    ]

    table = Table(metrics, colWidths=[85 * mm, 65 * mm])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10251F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F5F9")),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#263445")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
    ]))

    story.append(table)
    story.append(Spacer(1, 15))

    # AI-generated report
    story.append(Paragraph(
        "CAIMEX AI BUSINESS ANALYSIS",
        styles["SectionHeading"],
    ))

    for line in (report_text or "").splitlines():

        line = line.strip()

        if not line:
            story.append(Spacer(1, 4))
            continue

        if line.startswith("#"):
            heading = line.lstrip("#").strip()
            story.append(Paragraph(
                escape(heading),
                styles["SectionHeading"],
            ))

        elif line.startswith(("-", "*")):
            bullet = line.lstrip("-* ").strip()
            story.append(Paragraph(
                "&#8226; " + escape(bullet),
                styles["ReportBody"],
            ))

        else:
            story.append(Paragraph(
                escape(line),
                styles["ReportBody"],
            ))

    story.append(Spacer(1, 15))

    story.append(HRFlowable(
        width="100%",
        thickness=0.7,
        color=colors.HexColor("#CBD5E1"),
    ))

    story.append(Spacer(1, 8))

    story.append(Paragraph(
        "Prepared by Tengesa AI | Intelligent Business Management",
        styles["Subtitle"],
    ))

    def add_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            20 * mm,
            12 * mm,
            "Tengesa AI - Confidential Business Report",
        )
        canvas.drawRightString(
            A4[0] - 20 * mm,
            12 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_footer,
        onLaterPages=add_footer,
    )

    buffer.seek(0)
    return buffer.getvalue()
