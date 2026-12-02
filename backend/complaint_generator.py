# # """
# # complaint_generator.py
# # -----------------------
# # Drafts a formal, ready-to-file complaint letter from the details a user
# # gives during a chat session (plus whatever the chatbot already knows from
# # the conversation), and can render that draft as a downloadable PDF.

# # Flow:
# #   1. POST /api/draft-complaint  -> ComplaintGenerator.draft() -> JSON preview
# #      the frontend can show and let the user edit.
# #   2. POST /api/generate-complaint-pdf -> ComplaintGenerator.render_pdf()
# #      -> downloadable PDF of the (possibly user-edited) draft.

# # Kept separate from report.py: report.py summarises an *analysis* of a
# # document the user uploaded; this module produces an *outgoing* document
# # (a complaint) the user can submit to an authority, addressed to whichever
# # authority best fits the situation (police, Internal Complaints Committee,
# # Labour Commissioner, cyber-crime cell, etc).
# # """

# # import io
# # import json
# # import re
# # from dataclasses import dataclass, field
# # from datetime import datetime
# # from typing import List, Optional

# # from reportlab.lib import colors
# # from reportlab.lib.pagesizes import A4
# # from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
# # from reportlab.lib.units import cm
# # from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem

# # from chatbot import GeminiClient
# # from utils.logger import logger

# # _DRAFT_PROMPT_TEMPLATE = """A woman in India needs help drafting a formal complaint.

# # INCIDENT TYPE (as described by the user, may be approximate): {incident_type}
# # LOCATION: {location}
# # ADDITIONAL DETAILS PROVIDED IN THE FORM: {additional_details}

# # RELEVANT CONVERSATION SO FAR (for context only - do not repeat it verbatim,
# # use it to understand what happened):
# # {conversation_context}

# # Based on the above, draft a formal complaint. Respond with STRICT JSON only,
# # no markdown fences, no commentary, matching exactly this schema:
# # {{
# #   "subject": "one-line subject for the complaint letter",
# #   "authority_name": "the specific authority/office this should be addressed to
# #       (e.g. 'Station House Officer, [Local] Police Station', 'Internal
# #       Complaints Committee (ICC)', 'Office of the Labour Commissioner',
# #       'Cyber Crime Cell')",
# #   "authority_contact": "how to reach/file with that authority - portal name,
# #       helpline, or 'file in person at the nearest [X]' - be generic/accurate,
# #       do not invent a fake URL or phone number if unsure, and prefer
# #       well-known official portals such as cybercrime.gov.in or the National
# #       Commission for Women (ncw.nic.in) where genuinely relevant",
# #   "body": "the full body text of the complaint letter, written in formal,
# #       factual, first-person language, starting with 'Respected Sir/Madam,'
# #       and covering: who is complaining, what happened (date/place if known),
# #       who is involved, and what action is being requested. Leave clearly
# #       marked placeholders like [DATE OF INCIDENT] or [YOUR ADDRESS] for any
# #       specific fact that was not actually provided - never invent facts.",
# #   "enclosures": ["suggested supporting document 1", "..."],
# #   "applicable_provisions": ["law/section this may fall under, if reasonably
# #       confident - keep this list short and mark uncertain ones as
# #       'possibly relevant, verify with a lawyer'"]
# # }}
# # """


# # @dataclass
# # class ComplaintDraft:
# #     incident_type: str
# #     location: str
# #     subject: str = ""
# #     authority_name: str = ""
# #     authority_contact: str = ""
# #     body: str = ""
# #     enclosures: List[str] = field(default_factory=list)
# #     applicable_provisions: List[str] = field(default_factory=list)
# #     generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


# # class ComplaintGenerator:
# #     def __init__(self):
# #         self.gemini = GeminiClient()

# #     @staticmethod
# #     def _parse_json_response(raw: str) -> dict:
# #         cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
# #         try:
# #             return json.loads(cleaned)
# #         except json.JSONDecodeError:
# #             logger.warning("Failed to parse complaint draft JSON, returning minimal fallback")
# #             return {
# #                 "subject": "Formal Complaint",
# #                 "authority_name": "[Appropriate local authority - please confirm]",
# #                 "authority_contact": "",
# #                 "body": raw[:2000],
# #                 "enclosures": [],
# #                 "applicable_provisions": [],
# #             }

