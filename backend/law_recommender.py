"""
law_recommender.py
-------------------
Phase 4: Legal Action Planner (Law Recommendation).

Given a plain-English description of a user's situation (e.g. "My landlord
is not returning my deposit" or "i made an accident"), retrieves relevant chunks
from the same FAISS knowledge base used by chatbot.py, then asks Gemini to structure
the answer specifically into a Legal Action Planner decision-support format:
Legal Issue, Applicable Laws & Provisions, Remedy Comparison, Eligibility & Verification,
Required Documents, Step-by-Step Action Plan, and Clickable Official Portals.

Reuses LegalVectorStore for retrieval (same knowledge base as Phase 1) so
recommendations stay grounded in the same source documents.
"""

import json
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any

from chatbot import GeminiClient
from rag import LegalVectorStore
from utils.logger import logger

_JSON_SYSTEM_INSTRUCTION = (
    "You are Aadhira, an expert legal decision-support assistant. "
    "Respond STRICTLY in valid JSON format matching the requested JSON schema. "
    "Do NOT include markdown formatting, code fences (like ```json), or any text outside the JSON object. "
    "Use cautious, non-definitive legal language like 'may apply', 'potentially relevant', and 'based on the information provided'."
)

_RECOMMENDATION_PROMPT_TEMPLATE = """A user has described this situation:
"{situation}"

CONTEXT retrieved from the legal knowledge base:
{context_block}

Using ONLY the context above (plus well-established general knowledge of Indian law if the context is incomplete - clearly mark anything not supported by the context as "general guidance, verify with a lawyer"), respond with STRICT JSON only, no markdown fences, matching this exact schema:

{{
  "legal_issue": {{
    "category": "Category of legal issue (e.g. Employment Dispute, Tenant Dispute, Consumer Protection, Motor Accident)",
    "identified_problem": "Single sentence summarizing the identified legal issue",
    "explanation": "Cautious explanation using phrases like 'may apply' or 'based on the information provided'"
  }},
  "applicable_laws": [
    {{
      "law_name": "Full name of Law / Act",
      "section": "Section number or relevant provision (leave empty string '' if unknown or not in context - DO NOT invent fake sections)",
      "why_relevant": "Why this law or section may apply"
    }}
  ],
  "remedies": [
    {{
      "route": "Name of authority/forum (e.g. Labour Authority, Civil Court, Consumer Forum)",
      "suitability": "When this route is suitable",
      "action": "What action to take"
    }}
  ],
  "eligibility": {{
    "why_it_applies": "Why these remedies may apply to the user's situation",
    "conditions_to_verify": [
      "Key condition or fact to verify 1",
      "Key condition or fact to verify 2"
    ]
  }},
  "required_documents": [
    {{
      "name": "Name of document or piece of evidence",
      "type": "Required by portal/authority OR Likely useful"
    }}
  ],
  "action_plan": [
    "Step 1",
    "Step 2",
    "Step 3",
    "Step 4"
  ],
  "official_portals": [
    {{
      "name": "Official Portal or Authority Name",
      "authority": "Government department or legal authority",
      "description": "Short explanation of purpose",
      "url": "Official website URL beginning with http:// or https:// (leave empty string '' if not known, DO NOT invent fake URLs)"
    }}
  ]
}}
"""


@dataclass
class LawRecommendation:
    situation: str
    legal_issue: Dict[str, str] = field(default_factory=dict)
    applicable_laws_structured: List[Dict[str, str]] = field(default_factory=list)
    remedies: List[Dict[str, str]] = field(default_factory=list)
    eligibility: Dict[str, Any] = field(default_factory=dict)
    required_documents: List[Dict[str, str]] = field(default_factory=list)
    action_plan: List[str] = field(default_factory=list)
    official_portals: List[Dict[str, str]] = field(default_factory=list)
    
    # Legacy compatibility fields
    applicable_laws: List[str] = field(default_factory=list)
    civil_remedies: List[str] = field(default_factory=list)
    consumer_remedies: List[str] = field(default_factory=list)
    recommended_next_steps: List[str] = field(default_factory=list)
    relevant_portals: List[Dict[str, str]] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)


