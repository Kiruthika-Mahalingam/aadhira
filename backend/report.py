"""
report.py
---------
Phase 5: Report Generator.

Builds a downloadable PDF summarizing a document analysis (Phase 2/3) and,
optionally, a law recommendation (Phase 4) into a single client-style
report: Executive Summary, Legal Issues, Risks, Applicable Laws,
Recommendations, Sources, Conclusion.
"""

import io
from datetime import datetime
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    ListFlowable,
    ListItem,
)

from analyzer import DocumentAnalysisResult
from law_recommender import LawRecommendation
from utils.logger import logger

_RISK_COLORS = {
    "High": colors.HexColor("#b91c1c"),
    "Medium": colors.HexColor("#b45309"),
    "Low": colors.HexColor("#15803d"),
    "None": colors.HexColor("#374151"),
}


class ReportGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.styles.add(
            ParagraphStyle(
                name="SectionHeading",
                parent=self.styles["Heading2"],
                textColor=colors.HexColor("#1e3a8a"),
                spaceAfter=8,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportBody",
                parent=self.styles["BodyText"],
                spaceAfter=6,
                leading=14,
            )
        )

    def generate(
        self,
        analysis: DocumentAnalysisResult,
        recommendation: Optional[LawRecommendation] = None,
        document_name: str = "Uploaded Document",
    ) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        )
        elements = []
        s = self.styles

        # --- Title ---
        elements.append(Paragraph("Digital Lawyer - Legal Analysis Report", s["Title"]))
        elements.append(
            Paragraph(
                f"Document: {document_name} &nbsp;|&nbsp; Generated: "
                f"{datetime.now().strftime('%d %b %Y, %H:%M')}",
                s["ReportBody"],
            )
        )
        elements.append(Spacer(1, 0.5 * cm))

        # --- Executive Summary ---
        elements.append(Paragraph("1. Executive Summary", s["SectionHeading"]))
        elements.append(Paragraph(analysis.overall_summary, s["ReportBody"]))
        elements.append(
            Paragraph(
                f"<b>Document type (detected):</b> {analysis.document_type_guess.title()}",
                s["ReportBody"],
            )
        )
        elements.append(Spacer(1, 0.3 * cm))

        # --- Risk Score ---
        elements.append(Paragraph("2. Overall Risk Assessment", s["SectionHeading"]))
        risk_color = _RISK_COLORS.get(analysis.risk_level, colors.black)
        elements.append(
            Paragraph(
                f"<b>Risk Score:</b> {analysis.risk_score} / 100 &nbsp;&nbsp; "
                f"<b>Risk Level:</b> <font color='{risk_color.hexval()}'>{analysis.risk_level}</font>",
                s["ReportBody"],
            )
        )
        elements.append(Spacer(1, 0.3 * cm))

        # --- Legal Issues / Clause Table ---
        elements.append(Paragraph("3. Clause-by-Clause Analysis", s["SectionHeading"]))
        table_data = [["#", "Summary", "Risk", "Penalty"]]
        for clause in analysis.clauses:
            table_data.append([
                str(clause.clause_number),
                Paragraph(clause.summary or "-", s["ReportBody"]),
                clause.risk_level,
                Paragraph(clause.penalty or "-", s["ReportBody"]),
            ])
        clause_table = Table(table_data, colWidths=[1.2 * cm, 8.5 * cm, 2.3 * cm, 4 * cm])
        clause_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
            ])
        )
        elements.append(clause_table)
        elements.append(Spacer(1, 0.3 * cm))

        # --- Missing Clauses ---
        if analysis.missing_clauses:
            elements.append(Paragraph("4. Missing / Expected Clauses", s["SectionHeading"]))
            elements.append(
                ListFlowable(
                    [ListItem(Paragraph(item.title(), s["ReportBody"])) for item in analysis.missing_clauses],
                    bulletType="bullet",
                )
            )
            elements.append(Spacer(1, 0.3 * cm))

        # --- Applicable Laws / Recommendations (Phase 4, optional) ---
        if recommendation:
            elements.append(Paragraph("5. Applicable Laws", s["SectionHeading"]))
            self._add_bullets(elements, recommendation.applicable_laws)

            elements.append(Paragraph("6. Recommended Next Steps", s["SectionHeading"]))
            self._add_bullets(elements, recommendation.recommended_next_steps)

            if recommendation.relevant_portals:
                elements.append(Paragraph("7. Relevant Portals / Authorities", s["SectionHeading"]))
                portal_lines = [
                    f"{p.get('name', '')}: {p.get('url_or_description', '')}"
                    for p in recommendation.relevant_portals
                ]
                self._add_bullets(elements, portal_lines)

        # --- Sources ---
        elements.append(Paragraph("Sources", s["SectionHeading"]))
        sources = recommendation.sources if recommendation else []
        self._add_bullets(elements, sources or ["Analysis based on uploaded document only."])

        # --- Conclusion ---
        elements.append(Paragraph("Conclusion", s["SectionHeading"]))
        elements.append(
            Paragraph(
                "This report was generated automatically by Digital Lawyer using "
                "Retrieval-Augmented Generation over a legal knowledge base. It is "
                "intended to help you understand your document and situation, and "
                "is not a substitute for advice from a licensed lawyer.",
                s["ReportBody"],
            )
        )

        doc.build(elements)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        logger.info("Generated PDF report (%d bytes)", len(pdf_bytes))
        return pdf_bytes

    def _add_bullets(self, elements: list, items: list[str]) -> None:
        if not items:
            elements.append(Paragraph("None identified.", self.styles["ReportBody"]))
            return
        elements.append(
            ListFlowable(
                [ListItem(Paragraph(str(item), self.styles["ReportBody"])) for item in items],
                bulletType="bullet",
            )
        )
        elements.append(Spacer(1, 0.3 * cm))