# #     def draft(
# #         self,
# #         incident_type: str,
# #         location: str,
# #         additional_details: Optional[dict] = None,
# #         conversation_context: str = "",
# #     ) -> ComplaintDraft:
# #         prompt = _DRAFT_PROMPT_TEMPLATE.format(
# #             incident_type=incident_type or "not specified",
# #             location=location or "not specified",
# #             additional_details=json.dumps(additional_details or {}, ensure_ascii=False),
# #             conversation_context=conversation_context or "(no prior conversation)",
# #         )
# #         raw = self.gemini.generate(
# #             prompt,
# #             system_instruction=(
# #                 "You are a careful legal drafting assistant. You only use facts "
# #                 "you were actually given; you never invent names, dates, or "
# #                 "section numbers you are not reasonably confident about."
# #             ),
# #         )
# #         parsed = self._parse_json_response(raw)

# #         return ComplaintDraft(
# #             incident_type=incident_type,
# #             location=location,
# #             subject=parsed.get("subject", "Formal Complaint"),
# #             authority_name=parsed.get("authority_name", ""),
# #             authority_contact=parsed.get("authority_contact", ""),
# #             body=parsed.get("body", ""),
# #             enclosures=parsed.get("enclosures", []),
# #             applicable_provisions=parsed.get("applicable_provisions", []),
# #         )

# #     def render_pdf(self, draft: ComplaintDraft, complainant_name: str = "Complainant") -> bytes:
# #         buffer = io.BytesIO()
# #         doc = SimpleDocTemplate(
# #             buffer, pagesize=A4,
# #             leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.5 * cm, bottomMargin=2.5 * cm,
# #         )
# #         styles = getSampleStyleSheet()
# #         styles.add(ParagraphStyle(
# #             name="ComplaintHeading",
# #             parent=styles["Heading2"],
# #             textColor=colors.HexColor("#1e3a8a"),
# #             spaceAfter=8,
# #         ))
# #         styles.add(ParagraphStyle(
# #             name="ComplaintBody",
# #             parent=styles["BodyText"],
# #             spaceAfter=8,
# #             leading=15,
# #         ))

# #         elements = [
# #             Paragraph("Formal Complaint", styles["Title"]),
# #             Paragraph(
# #                 f"Generated via Digital Lawyer &nbsp;|&nbsp; "
# #                 f"{datetime.now().strftime('%d %b %Y, %H:%M')}",
# #                 styles["ComplaintBody"],
# #             ),
# #             Spacer(1, 0.4 * cm),
# #             Paragraph(f"<b>To:</b> {draft.authority_name or '[Appropriate authority]'}", styles["ComplaintBody"]),
# #         ]
# #         if draft.authority_contact:
# #             elements.append(Paragraph(f"<b>Contact / Portal:</b> {draft.authority_contact}", styles["ComplaintBody"]))
# #         elements.append(Paragraph(f"<b>Subject:</b> {draft.subject}", styles["ComplaintBody"]))
# #         elements.append(Spacer(1, 0.4 * cm))

# #         elements.append(Paragraph("Complaint", styles["ComplaintHeading"]))
# #         for para in draft.body.split("\n\n"):
# #             if para.strip():
# #                 elements.append(Paragraph(para.strip(), styles["ComplaintBody"]))

# #         elements.append(Paragraph(
# #             f"Complainant: {complainant_name}", styles["ComplaintBody"]
# #         ))

# #         if draft.enclosures:
# #             elements.append(Paragraph("Enclosures", styles["ComplaintHeading"]))
# #             elements.append(ListFlowable(
# #                 [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.enclosures],
# #                 bulletType="bullet",
# #             ))

# #         if draft.applicable_provisions:
# #             elements.append(Paragraph("Possibly Applicable Provisions", styles["ComplaintHeading"]))
# #             elements.append(ListFlowable(
# #                 [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.applicable_provisions],
# #                 bulletType="bullet",
# #             ))
# #             elements.append(Paragraph(
# #                 "These are suggested starting points only - please verify with a "
# #                 "lawyer or the receiving authority before relying on them.",
# #                 styles["ComplaintBody"],
# #             ))