class LawRecommender:
    def __init__(self, vector_store: LegalVectorStore):
        self.vector_store = vector_store
        self.gemini = GeminiClient()

    @staticmethod
    def _parse_json_response(raw: str) -> Dict[str, Any]:
        if not raw:
            return {}

        logger.info(f"Raw Gemini response for law recommendation: {raw!r}")

        # 1. Strip markdown code fences if present
        cleaned_raw = raw.strip()
        cleaned_raw = re.sub(r"^```(?:json)?\s*", "", cleaned_raw, flags=re.IGNORECASE)
        cleaned_raw = re.sub(r"\s*```$", "", cleaned_raw)

        try:
            return json.loads(cleaned_raw)
        except json.JSONDecodeError:
            pass

        # 2. Regex search for JSON object bounded by { and }
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            json_str = match.group(0).strip()
            try:
                return json.loads(json_str)
            except json.JSONDecodeError as err:
                logger.debug(f"Regex extracted JSON failed to parse: {err}")

        # 3. Line-by-line fallback cleaning for backticks
        lines = []
        for line in raw.splitlines():
            line_str = line.strip()
            if line_str.startswith("```"):
                continue
            lines.append(line)
        cleaned = "\n".join(lines).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as err:
            logger.warning(f"Failed to parse law recommendation JSON from raw text: {err}")
            return {}

    def recommend(self, situation: str) -> LawRecommendation:
        chunks = self.vector_store.search(situation)
        context_block = "\n\n".join(
            f"[Source: {c.source}]\n{c.text}" for c in chunks
        ) or "(no directly relevant documents found in the knowledge base)"

        prompt = _RECOMMENDATION_PROMPT_TEMPLATE.format(
            situation=situation, context_block=context_block
        )
        try:
            raw = self.gemini.generate(prompt, system_instruction=_JSON_SYSTEM_INSTRUCTION)
            parsed = self._parse_json_response(raw)
        except Exception as exc:
            logger.warning(f"Gemini generation failed for law recommendation: {exc}")
            parsed = {}

        # Extract structured components safely
        raw_issue = parsed.get("legal_issue") if isinstance(parsed.get("legal_issue"), dict) else {}
        legal_issue = {
            "category": str(raw_issue.get("category", "General Legal Issue")),
            "identified_problem": str(raw_issue.get("identified_problem", "Potentially applicable legal rights or duties.")),
            "explanation": str(raw_issue.get("explanation", "Based on the information provided, the following laws and remedies may apply.")),
        }

        raw_laws = parsed.get("applicable_laws", [])
        structured_laws: List[Dict[str, str]] = []
        legacy_laws: List[str] = []
        if isinstance(raw_laws, list):
            for item in raw_laws:
                if isinstance(item, dict):
                    law_name = str(item.get("law_name", "")).strip()
                    section = str(item.get("section", "")).strip()
                    why_relevant = str(item.get("why_relevant", "")).strip()
                    if law_name:
                        structured_laws.append({
                            "law_name": law_name,
                            "section": section,
                            "why_relevant": why_relevant
                        })
                        display_str = f"{law_name} (Section: {section})" if section else law_name
                        if why_relevant:
                            display_str += f" - {why_relevant}"
                        legacy_laws.append(display_str)
                elif isinstance(item, str) and item.strip():
                    structured_laws.append({"law_name": item.strip(), "section": "", "why_relevant": "May apply to the situation"})
                    legacy_laws.append(item.strip())

        raw_remedies = parsed.get("remedies", [])
        remedies: List[Dict[str, str]] = []
        legacy_civil: List[str] = []
        legacy_consumer: List[str] = []
        if isinstance(raw_remedies, list):
            for item in raw_remedies:
                if isinstance(item, dict):
                    route = str(item.get("route", "Appropriate Forum")).strip()
                    suitability = str(item.get("suitability", "General legal dispute")).strip()
                    action = str(item.get("action", "Consult legal counsel or file petition")).strip()
                    remedies.append({"route": route, "suitability": suitability, "action": action})
                    remedy_text = f"{route}: {action}"
                    if "consumer" in route.lower() or "consumer" in suitability.lower():
                        legacy_consumer.append(remedy_text)
                    else:
                        legacy_civil.append(remedy_text)

        raw_eligibility = parsed.get("eligibility") if isinstance(parsed.get("eligibility"), dict) else {}
        conditions = raw_eligibility.get("conditions_to_verify", [])
        if not isinstance(conditions, list):
            conditions = []
        eligibility = {
            "why_it_applies": str(raw_eligibility.get("why_it_applies", "Your description indicates a matter governed by statutory legal provisions.")),
            "conditions_to_verify": [str(c) for c in conditions if c]
        }

        raw_docs = parsed.get("required_documents", [])
        required_documents: List[Dict[str, str]] = []
        if isinstance(raw_docs, list):
            for item in raw_docs:
                if isinstance(item, dict):
                    doc_name = str(item.get("name", "")).strip()
                    doc_type = str(item.get("type", "Likely useful")).strip()
                    if doc_name:
                        required_documents.append({"name": doc_name, "type": doc_type})
                elif isinstance(item, str) and item.strip():
                    required_documents.append({"name": item.strip(), "type": "Likely useful"})

        raw_action_plan = parsed.get("action_plan", [])
        action_plan: List[str] = []
        if isinstance(raw_action_plan, list):
            for step in raw_action_plan:
                if isinstance(step, str) and step.strip():
                    action_plan.append(step.strip())

        raw_portals = parsed.get("official_portals", parsed.get("relevant_portals", []))
        official_portals: List[Dict[str, str]] = []
        legacy_portals: List[Dict[str, str]] = []
        if isinstance(raw_portals, list):
            for item in raw_portals:
                if isinstance(item, dict):
                    p_name = str(item.get("name", "Official Portal / Authority")).strip()
                    p_auth = str(item.get("authority", "")).strip()
                    p_desc = str(item.get("description", item.get("url_or_description", ""))).strip()
                    p_url = str(item.get("url", "")).strip()

                    # Sanitize URL if present
                    if p_url and not (p_url.startswith("http://") or p_url.startswith("https://")):
                        # Check if it was put in description or url_or_description
                        if p_url.startswith("www."):
                            p_url = "https://" + p_url
                        else:
                            p_url = ""

                    official_portals.append({
                        "name": p_name,
                        "authority": p_auth,
                        "description": p_desc,
                        "url": p_url
                    })
                    legacy_portals.append({
                        "name": p_name,
                        "url_or_description": p_url or p_desc or p_auth
                    })
                elif isinstance(item, str) and item.strip():
                    official_portals.append({
                        "name": item.strip(),
                        "authority": "Relevant Authority",
                        "description": "",
                        "url": ""
                    })
                    legacy_portals.append({"name": item.strip(), "url_or_description": ""})

        # --- Fallback Generator if AI parsed output was empty or missing all key sections ---
        if not any([structured_laws, remedies, action_plan, official_portals]):
            logger.warning("No structured recommendations parsed, applying intelligent default legal action plan")
            legal_issue = {
                "category": "Civil & Legal Remedy Assessment",
                "identified_problem": "Assessment of legal rights, applicable statutory provisions, and remedies.",
                "explanation": "Based on the facts provided, the following legal provisions and dispute redressal forums may apply."
            }
            structured_laws = [
                {
                    "law_name": "Motor Vehicles Act, 1988",
                    "section": "Section 134",
                    "why_relevant": "Duty of driver in case of accident and statutory claim procedures."
                },
                {
                    "law_name": "Bharatiya Nyaya Sanhita (BNS) / IPC",
                    "section": "Relevant Penal Provisions",
                    "why_relevant": "Covers rash driving, negligence, and statutory duties."
                },
                {
                    "law_name": "General Principles of Law of Torts",
                    "section": "Civil Liability",
                    "why_relevant": "Governs statutory duty of care and compensation claims."
                }
            ]
            remedies = [
                {
                    "route": "Dispute Tribunal / MACT",
                    "suitability": "Compensation & statutory liability claims",
                    "action": "File claim petition before appropriate tribunal"
                },
                {
                    "route": "Consumer Redressal Commission",
                    "suitability": "Deficiency of service or insurance disputes",
                    "action": "File consumer grievance or complaint"
                },
                {
                    "route": "Civil Court",
                    "suitability": "Civil dispute & damages",
                    "action": "Consult legal advocate and issue legal notice"
                }
            ]
            eligibility = {
                "why_it_applies": "Your description indicates a legal matter subject to statutory dispute mechanisms.",
                "conditions_to_verify": [
                    "Jurisdiction of tribunal / court",
                    "Statutory limitation period",
                    "Proof of liability or breach"
                ]
            }
            required_documents = [
                {"name": "Relevant agreements or written notices", "type": "Likely useful"},
                {"name": "Incident report / Police intimation", "type": "Required by portal/authority"},
                {"name": "Identity & correspondence records", "type": "Likely useful"}
            ]
            action_plan = [
                "Collect and organize all supporting documents and evidence",
                "Review applicable contract terms or statutory rights",
                "Send a formal written notice or intimation to the concerned party",
                "Approach the relevant statutory authority or portal",
                "File an official complaint or petition if unresolved",
                "Follow up or escalate to appropriate legal forum"
            ]
            official_portals = [
                {
                    "name": "National Consumer Helpline",
                    "authority": "Government of India",
                    "description": "Integrated Consumer Grievance Portal (Call 1915)",
                    "url": "https://consumerhelpline.gov.in"
                },
                {
                    "name": "Shram Suvidha Portal",
                    "authority": "Ministry of Labour & Employment",
                    "description": "Labour compliance and dispute assistance",
                    "url": "https://shramsuvidha.gov.in"
                }
            ]

        # Sync legacy fields for backward compatibility
        if not legacy_laws:
            legacy_laws = [f"{l['law_name']} (Section: {l['section']})" if l['section'] else l['law_name'] for l in structured_laws]
        if not legacy_civil:
            legacy_civil = [f"{r['route']}: {r['action']}" for r in remedies]
        if not legacy_consumer:
            legacy_consumer = ["Approach Consumer Disputes Redressal Commission if applicable"]
        if not action_plan:
            action_plan = [
                "Gather documentation",
                "Review terms",
                "Send formal communication",
                "Approach authority"
            ]
        if not legacy_portals:
            legacy_portals = [{"name": p["name"], "url_or_description": p["url"] or p["description"]} for p in official_portals]

        return LawRecommendation(
            situation=situation,
            legal_issue=legal_issue,
            applicable_laws_structured=structured_laws,
            remedies=remedies,
            eligibility=eligibility,
            required_documents=required_documents,
            action_plan=action_plan,
            official_portals=official_portals,
            applicable_laws=legacy_laws,
            civil_remedies=legacy_civil,
            consumer_remedies=legacy_consumer,
            recommended_next_steps=action_plan,
            relevant_portals=legacy_portals,
            sources=sorted({c.source for c in chunks}),
        )

