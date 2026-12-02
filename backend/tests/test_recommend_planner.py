"""
test_recommend_planner.py
--------------------------
Unit and integration tests for the Legal Action Planner (Law Recommender).
Tests structured response schemas, malformed AI JSON parsing, URL sanitization,
missing optional fields, and default fallback mechanisms.
"""

import unittest
from law_recommender import LawRecommender, LawRecommendation

class DummyVectorStore:
    def search(self, situation: str, top_k: int = 4):
        return []

class TestLegalActionPlanner(unittest.TestCase):

    def setUp(self):
        self.recommender = LawRecommender(vector_store=DummyVectorStore())

    def test_parse_json_response_clean(self):
        raw = '{"legal_issue": {"category": "Tenant Dispute", "identified_problem": "Deposit withheld", "explanation": "May apply under rent act"}}'
        parsed = LawRecommender._parse_json_response(raw)
        self.assertEqual(parsed.get("legal_issue", {}).get("category"), "Tenant Dispute")

    def test_parse_json_response_markdown_fence(self):
        raw = '```json\n{"legal_issue": {"category": "Employment", "identified_problem": "Termination"}, "action_plan": ["Step 1"]}\n```'
        parsed = LawRecommender._parse_json_response(raw)
        self.assertEqual(parsed.get("legal_issue", {}).get("category"), "Employment")
        self.assertEqual(parsed.get("action_plan"), ["Step 1"])

    def test_parse_json_response_malformed(self):
        raw = "This is not valid json text at all { unbalanced brace"
        parsed = LawRecommender._parse_json_response(raw)
        self.assertEqual(parsed, {})

    def test_recommend_fallback_on_empty_ai_output(self):
        # Override gemini generate to raise exception
        self.recommender.gemini.generate = lambda *args, **kwargs: ""
        result = self.recommender.recommend("My landlord is not returning my security deposit")
        
        self.assertIsInstance(result, LawRecommendation)
        self.assertIn("category", result.legal_issue)
        self.assertTrue(len(result.applicable_laws_structured) > 0)
        self.assertTrue(len(result.remedies) > 0)
        self.assertTrue(len(result.action_plan) > 0)
        self.assertTrue(len(result.required_documents) > 0)
        self.assertTrue(len(result.official_portals) > 0)
        
        # Verify legacy fields present
        self.assertTrue(len(result.applicable_laws) > 0)
        self.assertTrue(len(result.civil_remedies) > 0)
        self.assertTrue(len(result.recommended_next_steps) > 0)
        self.assertTrue(len(result.relevant_portals) > 0)

    def test_url_sanitization(self):
        raw_json = '''{
            "official_portals": [
                {"name": "Valid Portal", "authority": "Gov", "url": "https://consumerhelpline.gov.in"},
                {"name": "Invalid Protocol", "authority": "Bad", "url": "javascript:alert(1)"},
                {"name": "Www domain", "authority": "Ministry", "url": "www.shramsuvidha.gov.in"}
            ]
        }'''
        self.recommender.gemini.generate = lambda *args, **kwargs: raw_json
        result = self.recommender.recommend("Testing portal link sanitization")
        
        urls = [p["url"] for p in result.official_portals]
        self.assertEqual(urls[0], "https://consumerhelpline.gov.in")
        self.assertEqual(urls[1], "")  # Unsafety stripped
        self.assertEqual(urls[2], "https://www.shramsuvidha.gov.in")  # Prefixed with https://

if __name__ == "__main__":
    unittest.main()