# #         doc.build(elements)
# #         pdf_bytes = buffer.getvalue()
# #         buffer.close()
# #         logger.info("Generated complaint PDF (%d bytes)", len(pdf_bytes))
# #         return pdf_bytes





# """
# complaint_generator.py
# -----------------------
# Drafts a formal, ready-to-file complaint letter from the details a user
# gives during a chat session (plus whatever the chatbot already knows from
# the conversation), and can render that draft as a downloadable PDF.

# Flow:
#   1. POST /api/draft-complaint  -> ComplaintGenerator.draft() -> JSON preview
#      the frontend can show and let the user edit.
#   2. POST /api/generate-complaint-pdf -> ComplaintGenerator.render_pdf()
#      -> downloadable PDF of the (possibly user-edited) draft.

# Kept separate from report.py: report.py summarises an *analysis* of a
# document the user uploaded; this module produces an *outgoing* document
# (a complaint) the user can submit to an authority, addressed to whichever
# authority best fits the situation (police, Internal Complaints Committee,
# Labour Commissioner, cyber-crime cell, etc).
# """

# import io
# import json
# import re
# from dataclasses import dataclass, field
# from datetime import datetime
# from typing import List, Optional

# from reportlab.lib import colors
# from reportlab.lib.pagesizes import A4
# from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
# from reportlab.lib.units import cm
# from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem

# from chatbot import GeminiClient, _REFERENCE_PORTALS, _infer_topic
# from utils.logger import logger

# _DRAFT_PROMPT_TEMPLATE = """A woman in India needs help drafting a formal complaint.

# INCIDENT TYPE (as described by the user, may be approximate): {incident_type}
# LOCATION: {location}
# ADDITIONAL DETAILS PROVIDED IN THE FORM: {additional_details}

# RELEVANT CONVERSATION SO FAR (for context only - do not repeat it verbatim,
# use it to understand what happened):
# {conversation_context}

# REFERENCE PORTALS (verified, real - use one of these for authority_contact
# if it matches the incident type; never invent a URL, portal name, or
# helpline number that is not in this list or in the conversation):
# {reference_portals}

# Based on the above, draft a formal complaint. Respond with STRICT JSON only,
# no markdown fences, no commentary, matching exactly this schema:
# {{
#   "subject": "one-line subject for the complaint letter",
#   "authority_name": "the specific authority/office this should be addressed to
#       (e.g. 'Station House Officer, [Local] Police Station', 'Internal
#       Complaints Committee (ICC)', 'Office of the Labour Commissioner',
#       'Cyber Crime Cell')",
#   "authority_contact": "how to reach/file with that authority. Use the exact
#       name/URL/helpline from REFERENCE PORTALS above if one matches this
#       incident type. If none matches, say 'file in person at the nearest
#       [X]' instead of guessing a URL or phone number - never invent one",
#   "body": "the full body text of the complaint letter, written in formal,
#       factual, first-person language, starting with 'Respected Sir/Madam,'
#       and covering: who is complaining, what happened (date/place if known),
#       who is involved, and what action is being requested. Leave clearly
#       marked placeholders like [DATE OF INCIDENT] or [YOUR ADDRESS] for any
#       specific fact that was not actually provided - never invent facts.",
#   "enclosures": ["suggested supporting document 1", "..."],
#   "applicable_provisions": ["law/section this may fall under, if reasonably
#       confident - keep this list short and mark uncertain ones as
#       'possibly relevant, verify with a lawyer'"]
# }}
# """


# @dataclass
# class ComplaintDraft:
#     incident_type: str
#     location: str
#     subject: str = ""
#     authority_name: str = ""
#     authority_contact: str = ""
#     body: str = ""
#     enclosures: List[str] = field(default_factory=list)
#     applicable_provisions: List[str] = field(default_factory=list)
#     generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


# class ComplaintGenerator:
#     def __init__(self):
#         self.gemini = GeminiClient()

#     @staticmethod
#     def _parse_json_response(raw: str) -> dict:
#         cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
#         try:
#             return json.loads(cleaned)
#         except json.JSONDecodeError:
#             logger.warning("Failed to parse complaint draft JSON, returning minimal fallback")
#             return {
#                 "subject": "Formal Complaint",
#                 "authority_name": "[Appropriate local authority - please confirm]",
#                 "authority_contact": "",
#                 "body": raw[:2000],
#                 "enclosures": [],
#                 "applicable_provisions": [],
#             }

