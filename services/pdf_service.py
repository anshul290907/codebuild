from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)


def generate_pdf_report(report: dict) -> bytes:

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="GeoPulse Environmental Intelligence Report",
        author="GeoPulse"
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="GeoPulseTitle",
        parent=styles["Title"],
        fontSize=24,
        textColor=colors.HexColor("#174B36"),
        alignment=1,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#176B45"),
        spaceBefore=15,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        spaceAfter=7
    ))

    story = []

    def add_section(title):
        story.append(
            Paragraph(escape(title), styles["SectionHeading"])
        )

    def add_text(value):
        if value is None:
            value = "Not available"

        story.append(
            Paragraph(
                escape(str(value)).replace("\n", "<br/>"),
                styles["ReportBody"]
            )
        )

    # HEADER
    story.append(
        Paragraph("GeoPulse", styles["GeoPulseTitle"])
    )

    story.append(
        Paragraph(
            "ENVIRONMENTAL INTELLIGENCE REPORT",
            ParagraphStyle(
                name="Subtitle",
                parent=styles["Normal"],
                alignment=1,
                fontSize=10,
                textColor=colors.grey
            )
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        HRFlowable(
            width="100%",
            color=colors.HexColor("#176B45")
        )
    )

    # 1. REPORT INFORMATION
    add_section("1. Report Information")

    report_data = [
        ["Report ID", report.get("report_id", "N/A")],
        ["Generated At", report.get("generated_at", "N/A")],
        ["Platform", report.get("platform", "GeoPulse")],
        ["Report Title", report.get("report_title", "N/A")]
    ]

    table = Table(
        report_data,
        colWidths=[42 * mm, 118 * mm]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1),
         colors.HexColor("#E8F1EB")),
        ("TEXTCOLOR", (0, 0), (0, -1),
         colors.HexColor("#174B36")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(table)

    # 2. IMAGE DETAILS
    image = report.get("image_details", {})

    add_section("2. Satellite Image Details")

    add_text(f"Filename: {image.get('filename', 'N/A')}")
    add_text(f"Format: {image.get('format', 'N/A')}")

    dimensions = image.get("dimensions", {})

    add_text(
        f"Dimensions: {dimensions.get('width', 'N/A')} x "
        f"{dimensions.get('height', 'N/A')} pixels"
    )

    # 3. AI ANALYSIS
    summary = report.get("executive_summary", {})

    add_section("3. AI Analysis")

    add_text(f"Status: {summary.get('status', 'N/A')}")
    add_text(summary.get("summary", "No AI interpretation available."))

    # 4. DETECTION FINDINGS
    detection = report.get("detection_findings", {})
    detection_results = detection.get("results", {})

    add_section("4. Detection Model Findings")

    add_text(f"Status: {detection.get('status', 'Pending')}")
    add_text(
        detection_results.get(
            "message",
            "Detection models are not connected yet."
        )
    )

    # 5. RELIABILITY AND LIMITATIONS
    reliability = report.get("reliability_and_limitations", {})

    add_section("5. Reliability and Limitations")

    add_text(
        f"Verified by detection model: "
        f"{reliability.get('verified_by_detection_model', False)}"
    )

    add_text(
        f"Human verification recommended: "
        f"{reliability.get('human_verification_recommended', True)}"
    )

    add_text(
        f"Limitations: "
        f"{reliability.get('limitations', 'Not available')}"
    )

    # 6. RECOMMENDATIONS
    recommendations = report.get("recommended_next_steps", [])

    add_section("6. Recommended Next Steps")

    if recommendations:
        for index, recommendation in enumerate(recommendations, 1):
            add_text(f"{index}. {recommendation}")
    else:
        add_text("No recommendations available.")

    # DISCLAIMER
    story.append(Spacer(1, 15))

    story.append(
        HRFlowable(width="100%", color=colors.lightgrey)
    )

    story.append(Spacer(1, 10))

    add_text(
        "DISCLAIMER: AI-generated interpretations are not independently "
        "verified environmental measurements. Pixel-level differences "
        "do not independently establish actual environmental changes. "
        "Expert verification is recommended."
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "Generated by GeoPulse | Feel the Pulse of Our Planet",
            ParagraphStyle(
                name="FooterText",
                parent=styles["Normal"],
                alignment=1,
                fontSize=8,
                textColor=colors.grey
            )
        )
    )

    document.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes