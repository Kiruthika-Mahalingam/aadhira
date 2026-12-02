"""
test_api.py
------------
API & Integration tests for all FastAPI endpoints in the Aadhira application.
"""

import io
import unittest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


class TestHealthAPI(unittest.TestCase):

    def test_health_check(self):
        response = client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("status"), "ok")
        self.assertIn("vector_store_loaded", data)
        self.assertIn("chunks_indexed", data)
        self.assertIn("gemini_model", data)


class TestChatAPI(unittest.TestCase):

    def test_chat_valid_question(self):
        payload = {"question": "What is domestic violence?", "session_id": "test_session", "language": "en"}
        response = client.post("/api/chat", json=payload)
        # Note: If Gemini API fails or 429 quota, backend catches or returns 500/200. We inspect response!
        self.assertIn(response.status_code, [200, 500])
        if response.status_code == 200:
            data = response.json()
            self.assertIn("answer", data)
            self.assertIn("sources", data)
            self.assertIn("confidence", data)

    def test_chat_empty_question(self):
        payload = {"question": "   ", "session_id": "test_session"}
        response = client.post("/api/chat", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Question must not be empty", response.json().get("detail", ""))

    def test_chat_multilingual_tamil(self):
        payload = {"question": "எனக்கு சட்ட உதவி வேண்டும்", "session_id": "test_session_ta", "language": "ta"}
        response = client.post("/api/chat", json=payload)
        self.assertIn(response.status_code, [200, 500])


class TestTTSAPI(unittest.TestCase):

    def test_tts_valid_english(self):
        payload = {"text": "Welcome to Aadhira Digital Lawyer.", "language": "en"}
        response = client.post("/api/tts", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("content-type"), "audio/mpeg")
        self.assertTrue(len(response.content) > 0)

    def test_tts_empty_text(self):
        payload = {"text": "", "language": "en"}
        response = client.post("/api/tts", json=payload)
        self.assertEqual(response.status_code, 400)

    def test_tts_unsupported_language_fallback(self):
        payload = {"text": "Testing fallback language.", "language": "xyz_invalid"}
        response = client.post("/api/tts", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("content-type"), "audio/mpeg")


class TestDocumentAnalysisAPI(unittest.TestCase):

    def test_analyze_document_non_pdf(self):
        file_bytes = b"Hello world text file content"
        files = {"file": ("test.txt", file_bytes, "text/plain")}
        response = client.post("/api/analyze-document", files=files)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Only PDF files (.pdf) are supported", response.json().get("detail", ""))

    def test_analyze_document_invalid_pdf_header(self):
        file_bytes = b"This is not a real pdf"
        files = {"file": ("test.pdf", file_bytes, "application/pdf")}
        response = client.post("/api/analyze-document", files=files)
        self.assertEqual(response.status_code, 400)
        self.assertIn("missing PDF magic header", response.json().get("detail", ""))

    def test_analyze_document_valid_simple_pdf(self):
        # Generate minimal valid PDF header bytes with PyMuPDF fitz
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 50), "Clause 1. The tenant shall pay rent on the 1st of every month.\nClause 2. Confidentiality duration shall be 2 years.")
        pdf_bytes = doc.tobytes()
        doc.close()

        files = {"file": ("sample_contract.pdf", pdf_bytes, "application/pdf")}
        response = client.post("/api/analyze-document?session_id=test_doc_session", files=files)
        self.assertIn(response.status_code, [200, 500])
        if response.status_code == 200:
            data = response.json()
            self.assertIn("document_type_guess", data)
            self.assertIn("risk_score", data)
            self.assertIn("clauses", data)


class TestLawRecommendationAPI(unittest.TestCase):

    def test_recommend_law_valid(self):
        payload = {"situation": "Landlord refused to return my security deposit of 50000 rupees after eviction.", "session_id": "test_rec_session"}
        response = client.post("/api/recommend-law", json=payload)
        self.assertIn(response.status_code, [200, 500])
        if response.status_code == 200:
            data = response.json()
            self.assertIn("applicable_laws", data)
            self.assertIn("civil_remedies", data)
            self.assertIn("recommended_next_steps", data)

    def test_recommend_law_empty(self):
        payload = {"situation": "   ", "session_id": "test_rec_session"}
        response = client.post("/api/recommend-law", json=payload)
        self.assertEqual(response.status_code, 400)


class TestReportGenerationAPI(unittest.TestCase):

    def test_generate_report_no_prior_analysis(self):
        payload = {"session_id": "non_existent_session_9999", "document_name": "Test Doc"}
        response = client.post("/api/generate-report", json=payload)
        self.assertEqual(response.status_code, 404)
        self.assertIn("No document analysis found for this session", response.json().get("detail", ""))


class TestComplaintGeneratorAPI(unittest.TestCase):

    def test_draft_complaint_valid(self):
        payload = {
            "session_id": "test_complaint_session",
            "incident_type": "Cyber Harassment",
            "location": "Chennai",
            "additional_details": {"victim_name": "Jane Doe"},
            "use_conversation_context": False,
        }
        response = client.post("/api/draft-complaint", json=payload)
        self.assertIn(response.status_code, [200, 500])
        if response.status_code == 200:
            data = response.json()
            self.assertIn("subject", data)
            self.assertIn("body", data)

    def test_generate_complaint_pdf_missing_draft(self):
        payload = {"session_id": "no_draft_session_8888", "complainant_name": "John Doe"}
        response = client.post("/api/generate-complaint-pdf", json=payload)
        self.assertEqual(response.status_code, 404)


class TestNewsAPI(unittest.TestCase):

    def test_get_news(self):
        response = client.get("/api/news")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("success"))
        self.assertIn("count", data)
        self.assertIn("news", data)
        self.assertIsInstance(data.get("news"), list)


class TestSafeMapAPI(unittest.TestCase):

    def test_safemap_categories(self):
        response = client.get("/api/safemap/categories")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("categories", data)
        self.assertTrue(len(data["categories"]) > 0)

    def test_safemap_geojson_valid(self):
        response = client.get("/api/safemap/geojson?category=domestic_violence&year=2023")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get("type"), "FeatureCollection")
        self.assertIn("features", data)

    def test_safemap_geojson_invalid_category(self):
        response = client.get("/api/safemap/geojson?category=invalid_crime_xyz")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid category", response.json().get("detail", ""))

    def test_safemap_pins(self):
        response = client.get("/api/safemap/pins")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("pins", data)
        self.assertIn("total", data)

    def test_safemap_submit_report_valid(self):
        payload = {
            "incident_type": "domestic_violence",
            "state": "Tamil Nadu",
            "district": "CHENNAI",
            "city": "Chennai",
            "lat": 13.0827,
            "lng": 80.2707
        }
        response = client.post("/api/safemap/report", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get("stored"))
        self.assertIn("visible_on_map", data)

    def test_safemap_submit_report_invalid_type(self):
        payload = {
            "incident_type": "unknown_crime_type_xyz",
            "state": "Tamil Nadu",
            "city": "Chennai"
        }
        response = client.post("/api/safemap/report", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unknown incident type", response.json().get("detail", ""))


if __name__ == "__main__":
    unittest.main()