#     def draft(
#         self,
#         incident_type: str,
#         location: str,
#         additional_details: Optional[dict] = None,
#         conversation_context: str = "",
#     ) -> ComplaintDraft:
#         if not incident_type or not incident_type.strip():
#             # Fall back to whatever topic the chat history establishes,
#             # rather than asking Gemini to guess from nothing.
#             incident_type = _infer_topic(conversation_context) or "not specified"

#         prompt = _DRAFT_PROMPT_TEMPLATE.format(
#             incident_type=incident_type,
#             location=location or "not specified",
#             additional_details=json.dumps(additional_details or {}, ensure_ascii=False),
#             conversation_context=conversation_context or "(no prior conversation)",
#             reference_portals=_REFERENCE_PORTALS,
#         )
#         raw = self.gemini.generate(
#             prompt,
#             system_instruction=(
#                 "You are a careful legal drafting assistant. You only use facts "
#                 "you were actually given; you never invent names, dates, or "
#                 "section numbers you are not reasonably confident about."
#             ),
#         )
#         parsed = self._parse_json_response(raw)

#         return ComplaintDraft(
#             incident_type=incident_type,
#             location=location,
#             subject=parsed.get("subject", "Formal Complaint"),
#             authority_name=parsed.get("authority_name", ""),
#             authority_contact=parsed.get("authority_contact", ""),
#             body=parsed.get("body", ""),
#             enclosures=parsed.get("enclosures", []),
#             applicable_provisions=parsed.get("applicable_provisions", []),
#         )

#     def render_pdf(self, draft: ComplaintDraft, complainant_name: str = "Complainant") -> bytes:
#         buffer = io.BytesIO()
#         doc = SimpleDocTemplate(
#             buffer, pagesize=A4,
#             leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.5 * cm, bottomMargin=2.5 * cm,
#         )
#         styles = getSampleStyleSheet()
#         styles.add(ParagraphStyle(
#             name="ComplaintHeading",
#             parent=styles["Heading2"],
#             textColor=colors.HexColor("#1e3a8a"),
#             spaceAfter=8,
#         ))
#         styles.add(ParagraphStyle(
#             name="ComplaintBody",
#             parent=styles["BodyText"],
#             spaceAfter=8,
#             leading=15,
#         ))

#         elements = [
#             Paragraph("Formal Complaint", styles["Title"]),
#             Paragraph(
#                 f"Generated via Digital Lawyer &nbsp;|&nbsp; "
#                 f"{datetime.now().strftime('%d %b %Y, %H:%M')}",
#                 styles["ComplaintBody"],
#             ),
#             Spacer(1, 0.4 * cm),
#             Paragraph(f"<b>To:</b> {draft.authority_name or '[Appropriate authority]'}", styles["ComplaintBody"]),
#         ]
#         if draft.authority_contact:
#             elements.append(Paragraph(f"<b>Contact / Portal:</b> {draft.authority_contact}", styles["ComplaintBody"]))
#         elements.append(Paragraph(f"<b>Subject:</b> {draft.subject}", styles["ComplaintBody"]))
#         elements.append(Spacer(1, 0.4 * cm))

#         elements.append(Paragraph("Complaint", styles["ComplaintHeading"]))
#         for para in draft.body.split("\n\n"):
#             if para.strip():
#                 elements.append(Paragraph(para.strip(), styles["ComplaintBody"]))

#         elements.append(Paragraph(
#             f"Complainant: {complainant_name}", styles["ComplaintBody"]
#         ))

#         if draft.enclosures:
#             elements.append(Paragraph("Enclosures", styles["ComplaintHeading"]))
#             elements.append(ListFlowable(
#                 [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.enclosures],
#                 bulletType="bullet",
#             ))

#         if draft.applicable_provisions:
#             elements.append(Paragraph("Possibly Applicable Provisions", styles["ComplaintHeading"]))
#             elements.append(ListFlowable(
#                 [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.applicable_provisions],
#                 bulletType="bullet",
#             ))
#             elements.append(Paragraph(
#                 "These are suggested starting points only - please verify with a "
#                 "lawyer or the receiving authority before relying on them.",
#                 styles["ComplaintBody"],
#             ))

