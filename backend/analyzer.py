"""
analyzer.py
-----------
Phase 2 (Document Analysis) + Phase 3 (Risk Detection).

Given the full text of an uploaded contract, this module:
  1. Splits it into clauses (utils/text_utils.split_into_clauses).
  2. Asks Gemini to explain each clause in plain English, flag risk level,
     and note missing-but-expected clauses, returning strict JSON so the
     frontend can render a structured table instead of parsing prose.
  3. Aggregates a single overall risk score (0-100) and risk level for the
     whole document.

Kept separate from chatbot.py because this is a structured-extraction task
(JSON in, JSON out) rather than an open-ended RAG Q&A task - different
prompting strategy, different consumer (a table/report UI, not a chat bubble).
"""

import json
import re
from dataclasses import dataclass, field
from typing import List

from chatbot import GeminiClient
from utils.logger import logger
from utils.text_utils import split_into_clauses

EXPECTED_CLAUSES_BY_KEYWORD = {
    "employment": ["salary", "notice period", "termination", "working hours", "leave"],
    "rental": ["rent amount", "security deposit", "maintenance", "notice period", "lock-in period"],
    "nda": ["confidentiality duration", "definition of confidential information", "exclusions", "remedies"],
    "loan": ["interest rate", "repayment schedule", "default consequences", "prepayment"],
    "sale deed": ["property description", "consideration amount", "possession date", "encumbrance"],
}

_ANALYSIS_PROMPT_TEMPLATE = """You are analyzing ONE clause from a legal contract for a non-lawyer.

CLAUSE TEXT:
\"\"\"{clause_text}\"\"\"

Respond with STRICT JSON only, no markdown fences, no extra commentary, matching
exactly this schema:
{{
  "summary": "one or two sentence plain-English explanation of what this clause means",
  "risk_level": "High" | "Medium" | "Low" | "None",
  "risk_reason": "short reason for the risk level, or empty string if None",
  "responsibilities": "who has to do what because of this clause, or empty string",
  "penalty": "any penalty/consequence mentioned, or empty string if none"
}}
"""


@dataclass
class ClauseAnalysis:
    clause_number: int
    clause_text: str
    summary: str
    risk_level: str
    risk_reason: str
    responsibilities: str
    penalty: str


@dataclass
class DocumentAnalysisResult:
    document_type_guess: str
    clauses: List[ClauseAnalysis]
    missing_clauses: List[str]
    risk_score: int
    risk_level: str
    overall_summary: str


class DocumentAnalyzer:
    def __init__(self):
        self.gemini = GeminiClient()

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _guess_document_type(text: str) -> str:
        lowered = text.lower()
        for keyword in EXPECTED_CLAUSES_BY_KEYWORD:
            if keyword.replace(" ", "") in lowered.replace(" ", ""):
                return keyword
        return "general contract"

    @staticmethod
    def _parse_json_response(raw: str) -> dict:
        """Gemini sometimes wraps JSON in ```json fences despite instructions - strip them."""
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse Gemini JSON response, using fallback values")
            return {
                "summary": raw[:300],
                "risk_level": "Medium",
                "risk_reason": "Could not automatically classify this clause; please review manually.",
                "responsibilities": "",
                "penalty": "",
            }

    def _analyze_single_clause(self, clause_number: int, clause_text: str) -> ClauseAnalysis:
        prompt = _ANALYSIS_PROMPT_TEMPLATE.format(clause_text=clause_text[:2000])
        raw = self.gemini.generate(prompt)
        parsed = self._parse_json_response(raw)

        return ClauseAnalysis(
            clause_number=clause_number,
            clause_text=clause_text,
            summary=parsed.get("summary", ""),
            risk_level=parsed.get("risk_level", "None"),
            risk_reason=parsed.get("risk_reason", ""),
            responsibilities=parsed.get("responsibilities", ""),
            penalty=parsed.get("penalty", ""),
        )

    @staticmethod
    def _detect_missing_clauses(document_type: str, full_text: str) -> List[str]:
        expected = EXPECTED_CLAUSES_BY_KEYWORD.get(document_type, [])
        lowered = full_text.lower()
        return [item for item in expected if item not in lowered]

    @staticmethod
    def _compute_risk_score(clauses: List[ClauseAnalysis], missing_count: int) -> int:
        """
        Simple, explainable scoring rubric (deliberately transparent for a
        viva): weighted counts of risky clauses plus a penalty per missing
        expected clause, capped at 100.
        """
        weights = {"High": 25, "Medium": 12, "Low": 4, "None": 0}
        score = sum(weights.get(c.risk_level, 0) for c in clauses)
        score += missing_count * 8
        return min(score, 100)

    @staticmethod
    def _score_to_level(score: int) -> str:
        if score >= 70:
            return "High"
        if score >= 35:
            return "Medium"
        return "Low"

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #
    def analyze(self, full_text: str) -> DocumentAnalysisResult:
        document_type = self._guess_document_type(full_text)
        raw_clauses = split_into_clauses(full_text)
        logger.info(f"Detected document type='{document_type}', {len(raw_clauses)} clause segments")

        analyzed_clauses = [
            self._analyze_single_clause(i + 1, clause_text)
            for i, clause_text in enumerate(raw_clauses)
        ]

        missing = self._detect_missing_clauses(document_type, full_text)
        risk_score = self._compute_risk_score(analyzed_clauses, len(missing))
        risk_level = self._score_to_level(risk_score)

        high_risk_count = sum(1 for c in analyzed_clauses if c.risk_level == "High")
        overall_summary = (
            f"Analyzed {len(analyzed_clauses)} clause(s) in this {document_type} document. "
            f"Found {high_risk_count} high-risk clause(s) and {len(missing)} commonly expected "
            f"clause(s) that appear to be missing."
        )

        return DocumentAnalysisResult(
            document_type_guess=document_type,
            clauses=analyzed_clauses,
            missing_clauses=missing,
            risk_score=risk_score,
            risk_level=risk_level,
            overall_summary=overall_summary,
        )
