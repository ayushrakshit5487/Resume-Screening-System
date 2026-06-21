"""PDF report generator using ReportLab.

Generates a downloadable screening report for a candidate.
"""

import io
import logging
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


def generate_pdf_report(
    candidate_name: str,
    ats_score: float,
    matched_skills: List[str],
    missing_skills: List[str],
    extra_skills: List[str],
    recommended_roles: List[Dict],
    job_title: str = "Job Position",
) -> bytes:
    """Generate a professional PDF screening report.

    Args:
        candidate_name: Name of the candidate.
        ats_score: ATS match score (0.0 – 1.0).
        matched_skills: Skills present in both resume and JD.
        missing_skills: Skills in JD but not in resume.
        extra_skills: Skills in resume but not in JD.
        recommended_roles: List of recommended job role dicts.
        job_title: Title of the job being applied for.

    Returns:
        PDF content as bytes.
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
    except ImportError:
        logger.error("reportlab not installed. Run: pip install reportlab")
        return b""

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=20, textColor=colors.HexColor("#1a1a2e"), spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "Heading", parent=styles["Heading2"],
        fontSize=13, textColor=colors.HexColor("#16213e"), spaceBefore=12, spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=10, leading=14,
    )
    score_style = ParagraphStyle(
        "Score", parent=styles["Normal"],
        fontSize=28, textColor=colors.HexColor("#e94560"),
        alignment=TA_CENTER, spaceBefore=4, spaceAfter=4,
    )

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    story.append(Paragraph("AI-Powered Resume Screening Report", title_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#e94560")))
    story.append(Spacer(1, 0.3 * cm))

    # ── Candidate info ────────────────────────────────────────────────────────
    info_data = [
        ["Candidate:", candidate_name],
        ["Applied For:", job_title],
        ["Report Date:", datetime.now().strftime("%B %d, %Y")],
    ]
    info_table = Table(info_data, colWidths=[4 * cm, 12 * cm])
    info_table.setStyle(TableStyle([
        ("FONTNAME",  (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE",  (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#16213e")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.4 * cm))

    # ── ATS Score ─────────────────────────────────────────────────────────────
    story.append(Paragraph("ATS Match Score", heading_style))
    score_pct = int(ats_score * 100)
    color_hex = "#27ae60" if score_pct >= 70 else "#f39c12" if score_pct >= 40 else "#e74c3c"
    score_para = ParagraphStyle(
        "ScorePct", parent=styles["Normal"],
        fontSize=32, textColor=colors.HexColor(color_hex),
        alignment=TA_CENTER,
    )
    story.append(Paragraph(f"{score_pct}%", score_para))

    verdict = "Strong Match ✓" if score_pct >= 70 else "Moderate Match" if score_pct >= 40 else "Weak Match"
    story.append(Paragraph(f"<b>Verdict:</b> {verdict}", body_style))
    story.append(Spacer(1, 0.3 * cm))

    # ── Skill Analysis ────────────────────────────────────────────────────────
    story.append(Paragraph("Skill Analysis", heading_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))

    def skill_section(title, skills, color_hex):
        if skills:
            story.append(Spacer(1, 0.2 * cm))
            story.append(Paragraph(f"<b>{title} ({len(skills)})</b>", body_style))
            story.append(Paragraph(
                ", ".join(s.title() for s in skills[:30]),
                ParagraphStyle("skills", parent=styles["Normal"],
                               fontSize=9, textColor=colors.HexColor(color_hex), leading=13)
            ))

    skill_section("✅ Matched Skills", matched_skills, "#27ae60")
    skill_section("❌ Missing Skills (Gap)", missing_skills, "#e74c3c")
    skill_section("➕ Additional Skills", extra_skills, "#2980b9")
    story.append(Spacer(1, 0.3 * cm))

    # ── Recommended Roles ─────────────────────────────────────────────────────
    if recommended_roles:
        story.append(Paragraph("Recommended Job Roles", heading_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 0.2 * cm))

        role_data = [["#", "Role", "Match %", "Key Missing Skills"]]
        for i, r in enumerate(recommended_roles[:5], 1):
            missing_str = ", ".join(r["missing_skills"][:4])
            if len(r["missing_skills"]) > 4:
                missing_str += "…"
            role_data.append([
                str(i), r["role"], f"{r['match_pct']}%", missing_str or "—"
            ])

        role_table = Table(role_data, colWidths=[1 * cm, 5.5 * cm, 2.5 * cm, 7 * cm])
        role_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, 0), colors.HexColor("#16213e")),
            ("TEXTCOLOR",     (0, 0), (-1, 0), colors.white),
            ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 9),
            ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ]))
        story.append(role_table)

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.5 * cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cccccc")))
    story.append(Paragraph(
        "Generated by AI-Powered Resume Screening System · Confidential",
        ParagraphStyle("footer", parent=styles["Normal"],
                       fontSize=8, textColor=colors.grey, alignment=TA_CENTER)
    ))

    doc.build(story)
    return buffer.getvalue()