#         doc.build(elements)
#         pdf_bytes = buffer.getvalue()
#         buffer.close()
#         logger.info("Generated complaint PDF (%d bytes)", len(pdf_bytes))
#         return pdf_bytes




"""
complaint_generator.py
-----------------------
Drafts a formal, ready-to-file complaint letter from the details a user
gives during a chat session (plus whatever the chatbot already knows from
the conversation), and can render that draft as a downloadable PDF.

Flow:
  1. POST /api/draft-complaint  -> ComplaintGenerator.draft() -> JSON preview
     the frontend can show and let the user edit.
  2. POST /api/generate-complaint-pdf -> ComplaintGenerator.render_pdf()
     -> downloadable PDF of the (possibly user-edited) draft.

Kept separate from report.py: report.py summarises an *analysis* of a
document the user uploaded; this module produces an *outgoing* document
(a complaint) the user can submit to an authority, addressed to whichever
authority best fits the situation (police, Internal Complaints Committee,
Labour Commissioner, cyber-crime cell, etc).
"""

import io
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem

from chatbot import GeminiClient, _REFERENCE_PORTALS, _infer_topic
from utils.logger import logger

_DRAFT_PROMPT_TEMPLATE = """A woman in India needs help drafting a formal complaint.

INCIDENT TYPE (as described by the user, may be approximate): {incident_type}
LOCATION: {location}
ADDITIONAL DETAILS PROVIDED IN THE FORM: {additional_details}

RELEVANT CONVERSATION SO FAR (for context only - do not repeat it verbatim,
use it to understand what happened):
{conversation_context}

REFERENCE PORTALS (verified, real - use one of these for authority_contact
if it matches the incident type; never invent a URL, portal name, or
helpline number that is not in this list or in the conversation):
{reference_portals}

Based on the above, draft a formal complaint. Respond with STRICT JSON only,
no markdown fences, no commentary, matching exactly this schema:
{{
  "subject": "one-line subject for the complaint letter",
  "authority_name": "the specific authority/office this should be addressed to
      (e.g. 'Station House Officer, [Local] Police Station', 'Internal
      Complaints Committee (ICC)', 'Office of the Labour Commissioner',
      'Cyber Crime Cell')",
  "authority_contact": "how to reach/file with that authority. Use the exact
      name/URL/helpline from REFERENCE PORTALS above if one matches this
      incident type. If none matches, say 'file in person at the nearest
      [X]' instead of guessing a URL or phone number - never invent one",
  "body": "the full body text of the complaint letter, written in formal,
      factual, first-person language, starting with 'Respected Sir/Madam,'
      and covering: who is complaining, what happened (date/place if known),
      who is involved, and what action is being requested. Leave clearly
      marked placeholders like [DATE OF INCIDENT] or [YOUR ADDRESS] for any
      specific fact that was not actually provided - never invent facts.",
  "enclosures": ["suggested supporting document 1", "..."],
  "applicable_provisions": ["law/section this may fall under, if reasonably
      confident - keep this list short and mark uncertain ones as
      'possibly relevant, verify with a lawyer'"]
}}
"""


@dataclass
class ComplaintDraft:
    incident_type: str
    location: str
    subject: str = ""
    authority_name: str = ""
    authority_contact: str = ""
    body: str = ""
    enclosures: List[str] = field(default_factory=list)
    applicable_provisions: List[str] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


class ComplaintGenerator:
    def __init__(self):
        self.gemini = GeminiClient()

    @staticmethod
    def _parse_json_response(raw: str) -> dict:
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse complaint draft JSON, returning minimal fallback")
            return {
                "subject": "Formal Complaint",
                "authority_name": "[Appropriate local authority - please confirm]",
                "authority_contact": "",
                "body": raw[:2000],
                "enclosures": [],
                "applicable_provisions": [],
            }

    def draft(
        self,
        incident_type: str,
        location: str,
        additional_details: Optional[dict] = None,
        conversation_context: str = "",
    ) -> ComplaintDraft:
        if not incident_type or not incident_type.strip():
            # Fall back to whatever topic the chat history establishes,
            # rather than asking Gemini to guess from nothing.
            incident_type = _infer_topic(conversation_context) or "not specified"

        prompt = _DRAFT_PROMPT_TEMPLATE.format(
            incident_type=incident_type,
            location=location or "not specified",
            additional_details=json.dumps(additional_details or {}, ensure_ascii=False),
            conversation_context=conversation_context or "(no prior conversation)",
            reference_portals=_REFERENCE_PORTALS,
        )
        try:
            raw = self.gemini.generate(
                prompt,
                system_instruction=(
                    "You are a careful legal drafting assistant. You only use facts "
                    "you were actually given; you never invent names, dates, or "
                    "section numbers you are not reasonably confident about."
                ),
            )
            parsed = self._parse_json_response(raw)
        except Exception as exc:
            logger.warning(f"Gemini generation failed for complaint draft: {exc}")
            parsed = {
                "subject": f"Formal Complaint regarding {incident_type}",
                "authority_name": "Concerned Authority",
                "authority_contact": "Local Police / Legal Cell",
                "body": (
                    f"Respected Sir/Madam,\n\nI am submitting this formal complaint regarding an incident of {incident_type} "
                    f"at {location or 'the specified location'}.\n\nPlease register this complaint and take appropriate legal action."
                ),
                "enclosures": ["Incident Details", "Supporting Evidence"],
                "applicable_provisions": ["Indian Penal Code / Bharatiya Nyaya Sanhita"],
            }

        return ComplaintDraft(
            incident_type=incident_type,
            location=location,
            subject=parsed.get("subject", "Formal Complaint"),
            authority_name=parsed.get("authority_name", ""),
            authority_contact=parsed.get("authority_contact", ""),
            body=parsed.get("body", ""),
            enclosures=parsed.get("enclosures", []),
            applicable_provisions=parsed.get("applicable_provisions", []),
        )

    def render_pdf(self, draft: ComplaintDraft, complainant_name: str = "Complainant") -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.5 * cm, bottomMargin=2.5 * cm,
        )
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name="ComplaintHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#1e3a8a"),
            spaceAfter=8,
        ))
        styles.add(ParagraphStyle(
            name="ComplaintBody",
            parent=styles["BodyText"],
            spaceAfter=8,
            leading=15,
        ))

        elements = [
            Paragraph("Formal Complaint", styles["Title"]),
            Paragraph(
                f"Generated via Digital Lawyer &nbsp;|&nbsp; "
                f"{datetime.now().strftime('%d %b %Y, %H:%M')}",
                styles["ComplaintBody"],
            ),
            Spacer(1, 0.4 * cm),
            Paragraph(f"<b>To:</b> {draft.authority_name or '[Appropriate authority]'}", styles["ComplaintBody"]),
        ]
        if draft.authority_contact:
            elements.append(Paragraph(f"<b>Contact / Portal:</b> {draft.authority_contact}", styles["ComplaintBody"]))
        elements.append(Paragraph(f"<b>Subject:</b> {draft.subject}", styles["ComplaintBody"]))
        elements.append(Spacer(1, 0.4 * cm))

        elements.append(Paragraph("Complaint", styles["ComplaintHeading"]))
        for para in draft.body.split("\n\n"):
            if para.strip():
                elements.append(Paragraph(para.strip(), styles["ComplaintBody"]))

        elements.append(Paragraph(
            f"Complainant: {complainant_name}", styles["ComplaintBody"]
        ))

        if draft.enclosures:
            elements.append(Paragraph("Enclosures", styles["ComplaintHeading"]))
            elements.append(ListFlowable(
                [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.enclosures],
                bulletType="bullet",
            ))

        if draft.applicable_provisions:
            elements.append(Paragraph("Possibly Applicable Provisions", styles["ComplaintHeading"]))
            elements.append(ListFlowable(
                [ListItem(Paragraph(item, styles["ComplaintBody"])) for item in draft.applicable_provisions],
                bulletType="bullet",
            ))
            elements.append(Paragraph(
                "These are suggested starting points only - please verify with a "
                "lawyer or the receiving authority before relying on them.",
                styles["ComplaintBody"],
            ))

        doc.build(elements)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        logger.info("Generated complaint PDF (%d bytes)", len(pdf_bytes))
        return pdf_bytes